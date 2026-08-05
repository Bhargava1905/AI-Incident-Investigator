"""Validated request and response contracts for incident investigations."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AlertPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=300)
    description: str = Field(min_length=3, max_length=5_000)
    service: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,99}$")
    severity: Literal["P1", "P2", "P3", "P4"]
    timestamp: datetime
    alert_id: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:-]{0,127}$")

    @field_validator("timestamp")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value.astimezone(UTC)


class SimilarIncident(BaseModel):
    id: str
    title: str
    text: str
    distance: float | None = None


class TimelineEvent(BaseModel):
    time: datetime
    event: str


class InvestigationResult(BaseModel):
    investigation_id: str
    status: Literal["completed", "degraded"]
    severity_path: Literal["high", "low"]
    alert: AlertPayload
    analysis: str
    similar_incidents: list[SimilarIncident] = Field(default_factory=list)
    timeline: list[TimelineEvent] = Field(default_factory=list)
    evidence: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    completed_at: datetime
