"""Command-line interface for running a single incident investigation."""

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from config import get_settings
from investigator import InvestigationService
from models import AlertPayload
from observability import configure_logging
from utils.report_generator import render_report

DEFAULT_ALERT = {
    "alert_id": "demo-payment-latency",
    "title": "Payment Service latency increased to 2500ms",
    "description": (
        "p95 latency on payment-service exceeded SLO (500ms). "
        "Error rate also spiked to approximately 10%."
    ),
    "service": "payment-service",
    "severity": "P1",
    "timestamp": "2026-06-20T10:07:00Z",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--alert-file",
        type=Path,
        help="Path to a JSON alert. Uses a built-in demo alert when omitted.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Write the machine-readable result to stdout.",
    )
    return parser.parse_args()


def load_alert(path: Path | None) -> AlertPayload:
    if path is None:
        return AlertPayload.model_validate(DEFAULT_ALERT)
    with path.open("r", encoding="utf-8") as handle:
        return AlertPayload.model_validate(json.load(handle))


def main() -> int:
    args = parse_args()
    settings = get_settings()
    configure_logging(settings.log_level, stream=sys.stderr if args.json else sys.stdout)
    try:
        alert = load_alert(args.alert_file)
        result = InvestigationService().investigate(alert)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        print(f"Invalid alert input: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Investigation failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(result.model_dump_json(indent=2))
    else:
        render_report(
            alert=f"{alert.title}\nSeverity: {alert.severity}",
            analysis=result.analysis,
            similar_incidents=[item.model_dump() for item in result.similar_incidents],
        )
        if result.warnings:
            print("Warnings: " + "; ".join(result.warnings), file=sys.stderr)
    return 0 if result.status == "completed" else 3


if __name__ == "__main__":
    raise SystemExit(main())
