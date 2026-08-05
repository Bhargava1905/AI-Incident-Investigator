"""FastAPI service exposing production-oriented incident investigation endpoints."""

import logging
import secrets
import time
from collections import Counter
from contextlib import asynccontextmanager
from threading import Lock
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, PlainTextResponse

from config import Settings, get_settings
from investigator import InvestigationService
from models import AlertPayload, InvestigationResult
from observability import configure_logging, request_id_context

logger = logging.getLogger(__name__)
MAX_REQUEST_BYTES = 64 * 1024
_metrics = Counter()
_metrics_lock = Lock()
_settings = get_settings()


def _increment(metric: str) -> None:
    with _metrics_lock:
        _metrics[metric] += 1


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    app.state.settings = settings
    app.state.investigator = InvestigationService()
    logger.info("application_started", extra={"status": settings.app_env})
    yield
    logger.info("application_stopped", extra={"status": "clean"})


app = FastAPI(
    title="AI Incident Investigator",
    version="1.0.0",
    description="Evidence-grounded production incident investigation API.",
    docs_url="/docs" if _settings.app_env != "production" else None,
    redoc_url=None,
    lifespan=lifespan,
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid4()))[:128]
    token = request_id_context.set(request_id)
    started = time.monotonic()
    _increment("http_requests_total")
    try:
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > MAX_REQUEST_BYTES:
            response = JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={"detail": "request body is too large"},
            )
        else:
            response = await call_next(request)
    except ValueError:
        response = JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "invalid Content-Length header"},
        )
    except Exception:
        _increment("http_errors_total")
        logger.exception("unhandled_request_error")
        response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "internal server error", "request_id": request_id},
        )
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    logger.info(
        "request_completed",
        extra={
            "status": response.status_code,
            "duration_ms": round((time.monotonic() - started) * 1000, 2),
        },
    )
    request_id_context.reset(token)
    return response


def require_api_key(
    settings: Annotated[Settings, Depends(get_settings)],
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Header()] = None,
) -> None:
    if settings.api_key is None:
        return
    supplied = x_api_key
    if authorization and authorization.lower().startswith("bearer "):
        supplied = authorization[7:].strip()
    expected = settings.api_key.get_secret_value()
    if not supplied or not secrets.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid or missing API key",
            headers={"WWW-Authenticate": "Bearer"},
        )


@app.get("/health/live", tags=["health"])
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
def readiness(settings: Annotated[Settings, Depends(get_settings)]) -> Response:
    errors = settings.validate_data_files()
    if not settings.use_mock_llm and not settings.openai_api_key:
        errors.append("OPENAI_API_KEY is not configured")
    if errors:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", "checks": errors},
        )
    return JSONResponse(content={"status": "ready"})


@app.get(
    "/metrics",
    response_class=PlainTextResponse,
    include_in_schema=False,
    dependencies=[Depends(require_api_key)],
)
def metrics() -> str:
    with _metrics_lock:
        snapshot = dict(_metrics)
    lines = [
        "# HELP incident_investigator_http_requests_total Total HTTP requests.",
        "# TYPE incident_investigator_http_requests_total counter",
        (f"incident_investigator_http_requests_total {snapshot.get('http_requests_total', 0)}"),
        "# HELP incident_investigator_investigations_total Total investigations.",
        "# TYPE incident_investigator_investigations_total counter",
        (f"incident_investigator_investigations_total {snapshot.get('investigations_total', 0)}"),
        "# HELP incident_investigator_http_errors_total Total unhandled HTTP errors.",
        "# TYPE incident_investigator_http_errors_total counter",
        f"incident_investigator_http_errors_total {snapshot.get('http_errors_total', 0)}",
    ]
    return "\n".join(lines) + "\n"


@app.post(
    "/v1/investigations",
    response_model=InvestigationResult,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_api_key)],
    tags=["investigations"],
)
async def create_investigation(alert: AlertPayload, request: Request) -> InvestigationResult:
    _increment("investigations_total")
    return await run_in_threadpool(request.app.state.investigator.investigate, alert)
