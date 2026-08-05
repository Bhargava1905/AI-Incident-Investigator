from investigator import InvestigationService
from models import AlertPayload


def test_mock_investigation_runs_end_to_end(monkeypatch) -> None:
    monkeypatch.setenv("USE_MOCK_LLM", "true")
    alert = AlertPayload.model_validate(
        {
            "alert_id": "test-incident",
            "title": "Payment latency is high",
            "description": "Error rate and p95 latency exceeded their objectives.",
            "service": "payment-service",
            "severity": "P1",
            "timestamp": "2026-06-20T10:07:00Z",
        }
    )
    result = InvestigationService().investigate(alert)
    assert result.investigation_id == "test-incident"
    assert result.status == "completed"
    assert result.severity_path == "high"
    assert result.similar_incidents
    assert "Probable Root Cause" in result.analysis
