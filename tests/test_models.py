from datetime import datetime

import pytest
from pydantic import ValidationError

from models import AlertPayload


def valid_alert() -> dict:
    return {
        "title": "Checkout latency high",
        "description": "p95 latency exceeded the configured service objective.",
        "service": "checkout-service",
        "severity": "P2",
        "timestamp": "2026-08-05T10:30:00Z",
    }


def test_alert_normalizes_timestamp_to_utc() -> None:
    alert = AlertPayload.model_validate(valid_alert())
    assert alert.timestamp == datetime.fromisoformat("2026-08-05T10:30:00+00:00")


@pytest.mark.parametrize(
    ("field", "value"),
    [("severity", "critical"), ("service", "bad service"), ("timestamp", "2026-08-05")],
)
def test_alert_rejects_invalid_fields(field: str, value: str) -> None:
    payload = valid_alert()
    payload[field] = value
    with pytest.raises(ValidationError):
        AlertPayload.model_validate(payload)


def test_alert_rejects_unknown_fields() -> None:
    payload = {**valid_alert(), "unexpected": "value"}
    with pytest.raises(ValidationError):
        AlertPayload.model_validate(payload)
