from fastapi.testclient import TestClient

from api import app
from config import Settings, get_settings


def alert_payload() -> dict:
    return {
        "alert_id": "api-test-alert",
        "title": "Payment latency is high",
        "description": "p95 latency and error rate exceeded their service objectives.",
        "service": "payment-service",
        "severity": "P1",
        "timestamp": "2026-06-20T10:07:00Z",
    }


def test_health_endpoints_and_request_id() -> None:
    with TestClient(app) as client:
        live = client.get("/health/live", headers={"X-Request-ID": "health-test"})
        ready = client.get("/health/ready")
    assert live.status_code == 200
    assert live.headers["X-Request-ID"] == "health-test"
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready"}


def test_api_rejects_invalid_alert() -> None:
    payload = alert_payload()
    payload["severity"] = "SEV0"
    with TestClient(app) as client:
        response = client.post("/v1/investigations", json=payload)
    assert response.status_code == 422


def test_api_runs_investigation_and_exposes_metrics() -> None:
    with TestClient(app) as client:
        response = client.post("/v1/investigations", json=alert_payload())
        metrics = client.get("/metrics")
    assert response.status_code == 200
    assert response.json()["investigation_id"] == "api-test-alert"
    assert response.json()["status"] == "completed"
    assert "incident_investigator_investigations_total" in metrics.text


def test_configured_api_key_is_enforced() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(api_key="test-secret")
    try:
        with TestClient(app) as client:
            unauthorized = client.get("/metrics")
            authorized = client.get("/metrics", headers={"Authorization": "Bearer test-secret"})
    finally:
        app.dependency_overrides.clear()
    assert unauthorized.status_code == 401
    assert authorized.status_code == 200
