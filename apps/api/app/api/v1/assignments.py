"""Officer-approved response assignment and field progress endpoints under /api/v1/assignments."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, get_optional_actor_context, require_permission
from app.db.session import get_db
from app.modules.operations.resources_service import (
    apply_assignment_action,
    create_assignment,
    list_assignments,
    update_assignment_progress,
)
from app.schemas.operations import (
    AssignmentActionRequest,
    AssignmentCreateRequest,
    AssignmentItem,
    AssignmentListResponse,
    AssignmentProgressRequest,
)

router = APIRouter(prefix="/assignments", tags=["assignments"])


@router.get("", response_model=AssignmentListResponse)
def list_assignments_endpoint(
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_optional_actor_context)],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    incident_id: Annotated[uuid.UUID | None, Query()] = None,
    include_test_data: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AssignmentListResponse:
    """List assignments (public visitors see non-sensitive progress without responder PII)."""
    return list_assignments(
        db,
        actor=actor,
        status_filter=status_filter,
        incident_id=incident_id,
        include_test_data=include_test_data,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=AssignmentItem, status_code=status.HTTP_201_CREATED)
def create_assignment_endpoint(
    payload: AssignmentCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("assignments:create"))],
) -> AssignmentItem:
    """Create officer-approved assignment linking verified incident, responder, and resources."""
    return create_assignment(db, payload, actor=actor)


@router.post("/{assignment_id}/accept", response_model=AssignmentItem)
def accept_assignment_endpoint(
    assignment_id: uuid.UUID,
    payload: AssignmentActionRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("assignments:update_progress"))],
) -> AssignmentItem:
    """Accept pending responder assignment."""
    return apply_assignment_action(db, assignment_id, payload, to_status="accepted", actor=actor)


@router.post("/{assignment_id}/decline", response_model=AssignmentItem)
def decline_assignment_endpoint(
    assignment_id: uuid.UUID,
    payload: AssignmentActionRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("assignments:update_progress"))],
) -> AssignmentItem:
    """Decline pending responder assignment with mandatory reason and release resources."""
    return apply_assignment_action(db, assignment_id, payload, to_status="declined", actor=actor)


@router.post("/{assignment_id}/progress", response_model=AssignmentItem)
def progress_assignment_endpoint(
    assignment_id: uuid.UUID,
    payload: AssignmentProgressRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("assignments:update_progress"))],
) -> AssignmentItem:
    """Update field assignment lifecycle (en_route -> on_scene -> in_progress -> completed)."""
    return update_assignment_progress(db, assignment_id, payload, actor=actor)


@router.post("/{assignment_id}/complete", response_model=AssignmentItem)
def complete_assignment_endpoint(
    assignment_id: uuid.UUID,
    payload: AssignmentActionRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("assignments:update_progress"))],
) -> AssignmentItem:
    """Mark assignment completed and release attached resources back to available pool."""
    return apply_assignment_action(db, assignment_id, payload, to_status="completed", actor=actor)


@router.post("/{assignment_id}/cancel", response_model=AssignmentItem)
def cancel_assignment_endpoint(
    assignment_id: uuid.UUID,
    payload: AssignmentActionRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("assignments:create"))],
) -> AssignmentItem:
    """Cancel an assignment (Officer/Operator) and release attached resources."""
    return apply_assignment_action(db, assignment_id, payload, to_status="cancelled", actor=actor)
