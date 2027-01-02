"""Verified road closure lifecycle endpoints under /api/v1/road-closures."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, get_optional_actor_context, require_permission
from app.db.session import get_db
from app.modules.operations.closures_service import (
    create_road_closure,
    list_road_closures,
    reopen_road_closure,
    road_closures_geojson,
    update_road_closure,
    verify_road_closure,
)
from app.schemas.operations import (
    RoadClosureCreateRequest,
    RoadClosureItem,
    RoadClosureListResponse,
    RoadClosureReopenRequest,
    RoadClosureUpdateRequest,
    RoadClosureVerifyRequest,
)

router = APIRouter(prefix="/road-closures", tags=["road-closures"])


@router.get("/geojson", response_model=dict[str, Any])
def get_road_closures_geojson_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    verified_only: Annotated[bool, Query()] = True,
    include_test_data: Annotated[bool, Query()] = False,
) -> dict[str, Any]:
    """Return EPSG:4326 GeoJSON of road closures (public visitors see verified closures only)."""
    return road_closures_geojson(
        db, actor=actor, verified_only=verified_only, include_test_data=include_test_data
    )


@router.get("", response_model=RoadClosureListResponse)
def list_road_closures_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    verification_status: Annotated[str | None, Query()] = None,
    include_test_data: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RoadClosureListResponse:
    """List road closures with public-safe published filtering and officer attribution redaction."""
    return list_road_closures(
        db,
        actor=actor,
        status_filter=status_filter,
        verification_filter=verification_status,
        include_test_data=include_test_data,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=RoadClosureItem, status_code=status.HTTP_201_CREATED)
def create_road_closure_endpoint(
    payload: RoadClosureCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("closures:report"))],
) -> RoadClosureItem:
    """Report a road closure or obstruction (unverified until officer verification)."""
    return create_road_closure(db, payload, actor=actor)


@router.patch("/{closure_id}", response_model=RoadClosureItem)
def update_road_closure_endpoint(
    closure_id: uuid.UUID,
    payload: RoadClosureUpdateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("closures:verify"))],
) -> RoadClosureItem:
    """Update road closure reason or review window."""
    return update_road_closure(db, closure_id, payload, actor=actor)


@router.post("/{closure_id}/verify", response_model=RoadClosureItem)
def verify_road_closure_endpoint(
    closure_id: uuid.UUID,
    payload: RoadClosureVerifyRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("closures:verify"))],
) -> RoadClosureItem:
    """Verify a reported road closure (officer approval)."""
    return verify_road_closure(db, closure_id, payload, actor=actor)


@router.post("/{closure_id}/reopen", response_model=RoadClosureItem)
def reopen_road_closure_endpoint(
    closure_id: uuid.UUID,
    payload: RoadClosureReopenRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("closures:verify"))],
) -> RoadClosureItem:
    """Record reopening of a previously closed road (never makes blanket route-safety claims)."""
    return reopen_road_closure(db, closure_id, payload, actor=actor)

