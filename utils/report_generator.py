"""Pretty-prints the investigation report using Rich."""
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

console = Console()


def render_report(alert: str, analysis: str, similar_incidents: list):
    console.rule("[bold cyan]Incident Investigation Report")
    console.print(Panel(alert, title="🚨 Alert", border_style="red"))

    refs = "\n".join(
        [f"- **{i['id']}** — {i['title']}" for i in similar_incidents]
    ) or "_None_"
    console.print(
        Panel(Markdown(refs), title="📚 Similar Past Incidents", border_style="yellow")
    )

    console.print(
        Panel(Markdown(analysis), title="🧠 Agent Analysis", border_style="green")
    )
    console.rule()
