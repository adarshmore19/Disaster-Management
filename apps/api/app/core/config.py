"""Centralized environment-validated application settings."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "District Flood Action Console"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "staging", "production"] = "development"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    api_v1_prefix: str = "/api/v1"
    operational_mode: Literal["simulation", "pilot"] = "simulation"
    emergency_number: str = "112"

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    database_url: SecretStr | None = None
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=50)
    db_connect_timeout_seconds: int = Field(default=3, ge=1, le=30)

    auth_required: bool = False
    operator_api_key: SecretStr | None = None
    admin_api_key: SecretStr | None = None

    @field_validator("api_v1_prefix")
    @classmethod
    def _validate_api_prefix(cls, value: str) -> str:
        if not value.startswith("/"):
            raise ValueError("api_v1_prefix must start with '/'")
        return value.rstrip("/") or "/api/v1"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                if not isinstance(parsed, list) or not all(isinstance(x, str) for x in parsed):
                    raise ValueError("CORS_ORIGINS JSON must be a list of strings")
                return [item.strip() for item in parsed if item.strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        if isinstance(value, list) and all(isinstance(x, str) for x in value):
            return [item.strip() for item in value if item.strip()]
        raise ValueError("CORS_ORIGINS must be a JSON list or comma-separated string")

    @field_validator("database_url", mode="before")
    @classmethod
    def _validate_database_url(cls, value: object) -> object:
        if value is None:
            return None
        raw = value.get_secret_value() if isinstance(value, SecretStr) else str(value)
        stripped = raw.strip()
        if not stripped:
            return None
        allowed_prefixes = ("postgresql://", "postgresql+psycopg://", "postgresql+psycopg2://")
        if not stripped.startswith(allowed_prefixes):
            raise ValueError(
                "DATABASE_URL must use a PostgreSQL scheme (e.g., postgresql+psycopg://...)"
            )
        return stripped

    @model_validator(mode="after")
    def _enforce_secure_defaults(self) -> Settings:
        if self.environment == "production" and self.debug:
            raise ValueError("DEBUG cannot be true when ENVIRONMENT=production")
        if self.environment == "production" and "*" in self.cors_origins:
            raise ValueError("Wildcard CORS origin '*' is prohibited when ENVIRONMENT=production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()

