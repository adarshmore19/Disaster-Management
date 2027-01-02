"""Verified shelter management service with capacity, occupancy, and verification invariants."""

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
from app.models.operations import Shelter
from app.modules.operations.common import (
    assert_version,
    geojson_col_expr,
    lonlat_to_utm_wkb,
    record_audit_event,
)
from app.schemas.geography import PaginationMeta
from app.schemas.operations import (
    ShelterCreateRequest,
    ShelterItem,
    ShelterListResponse,
    ShelterOccupancyRequest,
    ShelterUpdateRequest,
    ShelterVerifyRequest,
)


def serialize_shelter(
    sh: Shelter,
    *,
    geojson_str: str | None,
    locality_name: str | None,
    include_private: bool = True,
) -> ShelterItem:
    return ShelterItem(
        id=str(sh.id),
        name=sh.name,
        address=sh.address,
        locality_id=sh.locality_id,
        locality_name=locality_name,
        geometry=json.loads(geojson_str) if geojson_str else None,
        capacity=sh.capacity,
        current_occupancy=sh.current_occupancy,
        available_capacity=max(0, sh.capacity - sh.current_occupancy),
        facility_type=sh.facility_type,
        accessibility_notes=sh.accessibility_notes if include_private else None,
        has_medical=sh.has_medical,
        has_water=sh.has_water,
        has_food=sh.has_food,
        has_electricity=sh.has_electricity,
        operational_status=sh.operational_status,
        verification_status=sh.verification_status,
        verified_by=sh.verified_by if include_private else None,
        data_source=sh.data_source,
        is_test_data=sh.is_test_data,
        version=sh.version,
        created_at=sh.created_at,
        updated_at=sh.updated_at,
    )


