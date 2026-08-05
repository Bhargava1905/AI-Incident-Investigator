from langchain_core.messages import AIMessage

from graph.nodes import (
    analyze_node,
    fetch_metrics_node,
    generate_timeline_node,
    triage_node,
)


def state(severity: str = "P3", logs: list | None = None) -> dict:
    return {
        "alert": {
            "title": "Test alert",
            "description": "Test description",
            "service": "test-service",
            "severity": severity,
            "timestamp": "2026-08-05T10:00:00Z",
        },
        "logs": logs or [],
        "metrics": {},
        "similar_incidents": [],
        "severity_path": "",
        "analysis": "",
        "deployments": [],
        "timeline": [],
        "warnings": [],
    }


def test_declared_p1_always_uses_high_severity_path() -> None:
    assert triage_node(state(severity="P1"))["severity_path"] == "high"


def test_two_errors_promote_lower_declared_severity() -> None:
    logs = [{"level": "ERROR"}, {"level": "ERROR"}]
    assert triage_node(state(logs=logs))["severity_path"] == "high"


def test_timeline_sorts_and_normalizes_timezone() -> None:
    value = state(
        severity="P1",
        logs=[{"level": "ERROR", "timestamp": "2026-08-05T10:02:00Z", "message": "error"}],
    )
    value["deployments"] = [
        {"timestamp": "2026-08-05T09:55:00", "version": "v1", "change": "release"}
    ]
    result = generate_timeline_node(value)
    assert [event["event"] for event in result["timeline"]] == [
        "Deployment v1 — release",
        "Alert triggered (P1)",
        "error",
    ]
    assert all(event["time"].endswith("+00:00") for event in result["timeline"])


def test_evidence_source_failure_marks_result_degraded(monkeypatch) -> None:
    def fail_metrics(service: str) -> dict:
        raise TimeoutError("simulated upstream timeout")

    monkeypatch.setattr("graph.nodes.fetch_metrics", fail_metrics)
    result = fetch_metrics_node(state(severity="P1"))
    assert result["metrics"] == {}
    assert result["warnings"] == ["metrics unavailable"]


def test_llm_report_missing_sections_adds_warning(monkeypatch) -> None:
    class IncompleteModel:
        def invoke(self, messages):
            return AIMessage(content="## Probable Root Cause\nUnknown")

    monkeypatch.setattr("graph.nodes.get_llm", lambda: IncompleteModel())
    result = analyze_node(state(severity="P1"))
    assert result["analysis"].startswith("## Probable Root Cause")
    assert result["warnings"]
    assert "missing sections" in result["warnings"][0]
