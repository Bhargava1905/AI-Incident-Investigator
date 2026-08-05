"""Safe, typed helpers for local JSON-backed demo data sources."""

import json
from pathlib import Path
from typing import Any


class DataSourceError(RuntimeError):
    """Raised when a configured data source is unavailable or malformed."""


def load_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise DataSourceError(f"data source not found: {path}") from exc
    except PermissionError as exc:
        raise DataSourceError(f"data source is not readable: {path}") from exc
    except json.JSONDecodeError as exc:
        raise DataSourceError(
            f"invalid JSON in {path} at line {exc.lineno}, column {exc.colno}"
        ) from exc


def require_list(value: Any, path: Path) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise DataSourceError(f"expected a JSON array of objects in {path}")
    return value


def require_object(value: Any, path: Path) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise DataSourceError(f"expected a JSON object in {path}")
    return value
