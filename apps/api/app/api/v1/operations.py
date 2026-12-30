"""Operations overview aggregation and immutable audit log endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, require_permission
from app.db.session import get_db
from app.modules.operations.overview_service import build_operations_overview, list_audit_events
from app.schemas.operations import AuditEventListResponse, OperationsOverviewResponse

router = APIRouter(prefix="/operations", tags=["operations"])
audit_router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/overview", response_model=OperationsOverviewResponse)
def get_operations_overview_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("operations:view"))],
) -> OperationsOverviewResponse:
    """Return live aggregated metrics and recent activity across incidents, shelters, resources."""
    return build_operations_overview(db, actor=actor)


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

