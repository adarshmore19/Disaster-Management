"""Shared pytest fixtures for backend unit and API tests."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def base_settings() -> Settings:
    """Return isolated test settings with no live database dependency."""
    return Settings(
        _env_file=None,
        environment="test",
        debug=False,
        log_level="WARNING",
        database_url=None,
        cors_origins=["http://localhost:3000"],
    )


@pytest.fixture
def client(base_settings: Settings) -> Iterator[TestClient]:
    """Yield a FastAPI TestClient running with lifespan hooks."""
    app = create_app(base_settings)
    with TestClient(app) as test_client:
        yield test_client

