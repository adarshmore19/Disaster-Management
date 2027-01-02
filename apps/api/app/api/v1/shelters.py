"""Verified shelter management endpoints under /api/v1/shelters."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, get_optional_actor_context, require_permission
from app.db.session import get_db
from app.modules.operations.shelters_service import (
    create_shelter,
    get_shelter_detail,
    list_shelters,
    shelters_geojson,
    update_shelter,
    update_shelter_occupancy,
    verify_shelter,
)
from app.schemas.operations import (
    ShelterCreateRequest,
    ShelterItem,
    ShelterListResponse,
    ShelterOccupancyRequest,
    ShelterUpdateRequest,
    ShelterVerifyRequest,
)

router = APIRouter(prefix="/shelters", tags=["shelters"])


@router.get("/geojson", response_model=dict[str, Any])
def get_shelters_geojson_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    verified_only: Annotated[bool, Query()] = True,
    include_test_data: Annotated[bool, Query()] = False,
) -> dict[str, Any]:
    """Return EPSG:4326 GeoJSON of shelters (public visitors see verified shelters only)."""
    return shelters_geojson(
        db, actor=actor, verified_only=verified_only, include_test_data=include_test_data
    )


@router.get("", response_model=ShelterListResponse)
def list_shelters_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    operational_status: Annotated[str | None, Query()] = None,
    verification_status: Annotated[str | None, Query()] = None,
    include_test_data: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ShelterListResponse:
    """List shelters (public read-only visitors see verified public shelter capacity)."""
    return list_shelters(
        db,
        actor=actor,
        status_filter=operational_status,
        verification_filter=verification_status,
        include_test_data=include_test_data,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=ShelterItem, status_code=status.HTTP_201_CREATED)
def create_shelter_endpoint(
    payload: ShelterCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("shelters:create"))],
) -> ShelterItem:
    """Register a shelter (remains unverified until explicit officer verification)."""
    return create_shelter(db, payload, actor=actor)


@router.get("/{shelter_id}", response_model=ShelterItem)
def get_shelter_endpoint(
    shelter_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
) -> ShelterItem:
    """Return single shelter record (public visitors restricted to verified shelters)."""
    return get_shelter_detail(db, shelter_id, actor=actor)


@router.patch("/{shelter_id}", response_model=ShelterItem)
def update_shelter_endpoint(
    shelter_id: uuid.UUID,
    payload: ShelterUpdateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("shelters:verify"))],
) -> ShelterItem:
    """Edit shelter attributes with capacity and verification invariants."""
    return update_shelter(db, shelter_id, payload, actor=actor)


@router.post("/{shelter_id}/verify", response_model=ShelterItem)
def verify_shelter_endpoint(
    shelter_id: uuid.UUID,
    payload: ShelterVerifyRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("shelters:verify"))],
) -> ShelterItem:
    """Verify a shelter so it can enter operational status."""
    return verify_shelter(db, shelter_id, payload, actor=actor)


@router.post("/{shelter_id}/occupancy", response_model=ShelterItem)
def update_shelter_occupancy_endpoint(
    shelter_id: uuid.UUID,
    payload: ShelterOccupancyRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("shelters:update_occupancy"))],
) -> ShelterItem:
    """Update real-time shelter occupancy within verified capacity limits."""
    return update_shelter_occupancy(db, shelter_id, payload, actor=actor)

