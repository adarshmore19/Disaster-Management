"""Incident lifecycle service with transition state machine, PII redaction, and history."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, actor_has_permission
from app.models.geography import Locality
from app.models.operations import Incident, IncidentHistory, UserAccount
from app.modules.operations.common import (
    assert_version,
    geojson_col_expr,
    lonlat_to_utm_wkb,
    record_audit_event,
)
from app.schemas.geography import PaginationMeta
from app.schemas.operations import (
    IncidentAssignOfficerRequest,
    IncidentCreateRequest,
    IncidentDetailResponse,
    IncidentHistoryItem,
    IncidentItem,
    IncidentListResponse,
    IncidentNoteRequest,
    IncidentRejectRequest,
    IncidentTransitionRequest,
    IncidentUpdateRequest,
    IncidentVerifyRequest,
    PublicCitizenReportRequest,
)

INCIDENT_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"reported", "under_review", "rejected"},
    "reported": {"under_review", "verified", "rejected"},
    "under_review": {"verified", "rejected"},
    "verified": {"active", "assigned", "in_progress", "resolved", "closed"},
    "active": {"assigned", "in_progress", "resolved", "closed"},
    "assigned": {"in_progress", "resolved", "closed"},
    "in_progress": {"resolved", "closed"},
    "resolved": {"closed", "active"},
    "closed": set(),
    "rejected": set(),
}


def serialize_incident(
    inc: Incident,
    *,
    geojson_str: str | None,
    locality_name: str | None,
    officer_name: str | None,
    include_pii: bool,
) -> IncidentItem:
    return IncidentItem(
        id=str(inc.id),
        title=inc.title,
        description=inc.description,
        category=inc.category,
        hazard_type=inc.hazard_type,
        severity=inc.severity,
        status=inc.status,
        verification_status=inc.verification_status,
        locality_id=inc.locality_id,
        locality_name=locality_name,
        geometry=json.loads(geojson_str) if geojson_str else None,
        source=inc.source,
        reporter_name=inc.reporter_name if include_pii else None,
        reporter_contact=inc.reporter_contact if include_pii else None,
        evidence_references=list(inc.evidence_references),
        assigned_officer_id=(
            str(inc.assigned_officer_id) if (inc.assigned_officer_id and include_pii) else None
        ),
        assigned_officer_name=officer_name if include_pii else None,
        rejection_reason=inc.rejection_reason,
        is_test_data=inc.is_test_data,
        version=inc.version,
        created_by=inc.created_by if include_pii else "public_or_redacted",
        created_at=inc.created_at,
        updated_at=inc.updated_at,
    )


def _fetch_incident_row(db: Session, incident_id: uuid.UUID) -> Any:
    row = db.execute(
        select(
            Incident,
            geojson_col_expr(Incident.geom).label("geojson"),
            Locality.name.label("locality_name"),
            UserAccount.full_name.label("officer_name"),
        )
        .outerjoin(Locality, Locality.id == Incident.locality_id)
        .outerjoin(UserAccount, UserAccount.id == Incident.assigned_officer_id)
        .where(Incident.id == incident_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    return row


def create_incident(
    db: Session,
    payload: IncidentCreateRequest,
    *,
    actor: ActorContext,
) -> IncidentDetailResponse:
    if payload.locality_id is not None and db.get(Locality, payload.locality_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Locality {payload.locality_id} not found.",
        )

    wkb = lonlat_to_utm_wkb(payload.lon, payload.lat)
    now = datetime.now(UTC)
    inc = Incident(
        id=uuid.uuid4(),
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category,
        hazard_type=payload.hazard_type,
        severity=payload.severity,
        status=payload.status,
        verification_status="unverified",
        locality_id=payload.locality_id,
        geom=None,
        source=payload.source,
        reporter_name=payload.reporter_name,
        reporter_contact=payload.reporter_contact,
        evidence_references=payload.evidence_references,
        is_test_data=payload.is_test_data,
        version=1,
        created_by=actor.actor_id,
        created_at=now,
        updated_at=now,
    )
    if wkb is not None:
        from geoalchemy2.elements import WKBElement

        inc.geom = WKBElement(wkb, srid=32644)

    db.add(inc)
    hist = IncidentHistory(
        id=uuid.uuid4(),
        incident_id=inc.id,
        from_status=None,
        to_status=inc.status,
        changed_by=actor.actor_id,
        note="Incident reported",
        evidence_references=payload.evidence_references,
        created_at=now,
    )
    db.add(hist)
    record_audit_event(
        db,
        actor=actor,
        action="incident.created",
        entity_type="incident",
        entity_id=str(inc.id),
        new_state={"status": inc.status, "severity": inc.severity, "category": inc.category},
    )
    db.commit()
    return get_incident_detail(db, inc.id, actor=actor)


def create_public_citizen_report(
    db: Session,
    payload: PublicCitizenReportRequest,
    *,
    client_ip: str = "unknown",
) -> IncidentDetailResponse:
    """Create a strictly unverified public citizen report queued for officer review."""
    if payload.locality_id is not None and db.get(Locality, payload.locality_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Locality {payload.locality_id} not found.",
        )

    wkb = lonlat_to_utm_wkb(payload.lon, payload.lat)
    now = datetime.now(UTC)
    public_actor = ActorContext(
        actor_id="citizen_public_portal",
        role="public_viewer",
        authenticated=False,
        auth_method="public_submission",
    )
    inc = Incident(
        id=uuid.uuid4(),
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category,
        hazard_type=payload.hazard_type,
        severity=payload.severity,
        status="reported",
        verification_status="unverified",
        locality_id=payload.locality_id,
        geom=None,
        source="citizen_public_portal",
        reporter_name=None,
        reporter_contact=None,
        evidence_references=payload.evidence_references,
        is_test_data=False,
        version=1,
        created_by="citizen_public_portal",
        created_at=now,
        updated_at=now,
    )
    if wkb is not None:
        from geoalchemy2.elements import WKBElement

        inc.geom = WKBElement(wkb, srid=32644)

    db.add(inc)
    db.add(
        IncidentHistory(
            id=uuid.uuid4(),
            incident_id=inc.id,
            from_status=None,
            to_status="reported",
            changed_by="citizen_public_portal",
            note="Submitted via public citizen reporting workflow (awaiting officer verification)",
            evidence_references=payload.evidence_references,
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=public_actor,
        action="incident.public_reported",
        entity_type="incident",
        entity_id=str(inc.id),
        new_state={"status": "reported", "severity": inc.severity, "category": inc.category},
        metadata={"client_ip": client_ip},
    )
    db.commit()
    return get_incident_detail(db, inc.id, actor=public_actor)


def get_incident_detail(
    db: Session,
    incident_id: uuid.UUID,
    *,
    actor: ActorContext,
) -> IncidentDetailResponse:
    row = _fetch_incident_row(db, incident_id)
    inc: Incident = row.Incident
    if actor.role == "public_viewer" and (inc.status == "draft" or inc.is_test_data):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    include_pii = actor_has_permission(actor.role, "incidents:view_pii")
    base = serialize_incident(
        inc,
        geojson_str=row.geojson,
        locality_name=row.locality_name,
        officer_name=row.officer_name,
        include_pii=include_pii,
    )
    hist_rows = db.scalars(
        select(IncidentHistory)
        .where(IncidentHistory.incident_id == inc.id)
        .order_by(IncidentHistory.created_at.asc())
    ).all()
    history = [
        IncidentHistoryItem(
            id=str(h.id),
            from_status=h.from_status,
            to_status=h.to_status,
            changed_by=h.changed_by if include_pii else "operations_staff",
            note=h.note,
            evidence_references=list(h.evidence_references),
            created_at=h.created_at,
        )
        for h in hist_rows
    ]
    return IncidentDetailResponse(**base.model_dump(), history=history)


def list_incidents(
    db: Session,
    *,
    actor: ActorContext,
    status_filter: str | None = None,
    severity_filter: str | None = None,
    category_filter: str | None = None,
    verification_filter: str | None = None,
    locality_id: int | None = None,
    search: str | None = None,
    include_test_data: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> IncidentListResponse:
    stmt = (
        select(
            Incident,
            geojson_col_expr(Incident.geom).label("geojson"),
            Locality.name.label("locality_name"),
            UserAccount.full_name.label("officer_name"),
        )
        .outerjoin(Locality, Locality.id == Incident.locality_id)
        .outerjoin(UserAccount, UserAccount.id == Incident.assigned_officer_id)
    )
    is_public = actor.role == "public_viewer"
    if not include_test_data or is_public:
        stmt = stmt.where(Incident.is_test_data.is_(False))
    if is_public:
        stmt = stmt.where(Incident.status != "draft")
    if status_filter:
        stmt = stmt.where(Incident.status == status_filter)
    if severity_filter:
        stmt = stmt.where(Incident.severity == severity_filter)
    if category_filter:
        stmt = stmt.where(Incident.category == category_filter)
    if verification_filter:
        stmt = stmt.where(Incident.verification_status == verification_filter)
    if locality_id is not None:
        stmt = stmt.where(Incident.locality_id == locality_id)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Incident.title.ilike(pattern) | Incident.description.ilike(pattern))

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.execute(
        stmt.order_by(Incident.updated_at.desc()).limit(limit).offset(offset)
    ).all()
    include_pii = actor_has_permission(actor.role, "incidents:view_pii")
    items = [
        serialize_incident(
            r.Incident,
            geojson_str=r.geojson,
            locality_name=r.locality_name,
            officer_name=r.officer_name,
            include_pii=include_pii,
        )
        for r in rows
    ]
    return IncidentListResponse(
        items=items,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def update_incident(
    db: Session,
    incident_id: uuid.UUID,
    payload: IncidentUpdateRequest,
    *,
    actor: ActorContext,
) -> IncidentDetailResponse:
    inc = db.scalar(select(Incident).where(Incident.id == incident_id).with_for_update())
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    assert_version(inc.version, payload.expected_version, "Incident")

    prev = {"title": inc.title, "severity": inc.severity, "locality_id": inc.locality_id}
    if payload.title is not None:
        inc.title = payload.title.strip()
    if payload.description is not None:
        inc.description = payload.description.strip()
    if payload.severity is not None:
        inc.severity = payload.severity
    if payload.locality_id is not None:
        if db.get(Locality, payload.locality_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Locality not found.")
        inc.locality_id = payload.locality_id
    if payload.lon is not None and payload.lat is not None:
        from geoalchemy2.elements import WKBElement

        wkb = lonlat_to_utm_wkb(payload.lon, payload.lat)
        if wkb is not None:
            inc.geom = WKBElement(wkb, srid=32644)
    if payload.evidence_references is not None:
        inc.evidence_references = payload.evidence_references

    inc.version += 1
    inc.updated_at = datetime.now(UTC)
    record_audit_event(
        db,
        actor=actor,
        action="incident.updated",
        entity_type="incident",
        entity_id=str(inc.id),
        previous_state=prev,
        new_state={"title": inc.title, "severity": inc.severity, "locality_id": inc.locality_id},
    )
    db.commit()
    return get_incident_detail(db, inc.id, actor=actor)


def verify_incident(
    db: Session,
    incident_id: uuid.UUID,
    payload: IncidentVerifyRequest,
    *,
    actor: ActorContext,
) -> IncidentDetailResponse:
    inc = db.scalar(select(Incident).where(Incident.id == incident_id).with_for_update())
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    assert_version(inc.version, payload.expected_version, "Incident")

    if inc.verification_status in {"verified", "rejected"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Incident already has verification decision '{inc.verification_status}'.",
        )
    if "verified" not in INCIDENT_TRANSITIONS.get(inc.status, set()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Cannot verify incident from status '{inc.status}'.",
        )

    now = datetime.now(UTC)
    old_status = inc.status
    inc.status = "verified"
    inc.verification_status = "verified"
    if payload.evidence_references:
        merged = list(dict.fromkeys([*inc.evidence_references, *payload.evidence_references]))
        inc.evidence_references = merged
    inc.version += 1
    inc.updated_at = now

    db.add(
        IncidentHistory(
            id=uuid.uuid4(),
            incident_id=inc.id,
            from_status=old_status,
            to_status="verified",
            changed_by=actor.actor_id,
            note=payload.note or "Incident verified by authorized officer",
            evidence_references=payload.evidence_references,
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="incident.verified",
        entity_type="incident",
        entity_id=str(inc.id),
        previous_state={"status": old_status, "verification_status": "unverified"},
        new_state={"status": "verified", "verification_status": "verified"},
        reason=payload.note,
    )
    db.commit()
    return get_incident_detail(db, inc.id, actor=actor)


def reject_incident(
    db: Session,
    incident_id: uuid.UUID,
    payload: IncidentRejectRequest,
    *,
    actor: ActorContext,
) -> IncidentDetailResponse:
    inc = db.scalar(select(Incident).where(Incident.id == incident_id).with_for_update())
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    assert_version(inc.version, payload.expected_version, "Incident")
    if inc.verification_status in {"verified", "rejected"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Incident already has verification decision '{inc.verification_status}'.",
        )
    if "rejected" not in INCIDENT_TRANSITIONS.get(inc.status, set()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Cannot reject incident from status '{inc.status}'.",
        )

    now = datetime.now(UTC)
    old_status = inc.status
    inc.status = "rejected"
    inc.verification_status = "rejected"
    inc.rejection_reason = payload.reason.strip()
    inc.version += 1
    inc.updated_at = now

    db.add(
        IncidentHistory(
            id=uuid.uuid4(),
            incident_id=inc.id,
            from_status=old_status,
            to_status="rejected",
            changed_by=actor.actor_id,
            note=inc.rejection_reason,
            evidence_references=[],
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="incident.rejected",
        entity_type="incident",
        entity_id=str(inc.id),
        previous_state={"status": old_status},
        new_state={"status": "rejected", "verification_status": "rejected"},
        reason=inc.rejection_reason,
    )
    db.commit()
    return get_incident_detail(db, inc.id, actor=actor)


def assign_incident_officer(
    db: Session,
    incident_id: uuid.UUID,
    payload: IncidentAssignOfficerRequest,
    *,
    actor: ActorContext,
) -> IncidentDetailResponse:
    inc = db.scalar(select(Incident).where(Incident.id == incident_id).with_for_update())
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    assert_version(inc.version, payload.expected_version, "Incident")

    if inc.verification_status != "verified":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Incident must be verified before assigning an officer.",
        )

    try:
        officer_uuid = uuid.UUID(payload.officer_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid officer_id UUID."
        ) from exc
    officer = db.get(UserAccount, officer_uuid)
    if officer is None or not officer.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Active officer user not found."
        )

    now = datetime.now(UTC)
    old_officer = str(inc.assigned_officer_id) if inc.assigned_officer_id else None
    old_status = inc.status
    inc.assigned_officer_id = officer.id
    if inc.status in {"verified", "active"}:
        inc.status = "assigned"
    inc.version += 1
    inc.updated_at = now

    db.add(
        IncidentHistory(
            id=uuid.uuid4(),
            incident_id=inc.id,
            from_status=old_status,
            to_status=inc.status,
            changed_by=actor.actor_id,
            note=payload.note or f"Assigned to officer {officer.full_name}",
            evidence_references=[],
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="incident.assigned",
        entity_type="incident",
        entity_id=str(inc.id),
        previous_state={"assigned_officer_id": old_officer, "status": old_status},
        new_state={"assigned_officer_id": str(officer.id), "status": inc.status},
        reason=payload.note,
    )
    db.commit()
    return get_incident_detail(db, inc.id, actor=actor)


def transition_incident_status(
    db: Session,
    incident_id: uuid.UUID,
    payload: IncidentTransitionRequest,
    *,
    actor: ActorContext,
) -> IncidentDetailResponse:
    inc = db.scalar(select(Incident).where(Incident.id == incident_id).with_for_update())
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    assert_version(inc.version, payload.expected_version, "Incident")

    allowed = INCIDENT_TRANSITIONS.get(inc.status, set())
    if payload.to_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid incident state transition: {inc.status} -> {payload.to_status}.",
        )
    if payload.to_status == "verified":
        inc.verification_status = "verified"

    now = datetime.now(UTC)
    old_status = inc.status
    inc.status = payload.to_status
    inc.version += 1
    inc.updated_at = now

    db.add(
        IncidentHistory(
            id=uuid.uuid4(),
            incident_id=inc.id,
            from_status=old_status,
            to_status=payload.to_status,
            changed_by=actor.actor_id,
            note=payload.note,
            evidence_references=[],
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="incident.status_changed",
        entity_type="incident",
        entity_id=str(inc.id),
        previous_state={"status": old_status},
        new_state={"status": payload.to_status},
        reason=payload.note,
    )
    db.commit()
    return get_incident_detail(db, inc.id, actor=actor)


def add_incident_note(
    db: Session,
    incident_id: uuid.UUID,
    payload: IncidentNoteRequest,
    *,
    actor: ActorContext,
) -> IncidentDetailResponse:
    inc = db.scalar(select(Incident).where(Incident.id == incident_id).with_for_update())
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    assert_version(inc.version, payload.expected_version, "Incident")

    now = datetime.now(UTC)
    if payload.evidence_references:
        inc.evidence_references = list(
            dict.fromkeys([*inc.evidence_references, *payload.evidence_references])
        )
    inc.version += 1
    inc.updated_at = now
    db.add(
        IncidentHistory(
            id=uuid.uuid4(),
            incident_id=inc.id,
            from_status=inc.status,
            to_status=inc.status,
            changed_by=actor.actor_id,
            note=payload.note.strip(),
            evidence_references=payload.evidence_references,
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="incident.note_added",
        entity_type="incident",
        entity_id=str(inc.id),
        reason=payload.note.strip(),
    )
    db.commit()
    return get_incident_detail(db, inc.id, actor=actor)


def incidents_geojson(
    db: Session,
    *,
    actor: ActorContext,
    verified_only: bool = False,
    include_test_data: bool = False,
) -> dict[str, Any]:
    stmt = (
        select(Incident, geojson_col_expr(Incident.geom).label("geojson"))
        .where(Incident.geom.is_not(None))
    )
    is_public = actor.role == "public_viewer"
    if not include_test_data or is_public:
        stmt = stmt.where(Incident.is_test_data.is_(False))
    if is_public:
        stmt = stmt.where(Incident.status != "draft")
    if verified_only:
        stmt = stmt.where(Incident.verification_status == "verified")
    rows = db.execute(stmt.order_by(Incident.updated_at.desc()).limit(500)).all()
    include_pii = actor_has_permission(actor.role, "incidents:view_pii")
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": str(r.Incident.id),
                "geometry": json.loads(r.geojson),
                "properties": {
                    "id": str(r.Incident.id),
                    "title": r.Incident.title,
                    "category": r.Incident.category,
                    "severity": r.Incident.severity,
                    "status": r.Incident.status,
                    "verification_status": r.Incident.verification_status,
                    "is_verified": r.Incident.verification_status == "verified",
                    "is_test_data": r.Incident.is_test_data,
                    "reporter_name": r.Incident.reporter_name if include_pii else None,
                },
            }
            for r in rows
            if r.geojson
        ],
        "metadata": {"layer": "incidents", "output_crs": "EPSG:4326"},
    }
