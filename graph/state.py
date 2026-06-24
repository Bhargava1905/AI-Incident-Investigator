"""Shared state passed between every node in the LangGraph workflow."""
from typing import TypedDict, List, Dict, Any


class InvestigationState(TypedDict):
    alert: Dict[str, Any]                    # incoming alert payload
    logs: List[Dict[str, Any]]               # filled by fetch_logs_node
    metrics: Dict[str, Any]                  # filled by fetch_metrics_node
    similar_incidents: List[Dict[str, Any]]  # filled by retrieve_incidents_node (RAG)
    severity_path: str                       # "high" or "low" (set by triage_node)
    analysis: str                            # final LLM output
    deployments: List[Dict[str, Any]]
    timeline: List[Dict[str, str]]