def _fetch_shelter_item(
    db: Session, shelter_id: uuid.UUID, *, include_private: bool = True
) -> ShelterItem:
    row = db.execute(
        select(
            Shelter,
            geojson_col_expr(Shelter.geom).label("geojson"),
            Locality.name.label("locality_name"),
        )
        .outerjoin(Locality, Locality.id == Shelter.locality_id)
        .where(Shelter.id == shelter_id)
    ).first()
    if row is None or (
        not include_private
        and (row.Shelter.verification_status != "verified" or row.Shelter.is_test_data)
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shelter not found.")
    return serialize_shelter(
        row.Shelter,
        geojson_str=row.geojson,
        locality_name=row.locality_name,
        include_private=include_private,
    )


def create_shelter(
    db: Session, payload: ShelterCreateRequest, *, actor: ActorContext
) -> ShelterItem:
    if payload.current_occupancy > payload.capacity:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="current_occupancy cannot exceed capacity.",
        )
    if payload.locality_id is not None and db.get(Locality, payload.locality_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Locality not found.")

    wkb = lonlat_to_utm_wkb(payload.lon, payload.lat)
    now = datetime.now(UTC)
    sh = Shelter(
        id=uuid.uuid4(),
        name=payload.name.strip(),
        address=payload.address.strip(),
        geom=WKBElement(wkb, srid=32644) if wkb is not None else None,
        locality_id=payload.locality_id,
        capacity=payload.capacity,
        current_occupancy=payload.current_occupancy,
        facility_type=payload.facility_type,
        accessibility_notes=payload.accessibility_notes,
        has_medical=payload.has_medical,
        has_water=payload.has_water,
        has_food=payload.has_food,
        has_electricity=payload.has_electricity,
        operational_status="unverified",
        verification_status="unverified",
        data_source=payload.data_source,
        is_test_data=payload.is_test_data,
        version=1,
        created_at=now,
        updated_at=now,
    )
    db.add(sh)
    record_audit_event(
        db,
        actor=actor,
        action="shelter.created",
        entity_type="shelter",
        entity_id=str(sh.id),
        new_state={"name": sh.name, "capacity": sh.capacity, "verification_status": "unverified"},
    )
    db.commit()
    return _fetch_shelter_item(db, sh.id)


def list_shelters(
    db: Session,
    *,
    actor: ActorContext | None = None,
    status_filter: str | None = None,
    verification_filter: str | None = None,
    include_test_data: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> ShelterListResponse:
    is_public = actor is not None and actor.role == "public_viewer"
    stmt = select(
        Shelter,
        geojson_col_expr(Shelter.geom).label("geojson"),
        Locality.name.label("locality_name"),
    ).outerjoin(Locality, Locality.id == Shelter.locality_id)
    if not include_test_data or is_public:
        stmt = stmt.where(Shelter.is_test_data.is_(False))
    if status_filter:
        stmt = stmt.where(Shelter.operational_status == status_filter)
    effective_verif = "verified" if is_public else verification_filter
    if effective_verif:
        stmt = stmt.where(Shelter.verification_status == effective_verif)

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.execute(stmt.order_by(Shelter.name.asc()).limit(limit).offset(offset)).all()
    return ShelterListResponse(
        items=[
            serialize_shelter(
                r.Shelter,
                geojson_str=r.geojson,
                locality_name=r.locality_name,
                include_private=not is_public,
            )
            for r in rows
        ],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def get_shelter_detail(
    db: Session, shelter_id: uuid.UUID, *, actor: ActorContext | None = None
) -> ShelterItem:
    is_public = actor is not None and actor.role == "public_viewer"
    return _fetch_shelter_item(db, shelter_id, include_private=not is_public)


def update_shelter(
    db: Session,
    shelter_id: uuid.UUID,
    payload: ShelterUpdateRequest,
    *,
    actor: ActorContext,
) -> ShelterItem:
    sh = db.scalar(select(Shelter).where(Shelter.id == shelter_id).with_for_update())
    if sh is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shelter not found.")
    assert_version(sh.version, payload.expected_version, "Shelter")

    new_cap = payload.capacity if payload.capacity is not None else sh.capacity
    if sh.current_occupancy > new_cap:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="New capacity cannot be below current occupancy.",
        )

    new_op_status = payload.operational_status or sh.operational_status
    if sh.verification_status == "unverified" and new_op_status in {
        "operational",
        "limited_capacity",
        "full",
    }:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Unverified shelter cannot enter operational/limited/full before verification.",
        )

    prev = {"operational_status": sh.operational_status, "capacity": sh.capacity}
    if payload.name is not None:
        sh.name = payload.name.strip()
    if payload.address is not None:
        sh.address = payload.address.strip()
    sh.capacity = new_cap
    if payload.accessibility_notes is not None:
        sh.accessibility_notes = payload.accessibility_notes
    if payload.has_medical is not None:
        sh.has_medical = payload.has_medical
    if payload.has_water is not None:
        sh.has_water = payload.has_water
    if payload.has_food is not None:
        sh.has_food = payload.has_food
    if payload.has_electricity is not None:
        sh.has_electricity = payload.has_electricity
    sh.operational_status = new_op_status
    sh.version += 1
    sh.updated_at = datetime.now(UTC)

    record_audit_event(
        db,
        actor=actor,
        action="shelter.updated",
        entity_type="shelter",
        entity_id=str(sh.id),
        previous_state=prev,
        new_state={"operational_status": sh.operational_status, "capacity": sh.capacity},
    )
    db.commit()
    return _fetch_shelter_item(db, sh.id)


def verify_shelter(
    db: Session,
    shelter_id: uuid.UUID,
    payload: ShelterVerifyRequest,
    *,
    actor: ActorContext,
) -> ShelterItem:
    sh = db.scalar(select(Shelter).where(Shelter.id == shelter_id).with_for_update())
    if sh is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shelter not found.")
    assert_version(sh.version, payload.expected_version, "Shelter")

    prev = {
        "verification_status": sh.verification_status,
        "operational_status": sh.operational_status,
    }
    sh.verification_status = "verified"
    sh.verified_by = actor.actor_id
    sh.operational_status = (
        "full"
        if payload.operational_status == "operational"
        and sh.capacity > 0
        and sh.current_occupancy == sh.capacity
        else payload.operational_status
    )
    sh.version += 1
    sh.updated_at = datetime.now(UTC)

    record_audit_event(
        db,
        actor=actor,
        action="shelter.verified",
        entity_type="shelter",
        entity_id=str(sh.id),
        previous_state=prev,
        new_state={
            "verification_status": "verified",
            "operational_status": sh.operational_status,
        },
    )
    db.commit()
    return _fetch_shelter_item(db, sh.id)


def update_shelter_occupancy(
    db: Session,
    shelter_id: uuid.UUID,
    payload: ShelterOccupancyRequest,
    *,
    actor: ActorContext,
) -> ShelterItem:
    sh = db.scalar(select(Shelter).where(Shelter.id == shelter_id).with_for_update())
    if sh is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shelter not found.")
    assert_version(sh.version, payload.expected_version, "Shelter")

    new_cap = payload.capacity if payload.capacity is not None else sh.capacity
    if payload.current_occupancy > new_cap:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="current_occupancy cannot exceed capacity.",
        )

    prev = {"current_occupancy": sh.current_occupancy, "capacity": sh.capacity}
    sh.capacity = new_cap
    sh.current_occupancy = payload.current_occupancy
    if sh.verification_status == "verified" and sh.operational_status != "temporarily_closed":
        if new_cap > 0 and sh.current_occupancy == new_cap:
            sh.operational_status = "full"
        elif sh.operational_status == "full":
            sh.operational_status = "operational"

    sh.version += 1
    sh.updated_at = datetime.now(UTC)
    record_audit_event(
        db,
        actor=actor,
        action="shelter.occupancy_updated",
        entity_type="shelter",
        entity_id=str(sh.id),
        previous_state=prev,
        new_state={
            "current_occupancy": sh.current_occupancy,
            "capacity": sh.capacity,
            "operational_status": sh.operational_status,
        },
    )
    db.commit()
    return _fetch_shelter_item(db, sh.id)


def shelters_geojson(
    db: Session,
    *,
    actor: ActorContext | None = None,
    verified_only: bool = True,
    include_test_data: bool = False,
) -> dict[str, Any]:
    is_public = actor is not None and actor.role == "public_viewer"
    stmt = (
        select(Shelter, geojson_col_expr(Shelter.geom).label("geojson"))
        .where(Shelter.geom.is_not(None))
    )
    if not include_test_data or is_public:
        stmt = stmt.where(Shelter.is_test_data.is_(False))
    if verified_only or is_public:
        stmt = stmt.where(Shelter.verification_status == "verified")
    rows = db.execute(stmt.order_by(Shelter.name.asc()).limit(500)).all()
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": str(r.Shelter.id),
                "geometry": json.loads(r.geojson),
                "properties": {
                    "id": str(r.Shelter.id),
                    "name": r.Shelter.name,
                    "operational_status": r.Shelter.operational_status,
                    "verification_status": r.Shelter.verification_status,
                    "capacity": r.Shelter.capacity,
                    "current_occupancy": r.Shelter.current_occupancy,
                    "available_capacity": max(0, r.Shelter.capacity - r.Shelter.current_occupancy),
                    "is_verified": r.Shelter.verification_status == "verified",
                    "is_test_data": r.Shelter.is_test_data,
                },
            }
            for r in rows
            if r.geojson
        ],
        "metadata": {"layer": "shelters", "output_crs": "EPSG:4326"},
    }
