"""Shared state passed between LangGraph workflow nodes."""

from typing import Any, Literal, TypedDict


class InvestigationState(TypedDict):
    alert: dict[str, Any]
    logs: list[dict[str, Any]]
    metrics: dict[str, Any]
    similar_incidents: list[dict[str, Any]]
    severity_path: Literal["", "high", "low"]
    analysis: str
    deployments: list[dict[str, Any]]
    timeline: list[dict[str, str]]
    warnings: list[str]
