"""Tests for health, readiness, and database-unavailable behavior."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.db.session import DatabaseManager
from app.main import create_app


def test_health_endpoint_returns_expected_metadata(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"Origin": "http://localhost:3000"})
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"

    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "District Flood Action Console"
    assert body["version"] == "0.1.0"
    assert body["operational_mode"] == "simulation"
    assert body["emergency_number"] == "112"
    assert "timestamp_utc" in body


def test_ready_reports_unavailable_when_database_not_configured(client: TestClient) -> None:
    response = client.get("/api/v1/ready")
    assert response.status_code == 503

    body = response.json()
    assert body["status"] == "unavailable"
    assert body["checks"]["database"]["status"] == "unavailable"
    assert body["checks"]["database"]["detail"] == "DATABASE_URL is not configured"


def test_ready_reports_unavailable_and_masks_credentials_when_db_unreachable() -> None:
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url="postgresql+psycopg://baduser:top_secret_pass@127.0.0.1:59999/nodb",  # type: ignore[arg-type]
        db_connect_timeout_seconds=1,
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "unavailable"
    assert body["checks"]["database"]["status"] == "unavailable"
    assert "top_secret_pass" not in response.text
    assert "baduser" not in response.text


def test_database_readiness_distinguishes_postgis_degraded_and_ok(
    base_settings: Settings,
) -> None:
    class _ScalarResult:
        def __init__(self, value: Any) -> None:
            self._value = value

        def scalar_one(self) -> Any:
            return self._value

    class _Conn:
        def __init__(self, postgis_version: str | None) -> None:
            self.postgis_version = postgis_version

        def __enter__(self) -> _Conn:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def execute(self, statement: object) -> _ScalarResult:
            sql = str(statement)
            if "PostGIS_Version" in sql:
                if self.postgis_version is None:
                    raise OperationalError("SELECT PostGIS_Version()", {}, Exception("missing"))
                return _ScalarResult(self.postgis_version)
            return _ScalarResult(1)

    class _Engine:
        def __init__(self, postgis_version: str | None) -> None:
            self.postgis_version = postgis_version

        def connect(self) -> _Conn:
            return _Conn(self.postgis_version)

    manager = DatabaseManager(base_settings)
    manager.engine = _Engine(postgis_version=None)  # type: ignore[assignment]
    degraded = manager.check_readiness()
    assert degraded.status == "degraded"

    manager.engine = _Engine(postgis_version="3.4 USE_GEOS=1")  # type: ignore[assignment]
    ready = manager.check_readiness()
    assert ready.status == "ok"
    assert ready.postgis_version == "3.4 USE_GEOS=1"

