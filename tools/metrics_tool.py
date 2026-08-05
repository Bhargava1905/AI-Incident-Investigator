"""Metrics adapter (replace with Prometheus/AppDynamics in production)."""

from config import get_settings
from data_access import load_json, require_object


def fetch_metrics(service: str) -> dict:
    settings = get_settings()
    metrics = require_object(load_json(settings.metrics_path), settings.metrics_path)
    service_metrics = metrics.get(service, {})
    return service_metrics if isinstance(service_metrics, dict) else {}
