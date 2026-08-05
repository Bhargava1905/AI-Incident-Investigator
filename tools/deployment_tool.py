"""Deployment-history adapter (replace with Argo CD/GitHub in production)."""

from config import get_settings
from data_access import load_json, require_list


def get_recent_deployments(service_name: str) -> list[dict]:
    settings = get_settings()
    deployments = require_list(load_json(settings.deployments_path), settings.deployments_path)
    return [item for item in deployments if item.get("service") == service_name]
