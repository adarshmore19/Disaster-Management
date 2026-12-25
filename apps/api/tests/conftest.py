"""Shared pytest fixtures for backend unit and isolated PostGIS integration tests."""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.core.config import Settings, get_settings
from app.db.session import DatabaseManager
from tests.integration_fixtures import (
    SYNTHETIC_DISTRICT_NAME,
    SyntheticFixtureSpec,
    seed_synthetic_gis_fixtures,
)


@dataclass(frozen=True)
class IntegrationTestEnv:
    """Isolated database settings and deterministic GIS fixture expectations."""

    settings: Settings
    spec: SyntheticFixtureSpec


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
    from app.main import create_app

    app = create_app(base_settings)
    with TestClient(app) as test_client:
        yield test_client


def _has_real_domain_data(settings: Settings) -> bool:
    """Detect whether configured DB already holds non-synthetic domain data (e.g. local dev)."""
    manager = DatabaseManager(settings)
    if manager.engine is None:
        return False
    try:
        with manager.engine.connect() as conn:
            has_districts_table = bool(
                conn.execute(
                    text(
                        "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
                        "WHERE table_schema = 'public' AND table_name = 'districts')"
                    )
                ).scalar_one()
            )
            if not has_districts_table:
                return False
            non_syn = int(
                conn.execute(
                    text("SELECT count(*) FROM districts WHERE name != :syn_name"),
                    {"syn_name": SYNTHETIC_DISTRICT_NAME},
                ).scalar_one()
            )
            return non_syn > 0
    finally:
        manager.dispose()


def _provision_sibling_test_db(configured_settings: Settings) -> Settings:
    """Provision sibling `<db>_test` DB locally so real Chandrapur dev data stays untouched."""
    assert configured_settings.database_url is not None
    raw_url = configured_settings.database_url.get_secret_value()
    url = make_url(raw_url)
    base_db = url.database or "flood_console"
    test_db = base_db if base_db.endswith("_test") else f"{base_db}_test"

    admin_url = url.set(database="postgres")
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :db_name"),
                {"db_name": test_db},
            ).scalar_one_or_none()
            if exists is None:
                # Safe identifier validation before DDL.
                if not test_db.replace("_", "").isalnum():
                    raise ValueError(f"Unsafe test database identifier: {test_db!r}")
                conn.execute(text(f'CREATE DATABASE "{test_db}"'))
    finally:
        admin_engine.dispose()

    test_url = url.set(database=test_db).render_as_string(hide_password=False)
    os.environ["DATABASE_URL"] = test_url
    get_settings.cache_clear()

    api_dir = Path(__file__).resolve().parent.parent
    alembic_cfg = Config(str(api_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(api_dir / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_url)
    command.upgrade(alembic_cfg, "head")
    return Settings(environment="test")


@pytest.fixture(scope="session")
def integration_env() -> Iterator[IntegrationTestEnv]:
    """Ensure all integration tests share one migrated DB seeded with synthetic GIS fixtures."""
    configured = Settings(environment="test")
    assert configured.database_url is not None, (
        "DATABASE_URL must be configured for integration tests"
    )

    prev_env_db = os.environ.get("DATABASE_URL")
    if _has_real_domain_data(configured):
        active_settings = _provision_sibling_test_db(configured)
    else:
        active_settings = configured

    manager = DatabaseManager(active_settings)
    assert manager.session_factory is not None
    try:
        with manager.session_factory() as session:
            spec = seed_synthetic_gis_fixtures(session)
        yield IntegrationTestEnv(settings=active_settings, spec=spec)
    finally:
        manager.dispose()
        if prev_env_db is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_env_db
        get_settings.cache_clear()
