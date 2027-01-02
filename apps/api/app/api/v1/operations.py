"""Operations overview, import pipeline, contact directory, and immutable audit endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, get_optional_actor_context, require_permission
from app.db.session import get_db
from app.modules.operations.import_service import (
    approve_and_publish_import_batch,
    create_contact,
    list_contacts,
    list_import_batches,
    preview_operational_import,
)
from app.modules.operations.overview_service import build_operations_overview, list_audit_events
from app.schemas.operations import (
    AuditEventListResponse,
    ControlRoomContactCreateRequest,
    ControlRoomContactItem,
    ControlRoomContactListResponse,
    OperationalImportApproveRequest,
    OperationalImportBatchItem,
    OperationalImportBatchListResponse,
    OperationalImportPreviewRequest,
    OperationsOverviewResponse,
)

router = APIRouter(prefix="/operations", tags=["operations"])
audit_router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/overview", response_model=OperationsOverviewResponse)
def get_operations_overview_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    include_test_data: Annotated[bool, Query()] = False,
    state_code: Annotated[str | None, Query()] = None,
) -> OperationsOverviewResponse:
    """Return live aggregated metrics across national context and operational registries."""
    return build_operations_overview(
        db, actor=actor, include_test_data=include_test_data, state_code=state_code
    )


@router.get("/imports", response_model=OperationalImportBatchListResponse)
def list_import_batches_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _actor: Annotated[ActorContext, Depends(require_permission("operations:view"))],
    category: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> OperationalImportBatchListResponse:
    """List staged and published operational CSV/GeoJSON import batches."""
    return list_import_batches(db, category=category, limit=limit, offset=offset)


@router.post(
    "/imports/preview",
    response_model=OperationalImportBatchItem,
    status_code=status.HTTP_201_CREATED,
)
def preview_import_endpoint(
    payload: OperationalImportPreviewRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("resources:manage"))],
) -> OperationalImportBatchItem:
    """Validate & stage a Chandrapur operational CSV/GeoJSON dataset before officer approval."""
    return preview_operational_import(db, payload, actor=actor)


@router.post("/imports/{batch_id}/approve", response_model=OperationalImportBatchItem)
def approve_import_endpoint(
    batch_id: uuid.UUID,
    payload: OperationalImportApproveRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("incidents:verify"))],
) -> OperationalImportBatchItem:
    """Explicitly approve & publish valid rows from a staged operational import batch."""
    return approve_and_publish_import_batch(db, batch_id, payload, actor=actor)


@router.get("/contacts", response_model=ControlRoomContactListResponse)
def list_contacts_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _actor: Annotated[ActorContext, Depends(require_permission("operations:view"))],
    include_test_data: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ControlRoomContactListResponse:
    """List district emergency control-room and partner contacts (zero fabricated defaults)."""
    return list_contacts(db, include_test_data=include_test_data, limit=limit, offset=offset)


@router.post(
    "/contacts",
    response_model=ControlRoomContactItem,
    status_code=status.HTTP_201_CREATED,
)
def create_contact_endpoint(
    payload: ControlRoomContactCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("resources:manage"))],
) -> ControlRoomContactItem:
    """Register an official control-room or partner contact record."""
    return create_contact(db, payload, actor=actor)


@audit_router.get("", response_model=AuditEventListResponse)
def list_audit_events_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _actor: Annotated[ActorContext, Depends(require_permission("audit:read"))],
    action: Annotated[str | None, Query()] = None,
    entity_type: Annotated[str | None, Query()] = None,
    actor_id: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AuditEventListResponse:
    """Read-only paginated immutable audit ledger."""
    return list_audit_events(
        db,
        action=action,
        entity_type=entity_type,
        actor_id=actor_id,
        limit=limit,
        offset=offset,
    )
