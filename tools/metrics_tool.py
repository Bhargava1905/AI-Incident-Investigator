"""Tool: fetch metric series for a service (simulates Prometheus / AppDynamics)."""
import json
from config import METRICS_PATH


def fetch_metrics(service: str):
    with open(METRICS_PATH, "r") as f:
        all_metrics = json.load(f)
    return all_metrics.get(service, {})
