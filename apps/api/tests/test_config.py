"""Tests for centralized configuration and environment validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_settings_are_secure() -> None:
    settings = Settings(_env_file=None)
    assert settings.debug is False
    assert settings.environment == "development"
    assert settings.operational_mode == "simulation"
    assert settings.emergency_number == "112"
    assert settings.cors_origins == ["http://localhost:3000"]


def test_cors_origins_parses_comma_separated_and_json() -> None:
    csv_settings = Settings(
        _env_file=None,
        cors_origins="http://localhost:3000, https://console.example.org",  # type: ignore[arg-type]
    )
    assert csv_settings.cors_origins == ["http://localhost:3000", "https://console.example.org"]

    json_settings = Settings(
        _env_file=None,
        cors_origins='["https://ops.example.org"]',  # type: ignore[arg-type]
    )
    assert json_settings.cors_origins == ["https://ops.example.org"]


def test_invalid_database_url_scheme_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="sqlite:///tmp/test.db")  # type: ignore[arg-type]


def test_production_rejects_debug_and_wildcard_cors() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="production", debug=True)

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            environment="production",
            cors_origins=["*"],
        )


def test_database_url_secret_is_masked_in_repr() -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://user:super_secret_pw@localhost:5432/db",  # type: ignore[arg-type]
    )
    assert "super_secret_pw" not in repr(settings)

