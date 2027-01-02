"""Transactional resource allocation and human-approved response assignment coordination."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from geoalchemy2.elements import WKBElement
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import ActorContext
from app.models.geography import Locality
from app.models.operations import (
    AssignmentHistory,
    AssignmentResource,
    Incident,
    ResourceHistory,
    ResponseAssignment,
    ResponseResource,
    UserAccount,
)
from app.modules.operations.common import (
    assert_version,
    geojson_col_expr,
    lonlat_to_utm_wkb,
    record_audit_event,
)
from app.schemas.geography import PaginationMeta
from app.schemas.operations import (
    AssignmentActionRequest,
    AssignmentCreateRequest,
    AssignmentHistoryItem,
    AssignmentItem,
    AssignmentListResponse,
    AssignmentProgressRequest,
    ResourceAssignRequest,
    ResourceCreateRequest,
    ResourceDetailResponse,
    ResourceHistoryItem,
    ResourceItem,
    ResourceListResponse,
    ResourceReleaseRequest,
    ResourceUpdateRequest,
)

logger = logging.getLogger(__name__)

ASSIGNMENT_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"accepted", "declined", "cancelled"},
    "accepted": {"en_route", "on_scene", "in_progress", "completed", "cancelled"},
    "en_route": {"on_scene", "in_progress", "completed", "cancelled"},
    "on_scene": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "declined": set(),
    "completed": set(),
    "cancelled": set(),
}


def _serialize_resource(
    res: ResponseResource,
    *,
    geojson_str: str | None,
    include_private: bool = True,
) -> ResourceItem:
    return ResourceItem(
        id=str(res.id),
        name=res.name,
        category=res.category,
        quantity=res.quantity,
        unit=res.unit,
        current_location_text=(
            res.current_location_text
            if include_private
            else (
                "District public pool summary (staging location restricted)"
                if res.current_location_text
                else None
            )
        ),
        locality_id=res.locality_id,
        geometry=(json.loads(geojson_str) if geojson_str else None) if include_private else None,
        availability_status=res.availability_status,
        responsible_organization=res.responsible_organization,
        assigned_incident_id=str(res.assigned_incident_id) if res.assigned_incident_id else None,
        assigned_responder_id=(
            str(res.assigned_responder_id)
            if (res.assigned_responder_id and include_private)
            else None
        ),
        is_test_data=res.is_test_data,
        version=res.version,
        created_at=res.created_at,
        updated_at=res.updated_at,
    )


def create_resource(
    db: Session, payload: ResourceCreateRequest, *, actor: ActorContext
) -> ResourceDetailResponse:
    if payload.locality_id is not None and db.get(Locality, payload.locality_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Locality not found.")

    wkb = lonlat_to_utm_wkb(payload.lon, payload.lat)
    now = datetime.now(UTC)
    res = ResponseResource(
        id=uuid.uuid4(),
        name=payload.name.strip(),
        category=payload.category,
        quantity=payload.quantity,
        unit=payload.unit.strip(),
        current_location_text=payload.current_location_text,
        geom=WKBElement(wkb, srid=32644) if wkb is not None else None,
        locality_id=payload.locality_id,
        availability_status=payload.availability_status,
        responsible_organization=payload.responsible_organization.strip(),
        is_test_data=payload.is_test_data,
        version=1,
        created_at=now,
        updated_at=now,
    )
    db.add(res)
    db.add(
        ResourceHistory(
            id=uuid.uuid4(),
            resource_id=res.id,
            action="created",
            previous_status=None,
            new_status=res.availability_status,
            incident_id=None,
            actor_id=actor.actor_id,
            note="Resource registered",
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="resource.created",
        entity_type="response_resource",
        entity_id=str(res.id),
        new_state={"name": res.name, "category": res.category, "status": res.availability_status},
    )
    db.commit()
    return get_resource_detail(db, res.id)


def get_resource_detail(
    db: Session, resource_id: uuid.UUID, *, actor: ActorContext | None = None
) -> ResourceDetailResponse:
    is_public = actor is not None and actor.role == "public_viewer"
    row = db.execute(
        select(ResponseResource, geojson_col_expr(ResponseResource.geom).label("geojson")).where(
            ResponseResource.id == resource_id
        )
    ).first()
    if row is None or (is_public and row.ResponseResource.is_test_data):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")
    hist = db.scalars(
        select(ResourceHistory)
        .where(ResourceHistory.resource_id == resource_id)
        .order_by(ResourceHistory.created_at.asc())
    ).all()
    base = _serialize_resource(
        row.ResponseResource, geojson_str=row.geojson, include_private=not is_public
    )
    return ResourceDetailResponse(
        **base.model_dump(),
        history=[
            ResourceHistoryItem(
                id=str(h.id),
                action=h.action,
                previous_status=h.previous_status,
                new_status=h.new_status,
                incident_id=str(h.incident_id) if h.incident_id else None,
                actor_id=h.actor_id if not is_public else "operations_staff",
                note=h.note if not is_public else None,
                created_at=h.created_at,
            )
            for h in hist
        ],
    )


def list_resources(
    db: Session,
    *,
    actor: ActorContext | None = None,
    availability_filter: str | None = None,
    category_filter: str | None = None,
    search: str | None = None,
    include_test_data: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> ResourceListResponse:
    is_public = actor is not None and actor.role == "public_viewer"
    stmt = select(ResponseResource, geojson_col_expr(ResponseResource.geom).label("geojson"))
    if not include_test_data or is_public:
        stmt = stmt.where(ResponseResource.is_test_data.is_(False))
    if availability_filter:
        stmt = stmt.where(ResponseResource.availability_status == availability_filter)
    if category_filter:
        stmt = stmt.where(ResponseResource.category == category_filter)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            ResponseResource.name.ilike(pattern)
            | ResponseResource.responsible_organization.ilike(pattern)
        )
    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.execute(stmt.order_by(ResponseResource.name.asc()).limit(limit).offset(offset)).all()
    return ResourceListResponse(
        items=[
            _serialize_resource(
                r.ResponseResource, geojson_str=r.geojson, include_private=not is_public
            )
            for r in rows
        ],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def update_resource(
    db: Session,
    resource_id: uuid.UUID,
    payload: ResourceUpdateRequest,
    *,
    actor: ActorContext,
) -> ResourceDetailResponse:
    res = db.scalar(
        select(ResponseResource).where(ResponseResource.id == resource_id).with_for_update()
    )
    if res is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")
    assert_version(res.version, payload.expected_version, "Resource")

    prev = {"availability_status": res.availability_status, "quantity": res.quantity}
    if payload.name is not None:
        res.name = payload.name.strip()
    if payload.quantity is not None:
        res.quantity = payload.quantity
    if payload.current_location_text is not None:
        res.current_location_text = payload.current_location_text
    if payload.availability_status is not None:
        res.availability_status = payload.availability_status
    if payload.lon is not None and payload.lat is not None:
        wkb = lonlat_to_utm_wkb(payload.lon, payload.lat)
        if wkb is not None:
            res.geom = WKBElement(wkb, srid=32644)
    res.version += 1
    res.updated_at = datetime.now(UTC)

    record_audit_event(
        db,
        actor=actor,
        action="resource.updated",
        entity_type="response_resource",
        entity_id=str(res.id),
        previous_state=prev,
        new_state={"availability_status": res.availability_status, "quantity": res.quantity},
    )
    db.commit()
    return get_resource_detail(db, res.id)


def assign_resource(
    db: Session,
    resource_id: uuid.UUID,
    payload: ResourceAssignRequest,
    *,
    actor: ActorContext,
) -> ResourceDetailResponse:
    """Lock resource row with SELECT ... FOR UPDATE to guarantee zero double-assignment."""
    res = db.scalar(
        select(ResponseResource).where(ResponseResource.id == resource_id).with_for_update()
    )
    if res is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")
    assert_version(res.version, payload.expected_version, "Resource")

    if res.availability_status not in {"available", "reserved"}:
        logger.warning(
            "Resource double-assignment or unavailable allocation rejected",
            extra={"status_code": 409},
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Resource '{res.name}' is currently '{res.availability_status}' and cannot be "
                "double-assigned."
            ),
        )

    try:
        inc_uuid = uuid.UUID(payload.incident_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid incident_id UUID."
        ) from exc
    inc = db.get(Incident, inc_uuid)
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    resp_uuid: uuid.UUID | None = None
    if payload.responder_id:
        try:
            resp_uuid = uuid.UUID(payload.responder_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Invalid responder_id UUID.",
            ) from exc
        if db.get(UserAccount, resp_uuid) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Responder user not found."
            )

    now = datetime.now(UTC)
    prev_status = res.availability_status
    res.availability_status = "assigned"
    res.assigned_incident_id = inc.id
    res.assigned_responder_id = resp_uuid
    res.version += 1
    res.updated_at = now

    db.add(
        ResourceHistory(
            id=uuid.uuid4(),
            resource_id=res.id,
            action="assigned",
            previous_status=prev_status,
            new_status="assigned",
            incident_id=inc.id,
            actor_id=actor.actor_id,
            note=payload.note or f"Assigned to incident {inc.title}",
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="resource.assigned",
        entity_type="response_resource",
        entity_id=str(res.id),
        previous_state={"availability_status": prev_status},
        new_state={"availability_status": "assigned", "assigned_incident_id": str(inc.id)},
        reason=payload.note,
    )
    db.commit()
    return get_resource_detail(db, res.id)


def release_resource(
    db: Session,
    resource_id: uuid.UUID,
    payload: ResourceReleaseRequest,
    *,
    actor: ActorContext,
) -> ResourceDetailResponse:
    res = db.scalar(
        select(ResponseResource).where(ResponseResource.id == resource_id).with_for_update()
    )
    if res is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")
    assert_version(res.version, payload.expected_version, "Resource")

    now = datetime.now(UTC)
    prev_status = res.availability_status
    prev_inc = res.assigned_incident_id
    res.availability_status = "available"
    res.assigned_incident_id = None
    res.assigned_responder_id = None
    res.version += 1
    res.updated_at = now

    db.add(
        ResourceHistory(
            id=uuid.uuid4(),
            resource_id=res.id,
            action="released",
            previous_status=prev_status,
            new_status="available",
            incident_id=prev_inc,
            actor_id=actor.actor_id,
            note=payload.note or "Released back to available pool",
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="resource.released",
        entity_type="response_resource",
        entity_id=str(res.id),
        previous_state={"availability_status": prev_status},
        new_state={"availability_status": "available"},
        reason=payload.note,
    )
    db.commit()
    return get_resource_detail(db, res.id)


def resources_geojson(
    db: Session,
    *,
    actor: ActorContext | None = None,
    include_test_data: bool = False,
) -> dict[str, Any]:
    is_public = actor is not None and actor.role == "public_viewer"
    if is_public:
        # Never leak confidential stockpile/staging coordinates to unauthenticated visitors.
        return {
            "type": "FeatureCollection",
            "features": [],
            "metadata": {
                "layer": "resources",
                "output_crs": "EPSG:4326",
                "restricted_locations_redacted": True,
                "note": "Exact staging coordinates require authenticated officer access.",
            },
        }
    stmt = (
        select(ResponseResource, geojson_col_expr(ResponseResource.geom).label("geojson"))
        .where(ResponseResource.geom.is_not(None))
    )
    if not include_test_data:
        stmt = stmt.where(ResponseResource.is_test_data.is_(False))
    rows = db.execute(stmt.limit(500)).all()
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": str(r.ResponseResource.id),
                "geometry": json.loads(r.geojson),
                "properties": {
                    "id": str(r.ResponseResource.id),
                    "name": r.ResponseResource.name,
                    "category": r.ResponseResource.category,
                    "quantity": r.ResponseResource.quantity,
                    "unit": r.ResponseResource.unit,
                    "availability_status": r.ResponseResource.availability_status,
                    "is_test_data": r.ResponseResource.is_test_data,
                },
            }
            for r in rows
            if r.geojson
        ],
        "metadata": {"layer": "resources", "output_crs": "EPSG:4326"},
    }


def _serialize_assignment(
    db: Session, asgn: ResponseAssignment, *, include_private: bool = True
) -> AssignmentItem:
    inc = db.get(Incident, asgn.incident_id)
    responder = (
        db.get(UserAccount, asgn.responder_id) if (asgn.responder_id and include_private) else None
    )
    attached = db.execute(
        select(ResponseResource.id, ResponseResource.name)
        .join(AssignmentResource, AssignmentResource.resource_id == ResponseResource.id)
        .where(AssignmentResource.assignment_id == asgn.id)
    ).all()
    hist_rows = db.scalars(
        select(AssignmentHistory)
        .where(AssignmentHistory.assignment_id == asgn.id)
        .order_by(AssignmentHistory.created_at.asc())
    ).all()
    return AssignmentItem(
        id=str(asgn.id),
        incident_id=str(asgn.incident_id),
        incident_title=inc.title if inc else None,
        responder_id=(
            str(asgn.responder_id) if (asgn.responder_id and include_private) else None
        ),
        responder_name=responder.full_name if (responder and include_private) else None,
        resource_ids=[str(r[0]) for r in attached],
        resource_names=[str(r[1]) for r in attached],
        priority=asgn.priority,
        status=asgn.status,
        assigned_by=asgn.assigned_by if include_private else "operations_coordinator_redacted",
        decline_reason=asgn.decline_reason,
        operational_notes=asgn.operational_notes if include_private else None,
        version=asgn.version,
        created_at=asgn.created_at,
        accepted_at=asgn.accepted_at,
        started_at=asgn.started_at,
        completed_at=asgn.completed_at,
        updated_at=asgn.updated_at,
        history=[
            AssignmentHistoryItem(
                id=str(h.id),
                from_status=h.from_status,
                to_status=h.to_status,
                changed_by=h.changed_by if include_private else "operations_staff",
                reason=h.reason if include_private else None,
                created_at=h.created_at,
            )
            for h in hist_rows
        ],
    )


def create_assignment(
    db: Session,
    payload: AssignmentCreateRequest,
    *,
    actor: ActorContext,
) -> AssignmentItem:
    """Create human-approved response assignment locking any attached resources atomically."""
    try:
        inc_uuid = uuid.UUID(payload.incident_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid incident_id UUID."
        ) from exc
    inc = db.scalar(select(Incident).where(Incident.id == inc_uuid).with_for_update())
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    if inc.verification_status != "verified":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Assignments require a verified incident (human officer approval).",
        )

    resp_uuid: uuid.UUID | None = None
    if payload.responder_id:
        try:
            resp_uuid = uuid.UUID(payload.responder_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Invalid responder_id UUID.",
            ) from exc
        resp = db.get(UserAccount, resp_uuid)
        if resp is None or not resp.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Active responder not found."
            )

    locked_resources: list[ResponseResource] = []
    if payload.resource_ids:
        res_uuids: list[uuid.UUID] = []
        for raw_rid in dict.fromkeys(payload.resource_ids):
            try:
                res_uuids.append(uuid.UUID(raw_rid))
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail=f"Invalid resource_id UUID '{raw_rid}'.",
                ) from exc
        # Order lock acquisition consistently to avoid deadlocks.
        res_uuids.sort()
        for rid in res_uuids:
            r = db.scalar(
                select(ResponseResource).where(ResponseResource.id == rid).with_for_update()
            )
            if r is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail=f"Resource {rid} not found."
                )
            if r.availability_status not in {"available", "reserved"}:
                logger.warning(
                    "Assignment resource allocation rejected due to resource contention",
                    extra={"status_code": 409},
                )
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Resource '{r.name}' already '{r.availability_status}'.",
                )
            if r.is_test_data != inc.is_test_data:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail=(
                        "Cannot mix synthetic test fixtures with operational records "
                        "in an assignment."
                    ),
                )
            locked_resources.append(r)

    now = datetime.now(UTC)
    asgn = ResponseAssignment(
        id=uuid.uuid4(),
        incident_id=inc.id,
        responder_id=resp_uuid,
        priority=payload.priority,
        status="pending",
        assigned_by=actor.actor_id,
        operational_notes=payload.operational_notes,
        version=1,
        created_at=now,
        updated_at=now,
    )
    db.add(asgn)
    db.flush()

    for r in locked_resources:
        prev_r_status = r.availability_status
        r.availability_status = "assigned"
        r.assigned_incident_id = inc.id
        r.assigned_responder_id = resp_uuid
        r.version += 1
        r.updated_at = now
        db.add(AssignmentResource(id=uuid.uuid4(), assignment_id=asgn.id, resource_id=r.id))
        db.add(
            ResourceHistory(
                id=uuid.uuid4(),
                resource_id=r.id,
                action="assigned_via_coordination",
                previous_status=prev_r_status,
                new_status="assigned",
                incident_id=inc.id,
                actor_id=actor.actor_id,
                note=f"Assignment {asgn.id}",
                created_at=now,
            )
        )

    if inc.status in {"verified", "active"}:
        inc.status = "assigned"
        inc.version += 1
        inc.updated_at = now

    db.add(
        AssignmentHistory(
            id=uuid.uuid4(),
            assignment_id=asgn.id,
            from_status=None,
            to_status="pending",
            changed_by=actor.actor_id,
            reason=payload.operational_notes,
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="assignment.created",
        entity_type="response_assignment",
        entity_id=str(asgn.id),
        new_state={
            "incident_id": str(inc.id),
            "responder_id": str(resp_uuid) if resp_uuid else None,
            "resource_count": len(locked_resources),
        },
    )
    db.commit()
    return _serialize_assignment(db, asgn)


def list_assignments(
    db: Session,
    *,
    actor: ActorContext | None = None,
    status_filter: str | None = None,
    incident_id: uuid.UUID | None = None,
    include_test_data: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> AssignmentListResponse:
    is_public = actor is not None and actor.role == "public_viewer"
    stmt = select(ResponseAssignment)
    if not include_test_data or is_public:
        stmt = stmt.join(Incident, Incident.id == ResponseAssignment.incident_id).where(
            Incident.is_test_data.is_(False),
            Incident.status != "draft",
        )
    if status_filter:
        stmt = stmt.where(ResponseAssignment.status == status_filter)
    if incident_id is not None:
        stmt = stmt.where(ResponseAssignment.incident_id == incident_id)
    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.scalars(
        stmt.order_by(ResponseAssignment.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return AssignmentListResponse(
        items=[
            _serialize_assignment(db, a, include_private=not is_public) for a in rows
        ],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def _release_assignment_resources(
    db: Session, asgn: ResponseAssignment, *, actor: ActorContext, reason: str
) -> None:
    now = datetime.now(UTC)
    linked = db.scalars(
        select(ResponseResource)
        .join(AssignmentResource, AssignmentResource.resource_id == ResponseResource.id)
        .where(AssignmentResource.assignment_id == asgn.id)
        .with_for_update()
    ).all()
    for r in linked:
        if r.assigned_incident_id == asgn.incident_id:
            prev_st = r.availability_status
            r.availability_status = "available"
            r.assigned_incident_id = None
            r.assigned_responder_id = None
            r.version += 1
            r.updated_at = now
            db.add(
                ResourceHistory(
                    id=uuid.uuid4(),
                    resource_id=r.id,
                    action="released",
                    previous_status=prev_st,
                    new_status="available",
                    incident_id=asgn.incident_id,
                    actor_id=actor.actor_id,
                    note=reason,
                    created_at=now,
                )
            )


def transition_assignment(
    db: Session,
    assignment_id: uuid.UUID,
    *,
    to_status: str,
    expected_version: int,
    actor: ActorContext,
    reason: str | None = None,
    notes: str | None = None,
) -> AssignmentItem:
    asgn = db.scalar(
        select(ResponseAssignment)
        .where(ResponseAssignment.id == assignment_id)
        .with_for_update()
    )
    if asgn is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
    assert_version(asgn.version, expected_version, "Assignment")

    # If caller is a field_responder tied to a user account, verify they own this assignment.
    if (
        actor.role == "field_responder"
        and actor.user_id is not None
        and asgn.responder_id is not None
        and asgn.responder_id != actor.user_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Field responders may only update their own assignments.",
        )

    allowed = ASSIGNMENT_TRANSITIONS.get(asgn.status, set())
    if to_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid assignment state transition: {asgn.status} -> {to_status}.",
        )
    if to_status == "declined" and not (reason and reason.strip()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="A reason is required when declining an assignment.",
        )

    now = datetime.now(UTC)
    old_status = asgn.status
    asgn.status = to_status
    if to_status == "accepted" and asgn.accepted_at is None:
        asgn.accepted_at = now
    elif to_status in {"en_route", "on_scene", "in_progress"} and asgn.started_at is None:
        asgn.started_at = now
    elif to_status == "completed":
        asgn.completed_at = now
    elif to_status == "declined":
        asgn.decline_reason = reason
    if notes is not None:
        asgn.operational_notes = notes
    asgn.version += 1
    asgn.updated_at = now

    if to_status in {"declined", "completed", "cancelled"}:
        _release_assignment_resources(
            db, asgn, actor=actor, reason=f"Assignment {to_status}"
        )

    db.add(
        AssignmentHistory(
            id=uuid.uuid4(),
            assignment_id=asgn.id,
            from_status=old_status,
            to_status=to_status,
            changed_by=actor.actor_id,
            reason=reason or notes,
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action=f"assignment.{to_status}",
        entity_type="response_assignment",
        entity_id=str(asgn.id),
        previous_state={"status": old_status},
        new_state={"status": to_status},
        reason=reason or notes,
    )
    db.commit()
    return _serialize_assignment(db, asgn)


def apply_assignment_action(
    db: Session,
    assignment_id: uuid.UUID,
    payload: AssignmentActionRequest,
    *,
    to_status: str,
    actor: ActorContext,
) -> AssignmentItem:
    return transition_assignment(
        db,
        assignment_id,
        to_status=to_status,
        expected_version=payload.expected_version,
        actor=actor,
        reason=payload.reason,
    )


def update_assignment_progress(
    db: Session,
    assignment_id: uuid.UUID,
    payload: AssignmentProgressRequest,
    *,
    actor: ActorContext,
) -> AssignmentItem:
    return transition_assignment(
        db,
        assignment_id,
        to_status=payload.to_status,
        expected_version=payload.expected_version,
        actor=actor,
        notes=payload.operational_notes,
    )

