"""Log retrieval adapter (replace with Splunk/OpenSearch in production)."""

from config import get_settings
from data_access import load_json, require_list


def fetch_logs(service: str, last_n: int | None = None) -> list[dict]:
    settings = get_settings()
    limit = min(last_n or settings.max_log_records, settings.max_log_records)
    records = require_list(load_json(settings.logs_path), settings.logs_path)
    filtered = [record for record in records if record.get("service") == service or service == "*"]
    return filtered[-limit:]
