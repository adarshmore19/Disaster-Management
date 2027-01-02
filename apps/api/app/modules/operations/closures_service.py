"""Verified road closure service (never asserts routes are safe when unrecorded)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from geoalchemy2.elements import WKBElement
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import ActorContext
from app.models.geography import Locality
from app.models.operations import RoadClosure, RoadClosureHistory
from app.modules.operations.common import (
    assert_version,
    geojson_col_expr,
    geojson_geometry_to_utm_wkb,
    lonlat_to_utm_wkb,
    record_audit_event,
)
from app.schemas.geography import PaginationMeta
from app.schemas.operations import (
    RoadClosureCreateRequest,
    RoadClosureHistoryItem,
    RoadClosureItem,
    RoadClosureListResponse,
    RoadClosureReopenRequest,
    RoadClosureUpdateRequest,
    RoadClosureVerifyRequest,
)


def _serialize_closure(
    db: Session,
    rc: RoadClosure,
    *,
    geojson_str: str | None,
    locality_name: str | None,
    include_private: bool = True,
) -> RoadClosureItem:
    hist_rows = db.scalars(
        select(RoadClosureHistory)
        .where(RoadClosureHistory.closure_id == rc.id)
        .order_by(RoadClosureHistory.created_at.asc())
    ).all()
    return RoadClosureItem(
        id=str(rc.id),
        road_identifier=rc.road_identifier,
        locality_id=rc.locality_id,
        locality_name=locality_name,
        geometry=json.loads(geojson_str) if geojson_str else None,
        reason=rc.reason,
        status=rc.status,
        verification_status=rc.verification_status,
        start_time=rc.start_time,
        expected_review_time=rc.expected_review_time,
        actual_reopening_time=rc.actual_reopening_time,
        reported_by=rc.reported_by if include_private else "operations_staff_redacted",
        verified_by=rc.verified_by if include_private else None,
        evidence_references=list(rc.evidence_references) if include_private else [],
        is_test_data=rc.is_test_data,
        version=rc.version,
        created_at=rc.created_at,
        updated_at=rc.updated_at,
        history=[
            RoadClosureHistoryItem(
                id=str(h.id),
                from_status=h.from_status,
                to_status=h.to_status,
                changed_by=h.changed_by if include_private else "operations_staff",
                note=h.note,
                created_at=h.created_at,
            )
            for h in hist_rows
        ],
    )


def _fetch_closure_item(db: Session, closure_id: uuid.UUID) -> RoadClosureItem:
    row = db.execute(
        select(
            RoadClosure,
            geojson_col_expr(RoadClosure.geom).label("geojson"),
            Locality.name.label("locality_name"),
        )
        .outerjoin(Locality, Locality.id == RoadClosure.locality_id)
        .where(RoadClosure.id == closure_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Road closure not found.")
    return _serialize_closure(
        db, row.RoadClosure, geojson_str=row.geojson, locality_name=row.locality_name
    )


def create_road_closure(
    db: Session, payload: RoadClosureCreateRequest, *, actor: ActorContext
) -> RoadClosureItem:
    if payload.locality_id is not None and db.get(Locality, payload.locality_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Locality not found.")

    wkb = (
        geojson_geometry_to_utm_wkb(payload.geometry)
        if payload.geometry is not None
        else lonlat_to_utm_wkb(payload.lon, payload.lat)
    )
    now = datetime.now(UTC)
    rc = RoadClosure(
        id=uuid.uuid4(),
        road_identifier=payload.road_identifier.strip(),
        geom=WKBElement(wkb, srid=32644) if wkb is not None else None,
        locality_id=payload.locality_id,
        reason=payload.reason.strip(),
        status=payload.status,
        verification_status="unverified",
        start_time=payload.start_time or now,
        expected_review_time=payload.expected_review_time,
        reported_by=actor.actor_id,
        evidence_references=payload.evidence_references,
        is_test_data=payload.is_test_data,
        version=1,
        created_at=now,
        updated_at=now,
    )
    db.add(rc)
    db.add(
        RoadClosureHistory(
            id=uuid.uuid4(),
            closure_id=rc.id,
            from_status=None,
            to_status=rc.status,
            changed_by=actor.actor_id,
            note=rc.reason,
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="road_closure.created",
        entity_type="road_closure",
        entity_id=str(rc.id),
        new_state={"road_identifier": rc.road_identifier, "status": rc.status},
    )
    db.commit()
    return _fetch_closure_item(db, rc.id)


def list_road_closures(
    db: Session,
    *,
    actor: ActorContext | None = None,
    status_filter: str | None = None,
    verification_filter: str | None = None,
    include_test_data: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> RoadClosureListResponse:
    is_public = actor is not None and actor.role == "public_viewer"
    stmt = select(
        RoadClosure,
        geojson_col_expr(RoadClosure.geom).label("geojson"),
        Locality.name.label("locality_name"),
    ).outerjoin(Locality, Locality.id == RoadClosure.locality_id)
    if not include_test_data or is_public:
        stmt = stmt.where(RoadClosure.is_test_data.is_(False))
    if status_filter:
        stmt = stmt.where(RoadClosure.status == status_filter)
    effective_verif = "verified" if is_public else verification_filter
    if effective_verif:
        stmt = stmt.where(RoadClosure.verification_status == effective_verif)
    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.execute(
        stmt.order_by(RoadClosure.updated_at.desc()).limit(limit).offset(offset)
    ).all()
    return RoadClosureListResponse(
        items=[
            _serialize_closure(
                db,
                r.RoadClosure,
                geojson_str=r.geojson,
                locality_name=r.locality_name,
                include_private=not is_public,
            )
            for r in rows
        ],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def update_road_closure(
    db: Session,
    closure_id: uuid.UUID,
    payload: RoadClosureUpdateRequest,
    *,
    actor: ActorContext,
) -> RoadClosureItem:
    rc = db.scalar(select(RoadClosure).where(RoadClosure.id == closure_id).with_for_update())
    if rc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Road closure not found.")
    assert_version(rc.version, payload.expected_version, "RoadClosure")

    if (
        payload.status in {"verified_closed", "partially_closed"}
        and rc.verification_status != "verified"
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Use verify endpoint before marking road closure verified_closed.",
        )

    prev = {"status": rc.status}
    if payload.reason is not None:
        rc.reason = payload.reason.strip()
    if payload.expected_review_time is not None:
        rc.expected_review_time = payload.expected_review_time
    if payload.status is not None:
        rc.status = payload.status
    rc.version += 1
    rc.updated_at = datetime.now(UTC)

    record_audit_event(
        db,
        actor=actor,
        action="road_closure.updated",
        entity_type="road_closure",
        entity_id=str(rc.id),
        previous_state=prev,
        new_state={"status": rc.status},
    )
    db.commit()
    return _fetch_closure_item(db, rc.id)


def verify_road_closure(
    db: Session,
    closure_id: uuid.UUID,
    payload: RoadClosureVerifyRequest,
    *,
    actor: ActorContext,
) -> RoadClosureItem:
    rc = db.scalar(select(RoadClosure).where(RoadClosure.id == closure_id).with_for_update())
    if rc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Road closure not found.")
    assert_version(rc.version, payload.expected_version, "RoadClosure")

    now = datetime.now(UTC)
    old_status = rc.status
    rc.status = payload.status
    rc.verification_status = "verified"
    rc.verified_by = actor.actor_id
    rc.version += 1
    rc.updated_at = now

    db.add(
        RoadClosureHistory(
            id=uuid.uuid4(),
            closure_id=rc.id,
            from_status=old_status,
            to_status=rc.status,
            changed_by=actor.actor_id,
            note=payload.note or "Closure verified by officer",
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="road_closure.verified",
        entity_type="road_closure",
        entity_id=str(rc.id),
        previous_state={"status": old_status, "verification_status": "unverified"},
        new_state={"status": rc.status, "verification_status": "verified"},
        reason=payload.note,
    )
    db.commit()
    return _fetch_closure_item(db, rc.id)


def reopen_road_closure(
    db: Session,
    closure_id: uuid.UUID,
    payload: RoadClosureReopenRequest,
    *,
    actor: ActorContext,
) -> RoadClosureItem:
    rc = db.scalar(select(RoadClosure).where(RoadClosure.id == closure_id).with_for_update())
    if rc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Road closure not found.")
    assert_version(rc.version, payload.expected_version, "RoadClosure")

    now = datetime.now(UTC)
    old_status = rc.status
    rc.status = "reopened"
    rc.actual_reopening_time = now
    rc.version += 1
    rc.updated_at = now

    db.add(
        RoadClosureHistory(
            id=uuid.uuid4(),
            closure_id=rc.id,
            from_status=old_status,
            to_status="reopened",
            changed_by=actor.actor_id,
            note=payload.note or "Road reopened",
            created_at=now,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="road_closure.reopened",
        entity_type="road_closure",
        entity_id=str(rc.id),
        previous_state={"status": old_status},
        new_state={"status": "reopened"},
        reason=payload.note,
    )
    db.commit()
    return _fetch_closure_item(db, rc.id)


def road_closures_geojson(
    db: Session,
    *,
    actor: ActorContext | None = None,
    verified_only: bool = True,
    include_test_data: bool = False,
) -> dict[str, Any]:
    is_public = actor is not None and actor.role == "public_viewer"
    stmt = (
        select(RoadClosure, geojson_col_expr(RoadClosure.geom).label("geojson"))
        .where(RoadClosure.geom.is_not(None))
    )
    if not include_test_data or is_public:
        stmt = stmt.where(RoadClosure.is_test_data.is_(False))
    if verified_only or is_public:
        stmt = stmt.where(
            RoadClosure.verification_status == "verified",
            RoadClosure.status.in_(["verified_closed", "partially_closed"]),
        )
    rows = db.execute(stmt.order_by(RoadClosure.updated_at.desc()).limit(500)).all()
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": str(r.RoadClosure.id),
                "geometry": json.loads(r.geojson),
                "properties": {
                    "id": str(r.RoadClosure.id),
                    "road_identifier": r.RoadClosure.road_identifier,
                    "status": r.RoadClosure.status,
                    "verification_status": r.RoadClosure.verification_status,
                    "reason": r.RoadClosure.reason,
                    "is_verified": r.RoadClosure.verification_status == "verified",
                    "is_test_data": r.RoadClosure.is_test_data,
                },
            }
            for r in rows
            if r.geojson
        ],
        "metadata": {"layer": "road_closures", "output_crs": "EPSG:4326"},
    }
