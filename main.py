"""Entry point — invokes the LangGraph workflow on a simulated alert."""
from graph.builder import build_graph
from utils.report_generator import render_report


def main():
    # Simulated alert (replace with Splunk/PagerDuty webhook in production)
    alert = {
        "title": "Payment Service latency increased to 2500ms",
        "description": (
            "p95 latency on payment-service exceeded SLO (500ms). "
            "Error rate also spiked to ~10%."
        ),
        "service": "payment-service",
        "severity": "P1",
        "timestamp": "2026-06-20T10:07:00Z",
    }

    print("🚀 Compiling LangGraph workflow...\n")
    graph = build_graph()

    # Optional: print the graph structure
    try:
        print(graph.get_graph().draw_ascii())
    except Exception:
        pass

    initial_state = {
        "alert": alert,
        "logs": [],
        "metrics": {},
        "similar_incidents": [],
        "severity_path": "",
        "analysis": "",
    }

    print("\n▶️  Invoking graph...\n")
    final_state = graph.invoke(initial_state)
    print("\n✅ Graph complete.\n")

    render_report(
        alert=f"{alert['title']}\nSeverity: {alert['severity']}",
        analysis=final_state["analysis"],
        similar_incidents=final_state["similar_incidents"],
    )


if __name__ == "__main__":
    main()
