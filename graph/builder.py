"""Constructs the LangGraph StateGraph for the incident investigator."""
from langgraph.graph import StateGraph, START, END


from graph.state import InvestigationState
from graph.nodes import (
    fetch_logs_node,
    triage_node,
    fetch_metrics_node,
    retrieve_incidents_node,
    analyze_node,
    low_severity_node,
    route_by_severity,
    fetch_deployments_node,
    generate_timeline_node
)


def build_graph():
    g = StateGraph(InvestigationState)

    # Register nodes
    g.add_node("fetch_logs",          fetch_logs_node)
    g.add_node("triage",              triage_node)
    g.add_node("fetch_metrics",       fetch_metrics_node)
    g.add_node("retrieve_incidents",  retrieve_incidents_node)
    g.add_node("analyze",             analyze_node)
    g.add_node("low_severity",        low_severity_node)
    g.add_node("fetch_deployments",fetch_deployments_node)
    g.add_node("generate_timeline",generate_timeline_node)

    # Linear edges
    g.add_edge(START,              "fetch_logs")
    g.add_edge("fetch_logs",       "triage")

    # Conditional fork
    g.add_conditional_edges(
        "triage",
        route_by_severity,
        {
            "high": "fetch_metrics",
            "low":  "low_severity",
        },
    )

    g.add_edge("fetch_metrics","fetch_deployments")

    g.add_edge("fetch_deployments","retrieve_incidents")

    # High-severity branch

    g.add_edge(
    "retrieve_incidents",
    "generate_timeline"
)

    g.add_edge(
        "generate_timeline",
        "analyze"
    )
    g.add_edge("analyze",            END)

    # Low-severity branch
    g.add_edge("low_severity",       END)

    return g.compile()
