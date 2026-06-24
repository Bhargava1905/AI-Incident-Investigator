"""All node functions for the LangGraph workflow.

Each node:
  - receives the full state
  - returns a partial dict of updates (LangGraph merges it back)
"""
import json
from langchain_core.messages import SystemMessage, HumanMessage

from graph.state import InvestigationState
from tools.log_retriever import fetch_logs
from tools.metrics_tool import fetch_metrics
from tools.incident_rag import find_similar_incidents
from tools.deployment_tool import get_recent_deployments
from utils.llm_client import get_llm


SYSTEM_PROMPT = """
You are a Senior Site Reliability Engineer.

Given:

- an alert
- recent logs
- service metrics
- recent deployment history
- similar past incidents
- an incident timeline

determine whether the incident may be related to a recent deployment.

You MUST include all of the following sections:

1. Incident Timeline
2. Probable Root Cause
3. Supporting Evidence
4. Deployment Impact Assessment
5. Recommended Immediate Action
6. Recommended Long-term Fix
Do not skip any section.
"""


# --------------------------- Nodes ---------------------------

def fetch_logs_node(state: InvestigationState) -> dict:
    service = state["alert"].get("service", "payment-service")
    print(f"📥 [fetch_logs] service={service}")
    logs = fetch_logs(service=service, last_n=20)
    print(f"   -> got {len(logs)} log lines")
    return {"logs": logs}


def triage_node(state: InvestigationState) -> dict:
    """Classify event severity from log error count -> drives conditional edge."""
    errors = [l for l in state["logs"] if l.get("level") == "ERROR"]
    path = "high" if len(errors) >= 2 else "low"
    print(f"🚦 [triage] {len(errors)} ERROR logs -> severity_path='{path}'")
    return {"severity_path": path}


def fetch_metrics_node(state: InvestigationState) -> dict:
    service = state["alert"].get("service", "payment-service")
    print(f"📊 [fetch_metrics] service={service}")
    metrics = fetch_metrics(service=service)
    return {"metrics": metrics}


def retrieve_incidents_node(state: InvestigationState) -> dict:
    """RAG step - semantic search over historical incidents."""
    alert = state["alert"]
    query = f"{alert.get('title','')} {alert.get('description','')}"
    print(f"🔎 [retrieve_incidents] querying vector DB for: '{query[:60]}...'")
    hits = find_similar_incidents(query, k=3)
    print(f"   -> top-{len(hits)}: {[h['id'] for h in hits]}")
    return {"similar_incidents": hits}


def analyze_node(state: InvestigationState) -> dict:
    """LLM reasoning step - builds context, calls the model."""
    print("🧠 [analyze] calling LLM for root-cause analysis...")
    llm = get_llm()
    user_prompt = f"""ALERT:
{json.dumps(state['alert'], indent=2)}

RECENT LOGS:
{json.dumps(state['logs'], indent=2)}

METRICS:
{json.dumps(state['metrics'], indent=2)}

RECENT DEPLOYMENTS:
{json.dumps(state['deployments'], indent=2)}

SIMILAR PAST INCIDENTS:
{json.dumps(state['similar_incidents'], indent=2)}

TIMELINE:
{json.dumps(state['timeline'], indent=2)}

Now produce the investigation report.
The report MUST start with an Incident Timeline section using the provided timeline data.
"""
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ])
    return {"analysis": response.content}


def low_severity_node(state: InvestigationState) -> dict:
    """Fast path - skip RAG + LLM when severity is low."""
    print("📝 [low_severity] generating quick summary (no LLM needed)")
    service = state["alert"].get("service", "unknown")
    err_count = len([l for l in state["logs"] if l["level"] == "ERROR"])
    summary = (
        f"**Low-severity event** on `{service}`.\n\n"
        f"Only {err_count} ERROR log(s) in window. "
        "Recommend continued monitoring; no immediate action required."
    )
    return {"analysis": summary, "similar_incidents": []}


# ---------------------- Conditional Router ----------------------

def route_by_severity(state: InvestigationState) -> str:
    """Return next-node name based on triage result."""
    return state["severity_path"]   # "high" or "low"

def fetch_deployments_node(state):
    service = state["alert"]["service"]

    print(f"🚀 [fetch_deployments] service={service}")

    deployments = get_recent_deployments(service)

    print(f"   -> found {len(deployments)} deployments")

    return {
        "deployments": deployments
    }

def generate_timeline_node(state):

    timeline = []

    deployments = state.get("deployments", [])

    for deployment in deployments:
        timeline.append({
            "time": deployment["timestamp"],
            "event": (f"Deployment {deployment['version']} - "
                      f"{deployment.get('change', 'Configuration Update')}")
        })

    logs = state.get("logs", [])

    for log in logs:
        if log.get("level") == "ERROR":
            timeline.append({
                "time": log["timestamp"],
                "event": log["message"]
            })
    alert = state.get("alert", {})

    if alert.get("timestamp"):
        timeline.append({
            "time": alert["timestamp"],
            "event": f"Alert Triggered ({alert.get('severity', 'Unknown')})"
        })

    timeline = sorted(
        timeline,
        key=lambda x: x["time"]
    )

    print(f"🕒 [timeline] generated {len(timeline)} timeline events")

    return {
        "timeline": timeline
    }