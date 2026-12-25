"""System health and dependency readiness checks."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from app.core.config import Settings
from app.db.session import DatabaseManager
from app.schemas.system import HealthResponse, ReadinessResponse


def build_health_response(settings: Settings) -> HealthResponse:
    """Return process liveness metadata."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        operational_mode=settings.operational_mode,
        emergency_number=settings.emergency_number,
        timestamp_utc=datetime.now(UTC),
    )


def build_readiness_response(
    settings: Settings, db_manager: DatabaseManager
) -> tuple[int, ReadinessResponse]:
    """Check critical dependencies and map to HTTP status code."""
    db_check = db_manager.check_readiness()
    overall: Literal["ready", "degraded", "unavailable"]
    if db_check.status == "ok":
        overall = "ready"
        http_status = 200
    elif db_check.status == "degraded":
        overall = "degraded"
        http_status = 503
    else:
        overall = "unavailable"
        http_status = 503

    return http_status, ReadinessResponse(
        status=overall,
        service=settings.app_name,
        version=settings.app_version,
        timestamp_utc=datetime.now(UTC),
        checks={"database": db_check},
    )

