"""System health and readiness endpoints under /api/v1."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.db.session import DatabaseManager
from app.schemas.system import HealthResponse, ReadinessResponse
from app.services.health import build_health_response, build_readiness_response

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse, summary="Service liveness")
def get_health(request: Request) -> HealthResponse:
    """Return basic service liveness and operational mode metadata."""
    settings: Settings = request.app.state.settings
    return build_health_response(settings)


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse}},
    summary="Dependency readiness",
)
def get_readiness(request: Request) -> JSONResponse:
    """Verify PostgreSQL and PostGIS connectivity before reporting readiness."""
    settings: Settings = request.app.state.settings
    db_manager: DatabaseManager = request.app.state.db_manager
    status_code, payload = build_readiness_response(settings, db_manager)
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))

