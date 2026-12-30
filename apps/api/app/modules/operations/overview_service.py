"""Live operational overview aggregation and immutable audit ledger query service."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import ActorContext
from app.models.operations import (
    AuditEvent,
    Incident,
    ResponseAssignment,
    ResponseResource,
    RoadClosure,
    Shelter,
)
from app.modules.operations.closures_service import list_road_closures
from app.modules.operations.incidents_service import list_incidents
from app.modules.operations.resources_service import list_assignments
from app.schemas.geography import PaginationMeta
from app.schemas.operations import (
    AuditEventItem,
    AuditEventListResponse,
    OperationsOverviewResponse,
)


def serialize_audit_event(ev: AuditEvent) -> AuditEventItem:
    return AuditEventItem(
        id=str(ev.id),
        actor_id=ev.actor_id,
        actor_role=ev.actor_role,
        action=ev.action,
        entity_type=ev.entity_type,
        entity_id=ev.entity_id,
        previous_state=ev.previous_state,
        new_state=ev.new_state,
        reason=ev.reason,
        request_id=ev.request_id,
        metadata=ev.metadata_json,
        created_at=ev.created_at,
    )


def list_audit_events(
    db: Session,
    *,
    action: str | None = None,
    entity_type: str | None = None,
    actor_id: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> AuditEventListResponse:
    stmt = select(AuditEvent)
    if action:
        stmt = stmt.where(AuditEvent.action.ilike(f"%{action.strip()}%"))
    if entity_type:
        stmt = stmt.where(AuditEvent.entity_type == entity_type)
    if actor_id:
        stmt = stmt.where(AuditEvent.actor_id.ilike(f"%{actor_id.strip()}%"))

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.scalars(
        stmt.order_by(AuditEvent.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return AuditEventListResponse(
        items=[serialize_audit_event(r) for r in rows],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def build_operations_overview(
    db: Session, *, actor: ActorContext
) -> OperationsOverviewResponse:
    """Compute live real-time PostgreSQL aggregations across all Phase D operational tables."""
    inc_total = int(db.scalar(select(func.count(Incident.id))) or 0)
    inc_active = int(
        db.scalar(
            select(func.count(Incident.id)).where(
                Incident.status.in_(["verified", "active", "assigned", "in_progress"])
            )
        )
        or 0
    )
    inc_unverified = int(
        db.scalar(
            select(func.count(Incident.id)).where(Incident.verification_status == "unverified")
        )
        or 0
    )
    inc_critical = int(
        db.scalar(
            select(func.count(Incident.id)).where(
                Incident.severity == "critical",
                Incident.status.not_in(["resolved", "closed", "rejected"]),
            )
        )
        or 0
    )
    inc_resolved = int(
        db.scalar(
            select(func.count(Incident.id)).where(Incident.status.in_(["resolved", "closed"]))
        )
        or 0
    )

    res_available = int(
        db.scalar(
            select(func.count(ResponseResource.id)).where(
                ResponseResource.availability_status == "available"
            )
        )
        or 0
    )
    res_deployed = int(
        db.scalar(
            select(func.count(ResponseResource.id)).where(
                ResponseResource.availability_status.in_(["assigned", "deployed", "reserved"])
            )
        )
        or 0
    )
    res_unavailable = int(
        db.scalar(
            select(func.count(ResponseResource.id)).where(
                ResponseResource.availability_status.in_(["unavailable", "maintenance"])
            )
        )
        or 0
    )
    asgn_pending = int(
        db.scalar(
            select(func.count(ResponseAssignment.id)).where(
                ResponseAssignment.status.in_(
                    ["pending", "accepted", "en_route", "on_scene", "in_progress"]
                )
            )
        )
        or 0
    )

    sh_verified = int(
        db.scalar(
            select(func.count(Shelter.id)).where(Shelter.verification_status == "verified")
        )
        or 0
    )
    sh_operational = int(
        db.scalar(
            select(func.count(Shelter.id)).where(
                Shelter.verification_status == "verified",
                Shelter.operational_status.in_(["operational", "limited_capacity"]),
            )
        )
        or 0
    )
    sh_capacity = int(
        db.scalar(
            select(func.coalesce(func.sum(Shelter.capacity), 0)).where(
                Shelter.verification_status == "verified"
            )
        )
        or 0
    )
    sh_occupancy = int(
        db.scalar(
            select(func.coalesce(func.sum(Shelter.current_occupancy), 0)).where(
                Shelter.verification_status == "verified"
            )
        )
        or 0
    )

    rc_verified_closed = int(
        db.scalar(
            select(func.count(RoadClosure.id)).where(
                RoadClosure.verification_status == "verified",
                RoadClosure.status.in_(["verified_closed", "partially_closed"]),
            )
        )
        or 0
    )
    rc_unverified = int(
        db.scalar(
            select(func.count(RoadClosure.id)).where(
                RoadClosure.verification_status == "unverified"
            )
        )
        or 0
    )

    recent_inc = list_incidents(db, actor=actor, limit=6, offset=0).items
    recent_asgn = list_assignments(db, limit=6, offset=0).items
    recent_closures = list_road_closures(db, limit=6, offset=0).items
    recent_audit = list_audit_events(db, limit=8, offset=0).items

    return OperationsOverviewResponse(
        generated_at=datetime.now(UTC),
        data_freshness_note=(
            "Live PostgreSQL/PostGIS operational aggregation; counts reflect verified and reported "
            "records stored in DB with zero synthetic fallback."
        ),
        incidents={
            "total": inc_total,
            "active": inc_active,
            "unverified": inc_unverified,
            "critical": inc_critical,
            "resolved": inc_resolved,
        },
        resources={
            "available": res_available,
            "deployed": res_deployed,
            "unavailable": res_unavailable,
            "pending_assignments": asgn_pending,
        },
        shelters={
            "verified": sh_verified,
            "operational": sh_operational,
            "capacity": sh_capacity,
            "occupancy": sh_occupancy,
            "remaining_capacity": max(0, sh_capacity - sh_occupancy),
        },
        road_closures={
            "verified_closed": rc_verified_closed,
            "unverified": rc_unverified,
        },
        recent_incidents=recent_inc,
        recent_assignments=recent_asgn,
        recent_closures=recent_closures,
        recent_audit=recent_audit,
    )
