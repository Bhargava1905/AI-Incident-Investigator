"""Tool: fetch logs for a service (simulates Splunk / OpenSearch query)."""
import json
from config import LOGS_PATH


def fetch_logs(service: str, last_n: int = 50):
    with open(LOGS_PATH, "r") as f:
        all_logs = json.load(f)
    filtered = [l for l in all_logs if l["service"] == service or service == "*"]
    return filtered[-last_n:]
