"""Application service that runs and validates the investigation workflow."""

import logging
import time
from datetime import UTC, datetime
from uuid import uuid4

from graph.builder import build_graph
from models import AlertPayload, InvestigationResult

logger = logging.getLogger(__name__)


class InvestigationService:
    """Thread-safe facade around the immutable compiled LangGraph workflow."""

    def __init__(self) -> None:
        self._graph = build_graph()

    @property
    def graph(self):
        return self._graph

    def investigate(self, alert: AlertPayload) -> InvestigationResult:
        started = time.monotonic()
        investigation_id = alert.alert_id or str(uuid4())
        initial_state = {
            "alert": alert.model_dump(mode="json"),
            "logs": [],
            "metrics": {},
            "similar_incidents": [],
            "severity_path": "",
            "analysis": "",
            "deployments": [],
            "timeline": [],
            "warnings": [],
        }
        logger.info(
            "investigation_started",
            extra={"service": alert.service, "status": "started"},
        )
        final_state = self._graph.invoke(initial_state)
        warnings = final_state.get("warnings", [])
        result = InvestigationResult(
            investigation_id=investigation_id,
            status="degraded" if warnings else "completed",
            severity_path=final_state["severity_path"],
            alert=alert,
            analysis=final_state["analysis"],
            similar_incidents=final_state.get("similar_incidents", []),
            timeline=final_state.get("timeline", []),
            evidence={
                "logs": final_state.get("logs", []),
                "metrics": final_state.get("metrics", {}),
                "deployments": final_state.get("deployments", []),
            },
            warnings=warnings,
            completed_at=datetime.now(UTC),
        )
        logger.info(
            "investigation_completed",
            extra={
                "service": alert.service,
                "status": result.status,
                "duration_ms": round((time.monotonic() - started) * 1000, 2),
            },
        )
        return result
