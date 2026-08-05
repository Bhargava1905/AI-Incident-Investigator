"""Validated application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """Runtime settings. Environment variables override these safe defaults."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4o-mini"
    use_mock_llm: bool = True
    llm_timeout_seconds: float = Field(default=30.0, ge=1.0, le=300.0)
    llm_max_retries: int = Field(default=2, ge=0, le=10)
    embedding_provider: Literal["sentence-transformers", "local-hashing"] = "local-hashing"
    embedding_model: str = "all-MiniLM-L6-v2"
    vector_db_path: Path = BASE_DIR / "vector_store" / "chroma_db"
    collection_name: str = "historical_incidents_v1"
    max_log_records: int = Field(default=50, ge=1, le=1000)
    rag_top_k: int = Field(default=3, ge=1, le=20)
    max_evidence_chars: int = Field(default=50_000, ge=10_000, le=200_000)

    logs_path: Path = BASE_DIR / "data" / "logs" / "application_logs.json"
    metrics_path: Path = BASE_DIR / "data" / "metrics" / "service_metrics.json"
    incidents_path: Path = BASE_DIR / "data" / "incidents" / "historical_incidents.json"
    deployments_path: Path = BASE_DIR / "data" / "deployments" / "deployment_history.json"

    @field_validator(
        "vector_db_path",
        "logs_path",
        "metrics_path",
        "incidents_path",
        "deployments_path",
        mode="before",
    )
    @classmethod
    def resolve_paths(cls, value: str | Path) -> Path:
        path = Path(value).expanduser()
        return path if path.is_absolute() else (BASE_DIR / path).resolve()

    @field_validator("collection_name", "openai_model", "embedding_model")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.app_env == "production":
            if not self.api_key or not self.api_key.get_secret_value():
                raise ValueError("API_KEY is required when APP_ENV=production")
            if not self.use_mock_llm and (
                not self.openai_api_key or not self.openai_api_key.get_secret_value()
            ):
                raise ValueError("OPENAI_API_KEY is required in production when USE_MOCK_LLM=false")
        return self

    def validate_data_files(self) -> list[str]:
        """Return readiness failures without leaking file contents."""
        errors = []
        for path in (
            self.logs_path,
            self.metrics_path,
            self.incidents_path,
            self.deployments_path,
        ):
            if not path.is_file():
                errors.append(f"missing data file: {path}")
            elif not path.stat().st_size:
                errors.append(f"empty data file: {path}")
        return errors


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
