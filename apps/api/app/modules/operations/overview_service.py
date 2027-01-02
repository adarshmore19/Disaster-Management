"""Live operational overview aggregation and immutable audit ledger query service."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, actor_has_permission
from app.models.national import AdminUnit, HistoricalDisaster
from app.models.operations import (
    AuditEvent,
    ControlRoomContact,
    Incident,
    OperationalImportBatch,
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
    db: Session,
    *,
    actor: ActorContext,
    include_test_data: bool = False,
    state_code: str | None = None,
) -> OperationsOverviewResponse:
    """Compute live real-time PostgreSQL aggregations (excluding synthetic drills by default)."""
    is_public = actor.role == "public_viewer"
    effective_test = include_test_data and not is_public

    inc_filter: list[Any] = [] if effective_test else [Incident.is_test_data.is_(False)]
    if is_public:
        inc_filter.append(Incident.status != "draft")
    res_filter = [] if effective_test else [ResponseResource.is_test_data.is_(False)]
    sh_filter = [] if effective_test else [Shelter.is_test_data.is_(False)]
    rc_filter = [] if effective_test else [RoadClosure.is_test_data.is_(False)]

    inc_total = int(db.scalar(select(func.count(Incident.id)).where(*inc_filter)) or 0)
    inc_active = int(
        db.scalar(
            select(func.count(Incident.id)).where(
                *inc_filter,
                Incident.status.in_(["verified", "active", "assigned", "in_progress"]),
            )
        )
        or 0
    )
    inc_unverified = int(
        db.scalar(
            select(func.count(Incident.id)).where(
                *inc_filter, Incident.verification_status == "unverified"
            )
        )
        or 0
    )
    inc_critical = int(
        db.scalar(
            select(func.count(Incident.id)).where(
                *inc_filter,
                Incident.severity == "critical",
                Incident.status.not_in(["resolved", "closed", "rejected"]),
            )
        )
        or 0
    )
    inc_resolved = int(
        db.scalar(
            select(func.count(Incident.id)).where(
                *inc_filter, Incident.status.in_(["resolved", "closed"])
            )
        )
        or 0
    )

    res_available = int(
        db.scalar(
            select(func.count(ResponseResource.id)).where(
                *res_filter, ResponseResource.availability_status == "available"
            )
        )
        or 0
    )
    res_deployed = int(
        db.scalar(
            select(func.count(ResponseResource.id)).where(
                *res_filter,
                ResponseResource.availability_status.in_(["assigned", "deployed", "reserved"]),
            )
        )
        or 0
    )
    res_unavailable = int(
        db.scalar(
            select(func.count(ResponseResource.id)).where(
                *res_filter,
                ResponseResource.availability_status.in_(["unavailable", "maintenance"]),
            )
        )
        or 0
    )
    asgn_stmt = select(func.count(ResponseAssignment.id)).where(
        ResponseAssignment.status.in_(
            ["pending", "accepted", "en_route", "on_scene", "in_progress"]
        )
    )
    if not effective_test:
        asgn_stmt = asgn_stmt.join(Incident, Incident.id == ResponseAssignment.incident_id).where(
            Incident.is_test_data.is_(False)
        )
    asgn_pending = int(db.scalar(asgn_stmt) or 0)

    sh_verified = int(
        db.scalar(
            select(func.count(Shelter.id)).where(
                *sh_filter, Shelter.verification_status == "verified"
            )
        )
        or 0
    )
    sh_unverified = (
        0
        if is_public
        else int(
            db.scalar(
                select(func.count(Shelter.id)).where(
                    *sh_filter, Shelter.verification_status == "unverified"
                )
            )
            or 0
        )
    )
    sh_operational = int(
        db.scalar(
            select(func.count(Shelter.id)).where(
                *sh_filter,
                Shelter.verification_status == "verified",
                Shelter.operational_status.in_(["operational", "limited_capacity"]),
            )
        )
        or 0
    )
    sh_capacity = int(
        db.scalar(
            select(func.coalesce(func.sum(Shelter.capacity), 0)).where(
                *sh_filter, Shelter.verification_status == "verified"
            )
        )
        or 0
    )
    sh_occupancy = int(
        db.scalar(
            select(func.coalesce(func.sum(Shelter.current_occupancy), 0)).where(
                *sh_filter, Shelter.verification_status == "verified"
            )
        )
        or 0
    )

    rc_verified_closed = int(
        db.scalar(
            select(func.count(RoadClosure.id)).where(
                *rc_filter,
                RoadClosure.verification_status == "verified",
                RoadClosure.status.in_(["verified_closed", "partially_closed"]),
            )
        )
        or 0
    )
    rc_unverified = int(
        db.scalar(
            select(func.count(RoadClosure.id)).where(
                *rc_filter, RoadClosure.verification_status == "unverified"
            )
        )
        or 0
    )

    contacts_verified = int(
        db.scalar(
            select(func.count(ControlRoomContact.id)).where(
                ControlRoomContact.is_test_data.is_(False),
                ControlRoomContact.verification_status == "verified",
            )
        )
        or 0
    )
    published_imports = int(
        db.scalar(
            select(func.count(OperationalImportBatch.id)).where(
                OperationalImportBatch.is_test_data.is_(False),
                OperationalImportBatch.status == "published",
            )
        )
        or 0
    )
    excluded_test_incidents = int(
        db.scalar(select(func.count(Incident.id)).where(Incident.is_test_data.is_(True))) or 0
    )

    missing_datasets: list[str] = []
    if sh_verified == 0:
        missing_datasets.append("verified_shelters")
    if (res_available + res_deployed + res_unavailable) == 0:
        missing_datasets.append("response_resources")
    if (rc_verified_closed + rc_unverified) == 0:
        missing_datasets.append("road_closures")
    if contacts_verified == 0:
        missing_datasets.append("control_room_contacts")

    recent_inc = list_incidents(
        db, actor=actor, include_test_data=effective_test, limit=6, offset=0
    ).items
    recent_asgn = list_assignments(
        db, actor=actor, include_test_data=effective_test, limit=6, offset=0
    ).items
    recent_closures = list_road_closures(
        db, actor=actor, include_test_data=effective_test, limit=6, offset=0
    ).items
    recent_audit = (
        list_audit_events(db, limit=8, offset=0).items
        if actor_has_permission(actor.role, "audit:read")
        else []
    )

    hist_filter = (
        [HistoricalDisaster.state_name.ilike(f"%{state_code.strip()}%")]
        if state_code and state_code.strip()
        else []
    )
    total_national_events = int(
        db.scalar(select(func.count(HistoricalDisaster.id)).where(*hist_filter)) or 0
    )
    states_covered = int(
        db.scalar(
            select(func.count(AdminUnit.id)).where(
                AdminUnit.country_iso3 == "IND",
                AdminUnit.level.in_(["state", "union_territory"]),
            )
        )
        or 0
    )
    districts_covered = int(
        db.scalar(
            select(func.count(AdminUnit.id)).where(
                AdminUnit.country_iso3 == "IND", AdminUnit.level == "district"
            )
        )
        or 0
    )
    pilot_villages = int(
        db.scalar(
            select(func.count(AdminUnit.id)).where(
                AdminUnit.country_iso3 == "IND",
                AdminUnit.level == "village",
                AdminUnit.district_name == "Chandrapur",
            )
        )
        or 0
    )

    active_region = state_code.strip() if state_code and state_code.strip() else "All India"
    access_mode = "public_readonly" if is_public else "officer"
    return OperationsOverviewResponse(
        generated_at=datetime.now(UTC),
        data_freshness_note=(
            "Live PostgreSQL/PostGIS national & pilot aggregation; unauthenticated callers "
            "receive public-safe operational intelligence with PII and logistics redacted."
        ),
        access_mode=access_mode,
        geographic_scope={
            "country": "India",
            "default_view": "national",
            "active_region": active_region,
            "pilot_region": "Chandrapur District, Maharashtra",
            "village_coverage_note": (
                f"National coverage at State ({states_covered}) & District ({districts_covered}); "
                f"verified village polygons in Chandrapur pilot ({pilot_villages})."
            ),
        },
        national_context={
            "historical_events_count": total_national_events,
            "states_and_uts": states_covered,
            "districts_mapped": districts_covered,
            "chandrapur_pilot_villages": pilot_villages,
        },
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
            "unverified": sh_unverified,
            "operational": sh_operational,
            "capacity": sh_capacity,
            "occupancy": sh_occupancy,
            "remaining_capacity": max(0, sh_capacity - sh_occupancy),
        },
        road_closures={
            "verified_closed": rc_verified_closed,
            "unverified": 0 if is_public else rc_unverified,
        },
        data_quality={
            "missing_datasets": missing_datasets,
            "verified_contacts": 0 if is_public else contacts_verified,
            "published_import_batches": 0 if is_public else published_imports,
            "excluded_test_incidents": (
                excluded_test_incidents if (not effective_test and not is_public) else 0
            ),
            "access_policy_note": (
                "Public read-only operational summary (PII, draft incidents, audit ledger & "
                "stockpile locations restricted to authorized officers)."
                if is_public
                else "Authenticated emergency officer session."
            ),
            "route_safety_disclaimer": (
                "Absence of road closures never guarantees passable or safe routes."
            ),
        },
        recent_incidents=recent_inc,
        recent_assignments=recent_asgn,
        recent_closures=recent_closures,
        recent_audit=recent_audit,
    )
