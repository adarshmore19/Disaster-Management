"""Response resource registry endpoints under /api/v1/resources."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, get_optional_actor_context, require_permission
from app.db.session import get_db
from app.modules.operations.resources_service import (
    assign_resource,
    create_resource,
    get_resource_detail,
    list_resources,
    release_resource,
    resources_geojson,
    update_resource,
)
from app.schemas.operations import (
    ResourceAssignRequest,
    ResourceCreateRequest,
    ResourceDetailResponse,
    ResourceListResponse,
    ResourceReleaseRequest,
    ResourceUpdateRequest,
)

router = APIRouter(prefix="/resources", tags=["resources"])


@router.get("/geojson", response_model=dict[str, Any])
def get_resources_geojson_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    include_test_data: Annotated[bool, Query()] = False,
) -> dict[str, Any]:
    """Return officer GeoJSON (public visitors omit sensitive stockpile locations)."""
    return resources_geojson(db, actor=actor, include_test_data=include_test_data)


@router.get("", response_model=ResourceListResponse)
def list_resources_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    availability_status: Annotated[str | None, Query()] = None,
    category: Annotated[str | None, Query()] = None,
    search: Annotated[str | None, Query()] = None,
    include_test_data: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ResourceListResponse:
    """Search and filter public emergency response resources (exact logistics redacted publicly)."""
    return list_resources(
        db,
        actor=actor,
        availability_filter=availability_status,
        category_filter=category,
        search=search,
        include_test_data=include_test_data,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=ResourceDetailResponse, status_code=status.HTTP_201_CREATED)
def create_resource_endpoint(
    payload: ResourceCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("resources:manage"))],
) -> ResourceDetailResponse:
    """Register a new response vehicle, equipment stock, or team."""
    return create_resource(db, payload, actor=actor)


@router.get("/{resource_id}", response_model=ResourceDetailResponse)
def get_resource_endpoint(
    resource_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
) -> ResourceDetailResponse:
    """Return single resource record with officer-scoped logistics redaction for public callers."""
    return get_resource_detail(db, resource_id, actor=actor)


@router.patch("/{resource_id}", response_model=ResourceDetailResponse)
def update_resource_endpoint(
    resource_id: uuid.UUID,
    payload: ResourceUpdateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("resources:manage"))],
) -> ResourceDetailResponse:
    """Update resource quantity, location, or maintenance status."""
    return update_resource(db, resource_id, payload, actor=actor)


@router.post("/{resource_id}/assign", response_model=ResourceDetailResponse)
def assign_resource_endpoint(
    resource_id: uuid.UUID,
    payload: ResourceAssignRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("resources:assign"))],
) -> ResourceDetailResponse:
    """Transactionally allocate resource to an incident (returns 409 if already assigned)."""
    return assign_resource(db, resource_id, payload, actor=actor)


@router.post("/{resource_id}/release", response_model=ResourceDetailResponse)
def release_resource_endpoint(
    resource_id: uuid.UUID,
    payload: ResourceReleaseRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("resources:assign"))],
) -> ResourceDetailResponse:
    """Release an assigned resource back to available pool."""
    return release_resource(db, resource_id, payload, actor=actor)

