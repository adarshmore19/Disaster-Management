"""Incident lifecycle endpoints under /api/v1/incidents."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.auth import (
    ActorContext,
    get_optional_actor_context,
    public_report_rate_limiter,
    require_permission,
)
from app.db.session import get_db
from app.modules.operations.incidents_service import (
    add_incident_note,
    assign_incident_officer,
    create_incident,
    create_public_citizen_report,
    get_incident_detail,
    incidents_geojson,
    list_incidents,
    reject_incident,
    transition_incident_status,
    update_incident,
    verify_incident,
)
from app.schemas.operations import (
    IncidentAssignOfficerRequest,
    IncidentCreateRequest,
    IncidentDetailResponse,
    IncidentListResponse,
    IncidentNoteRequest,
    IncidentRejectRequest,
    IncidentTransitionRequest,
    IncidentUpdateRequest,
    IncidentVerifyRequest,
    PublicCitizenReportRequest,
)

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("/geojson", response_model=dict[str, Any])
def get_incidents_geojson_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    verified_only: Annotated[bool, Query()] = False,
    include_test_data: Annotated[bool, Query()] = False,
) -> dict[str, Any]:
    """Return EPSG:4326 GeoJSON of incidents (clearly distinguishes verified vs unverified)."""
    return incidents_geojson(
        db, actor=actor, verified_only=verified_only, include_test_data=include_test_data
    )


@router.get("", response_model=IncidentListResponse)
def list_incidents_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    severity: Annotated[str | None, Query()] = None,
    category: Annotated[str | None, Query()] = None,
    verification_status: Annotated[str | None, Query()] = None,
    locality_id: Annotated[int | None, Query()] = None,
    search: Annotated[str | None, Query()] = None,
    include_test_data: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> IncidentListResponse:
    """List paginated incidents with filters and role-appropriate PII redaction."""
    return list_incidents(
        db,
        actor=actor,
        status_filter=status_filter,
        severity_filter=severity,
        category_filter=category,
        verification_filter=verification_status,
        locality_id=locality_id,
        search=search,
        include_test_data=include_test_data,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/public-report",
    response_model=IncidentDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_public_citizen_report_endpoint(
    payload: PublicCitizenReportRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> IncidentDetailResponse:
    """Rate-limited public citizen incident submission (always unverified/reported)."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"public-report:{client_ip}"
    public_report_rate_limiter.check_allowed(key, client_ip=client_ip)
    public_report_rate_limiter.record_failure(key, client_ip=client_ip)
    return create_public_citizen_report(db, payload, client_ip=client_ip)


@router.post("", response_model=IncidentDetailResponse, status_code=status.HTTP_201_CREATED)
def create_incident_endpoint(
    payload: IncidentCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("incidents:create"))],
) -> IncidentDetailResponse:
    """Create a new incident report (defaults to unverified)."""
    return create_incident(db, payload, actor=actor)


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
def get_incident_endpoint(
    incident_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
) -> IncidentDetailResponse:
    """Get detailed incident view and status transition history."""
    return get_incident_detail(db, incident_id, actor=actor)


@router.patch("/{incident_id}", response_model=IncidentDetailResponse)
def update_incident_endpoint(
    incident_id: uuid.UUID,
    payload: IncidentUpdateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("incidents:manage"))],
) -> IncidentDetailResponse:
    """Update incident details with optimistic concurrency protection."""
    return update_incident(db, incident_id, payload, actor=actor)


@router.post("/{incident_id}/verify", response_model=IncidentDetailResponse)
def verify_incident_endpoint(
    incident_id: uuid.UUID,
    payload: IncidentVerifyRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("incidents:verify"))],
) -> IncidentDetailResponse:
    """Verify an incident report (human officer decision)."""
    return verify_incident(db, incident_id, payload, actor=actor)


@router.post("/{incident_id}/reject", response_model=IncidentDetailResponse)
def reject_incident_endpoint(
    incident_id: uuid.UUID,
    payload: IncidentRejectRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("incidents:verify"))],
) -> IncidentDetailResponse:
    """Reject an unverified incident report with mandatory reason."""
    return reject_incident(db, incident_id, payload, actor=actor)


@router.post("/{incident_id}/assign", response_model=IncidentDetailResponse)
def assign_incident_endpoint(
    incident_id: uuid.UUID,
    payload: IncidentAssignOfficerRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("incidents:manage"))],
) -> IncidentDetailResponse:
    """Assign an officer to a verified incident."""
    return assign_incident_officer(db, incident_id, payload, actor=actor)


@router.post("/{incident_id}/transition", response_model=IncidentDetailResponse)
def transition_incident_endpoint(
    incident_id: uuid.UUID,
    payload: IncidentTransitionRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("incidents:manage"))],
) -> IncidentDetailResponse:
    """Advance incident lifecycle status following allowed state transitions."""
    return transition_incident_status(db, incident_id, payload, actor=actor)


@router.post("/{incident_id}/notes", response_model=IncidentDetailResponse)
def add_incident_note_endpoint(
    incident_id: uuid.UUID,
    payload: IncidentNoteRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("incidents:create"))],
) -> IncidentDetailResponse:
    """Append operational field note or evidence reference to incident history."""
    return add_incident_note(db, incident_id, payload, actor=actor)

