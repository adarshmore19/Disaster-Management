"""Shared system, readiness, and standard error response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

DependencyStatus = Literal["ok", "degraded", "unavailable"]


class HealthResponse(BaseModel):
    """Liveness response for GET /api/v1/health."""

    status: Literal["ok"]
    service: str
    version: str
    environment: str
    operational_mode: Literal["simulation", "pilot"]
    emergency_number: str
    timestamp_utc: datetime


class DependencyCheck(BaseModel):
    """Individual dependency readiness state."""

    status: DependencyStatus
    postgis_version: str | None = None
    detail: str | None = None


class ReadinessResponse(BaseModel):
    """Readiness response for GET /api/v1/ready."""

    status: Literal["ready", "degraded", "unavailable"]
    service: str
    version: str
    timestamp_utc: datetime
    checks: dict[str, DependencyCheck]


class ErrorDetail(BaseModel):
    """Standardized API error payload."""

    code: str
    message: str
    request_id: str | None = None
    details: list[dict[str, Any]] | None = None


class ErrorResponse(BaseModel):
    """Consistent wrapper for all error responses."""

    error: ErrorDetail

