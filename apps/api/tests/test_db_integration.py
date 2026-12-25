"""Live PostgreSQL + PostGIS integration tests (requires running database)."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.session import DatabaseManager
from app.main import create_app
from tests.conftest import IntegrationTestEnv


@pytest.mark.integration
def test_live_postgres_postgis_readiness_and_migrations(
    integration_env: IntegrationTestEnv,
) -> None:
    settings = integration_env.settings
    assert settings.database_url is not None, (
        "DATABASE_URL must be configured for integration tests"
    )

    alembic_cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    alembic_cfg.set_main_option(
        "script_location", str(Path(__file__).resolve().parent.parent / "migrations")
    )
    expected_head = ScriptDirectory.from_config(alembic_cfg).get_current_head()

    manager = DatabaseManager(settings)
    assert manager.engine is not None
    try:
        with manager.engine.connect() as conn:
            pg_version = str(conn.execute(text("SELECT version()")).scalar_one())
            postgis_version = str(conn.execute(text("SELECT PostGIS_Version()")).scalar_one())
            alembic_rev = str(
                conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            )
        assert "PostgreSQL" in pg_version
        assert postgis_version
        assert alembic_rev == expected_head
    finally:
        manager.dispose()

    app = create_app(settings)
    with TestClient(app) as client:
        response = client.get("/api/v1/ready")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ready"
    assert body["checks"]["database"]["status"] == "ok"
    assert body["checks"]["database"]["postgis_version"]
