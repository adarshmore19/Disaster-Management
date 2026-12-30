"""Validated CSV/GeoJSON import preview, duplicate detection, and explicit publish pipeline."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import re
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from geoalchemy2.elements import WKBElement
from pyproj import Transformer
from shapely.geometry import shape
from shapely.validation import explain_validity
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import ActorContext
from app.models.operations import (
    ControlRoomContact,
    OperationalImportBatch,
    ResponseResource,
    RoadClosure,
    Shelter,
)
from app.modules.operations.common import (
    geojson_geometry_to_utm_wkb,
    lonlat_to_utm_wkb,
    record_audit_event,
)
from app.schemas.geography import PaginationMeta
from app.schemas.operations import (
    ControlRoomContactCreateRequest,
    ControlRoomContactItem,
    ControlRoomContactListResponse,
    OperationalImportApproveRequest,
    OperationalImportBatchItem,
    OperationalImportBatchListResponse,
    OperationalImportDuplicateItem,
    OperationalImportErrorItem,
    OperationalImportPreviewRequest,
)

logger = logging.getLogger(__name__)

# Generous regional envelope around Chandrapur district (prevents lon/lat swap errors).
CHANDRAPUR_LON_RANGE = (78.0, 81.2)
CHANDRAPUR_LAT_RANGE = (18.4, 21.3)
UTM_44N_EASTING_RANGE = (200_000.0, 600_000.0)
UTM_44N_NORTHING_RANGE = (2_000_000.0, 2_400_000.0)

RESOURCE_CATEGORY_MAP: dict[str, str] = {
    "ambulances": "ambulance",
    "rescue_boats": "boat",
    "fire_rescue_vehicles": "rescue_vehicle",
    "medical_facilities": "medical_supplies",
    "rescue_personnel": "personnel",
    "emergency_supplies": "rescue_equipment",
}

VALID_FACILITY_TYPES = {
    "school",
    "community_hall",
    "cyclone_shelter",
    "relief_camp",
    "hospital_annex",
    "other",
}

_PHONE_PATTERN = re.compile(r"^[0-9+\-\s()]{5,32}$")
_UNSAFE_SCHEMES = ("javascript:", "vbscript:", "data:")


def _utm_to_wgs84() -> Transformer:
    return Transformer.from_crs("EPSG:32644", "EPSG:4326", always_xy=True)


def _as_bool(raw: Any, default: bool = False) -> bool:
    if raw is None or raw == "":
        return default
    if isinstance(raw, bool):
        return raw
    return str(raw).strip().lower() in {"1", "true", "yes", "y"}


def _serialize_batch(batch: OperationalImportBatch) -> OperationalImportBatchItem:
    return OperationalImportBatchItem(
        id=str(batch.id),
        category=batch.category,
        source_format=batch.source_format,
        filename=batch.filename,
        file_checksum_sha256=batch.file_checksum_sha256,
        source_organization=batch.source_organization,
        last_verified_at=batch.last_verified_at,
        input_crs=batch.input_crs,
        is_test_data=batch.is_test_data,
        status=batch.status,
        total_rows=batch.total_rows,
        valid_rows=batch.valid_rows,
        invalid_rows=batch.invalid_rows,
        duplicate_rows=batch.duplicate_rows,
        validation_errors=[
            OperationalImportErrorItem(**e) for e in batch.validation_errors_json
        ],
        duplicate_details=[
            OperationalImportDuplicateItem(**d) for d in batch.duplicate_details_json
        ],
        preview_sample=list(batch.normalized_rows_json[:10]),
        uploaded_by=batch.uploaded_by,
        approved_by=batch.approved_by,
        approval_note=batch.approval_note,
        created_at=batch.created_at,
        published_at=batch.published_at,
    )


def _extract_raw_rows(
    payload: OperationalImportPreviewRequest,
) -> list[tuple[int, dict[str, Any], dict[str, Any] | None]]:
    """Parse CSV or GeoJSON text into (1-indexed row_number, properties_dict, geometry_dict)."""
    if payload.source_format == "csv":
        reader = csv.DictReader(io.StringIO(payload.content.lstrip("\ufeff")))
        if not reader.fieldnames:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="CSV header row is missing.",
            )
        rows: list[tuple[int, dict[str, Any], dict[str, Any] | None]] = []
        for idx, raw_row in enumerate(reader, start=1):
            cleaned = {
                (k.strip().lower() if k else ""): (v.strip() if isinstance(v, str) else v)
                for k, v in raw_row.items()
            }
            rows.append((idx, cleaned, None))
        return rows

    try:
        doc = json.loads(payload.content)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid GeoJSON payload: {exc}",
        ) from exc
    if not isinstance(doc, dict) or doc.get("type") != "FeatureCollection":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="GeoJSON import must be a FeatureCollection.",
        )
    features = doc.get("features")
    if not isinstance(features, list):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="GeoJSON FeatureCollection missing 'features' list.",
        )
    parsed: list[tuple[int, dict[str, Any], dict[str, Any] | None]] = []
    for idx, feat in enumerate(features, start=1):
        if not isinstance(feat, dict):
            parsed.append((idx, {}, None))
            continue
        props = feat.get("properties") or {}
        if not isinstance(props, dict):
            props = {}
        cleaned_props = {str(k).strip().lower(): v for k, v in props.items()}
        geom = feat.get("geometry")
        parsed.append((idx, cleaned_props, geom if isinstance(geom, dict) else None))
    return parsed


def _parse_and_validate_coords(
    *,
    props: dict[str, Any],
    geojson_geom: dict[str, Any] | None,
    input_crs: str,
    row_number: int,
    errors: list[dict[str, Any]],
) -> tuple[float | None, float | None, dict[str, Any] | None]:
    """Validate and convert row coordinates/geometry to WGS84 within Chandrapur bounds."""
    if geojson_geom is not None:
        try:
            shp = shape(geojson_geom)
        except Exception as exc:
            errors.append(
                {
                    "row_number": row_number,
                    "field": "geometry",
                    "message": f"Invalid GeoJSON: {exc}",
                }
            )
            return None, None, None
        if shp.is_empty or not shp.is_valid:
            errors.append(
                {
                    "row_number": row_number,
                    "field": "geometry",
                    "message": f"Invalid geometry: {explain_validity(shp)}",
                }
            )
            return None, None, None
        if input_crs == "EPSG:32644":
            from shapely import transform as shp_tf

            tf = _utm_to_wgs84()
            shp = shp_tf(shp, tf.transform, interleaved=False)
        minx, miny, maxx, maxy = shp.bounds
        if not (
            CHANDRAPUR_LON_RANGE[0] <= minx <= CHANDRAPUR_LON_RANGE[1]
            and CHANDRAPUR_LON_RANGE[0] <= maxx <= CHANDRAPUR_LON_RANGE[1]
            and CHANDRAPUR_LAT_RANGE[0] <= miny <= CHANDRAPUR_LAT_RANGE[1]
            and CHANDRAPUR_LAT_RANGE[0] <= maxy <= CHANDRAPUR_LAT_RANGE[1]
        ):
            errors.append(
                {
                    "row_number": row_number,
                    "field": "geometry",
                    "message": (
                        "Geometry falls outside Chandrapur district spatial envelope "
                        f"lon={CHANDRAPUR_LON_RANGE}, lat={CHANDRAPUR_LAT_RANGE} "
                        "(check CRS/axis order)."
                    ),
                }
            )
            return None, None, None
        centroid = shp.centroid
        from shapely.geometry import mapping

        return float(centroid.x), float(centroid.y), mapping(shp)

    raw_x = props.get("lon") or props.get("longitude") or props.get("x") or props.get("easting")
    raw_y = props.get("lat") or props.get("latitude") or props.get("y") or props.get("northing")
    if (raw_x in (None, "")) and (raw_y in (None, "")):
        return None, None, None
    if (raw_x in (None, "")) != (raw_y in (None, "")):
        errors.append(
            {
                "row_number": row_number,
                "field": "coordinates",
                "message": "Both lon/x and lat/y must be supplied together.",
            }
        )
        return None, None, None
    try:
        x_val = float(raw_x)  # type: ignore[arg-type]
        y_val = float(raw_y)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        errors.append(
            {
                "row_number": row_number,
                "field": "coordinates",
                "message": f"Non-numeric coordinates ({raw_x}, {raw_y}).",
            }
        )
        return None, None, None

    if input_crs == "EPSG:32644":
        if not (
            UTM_44N_EASTING_RANGE[0] <= x_val <= UTM_44N_EASTING_RANGE[1]
            and UTM_44N_NORTHING_RANGE[0] <= y_val <= UTM_44N_NORTHING_RANGE[1]
        ):
            errors.append(
                {
                    "row_number": row_number,
                    "field": "coordinates",
                    "message": (
                        "EPSG:32644 UTM coordinates fall outside Chandrapur "
                        "district envelope."
                    ),
                }
            )
            return None, None, None
        lon, lat = _utm_to_wgs84().transform(x_val, y_val)
        return float(lon), float(lat), None

    if not (
        CHANDRAPUR_LON_RANGE[0] <= x_val <= CHANDRAPUR_LON_RANGE[1]
        and CHANDRAPUR_LAT_RANGE[0] <= y_val <= CHANDRAPUR_LAT_RANGE[1]
    ):
        errors.append(
            {
                "row_number": row_number,
                "field": "coordinates",
                "message": (
                    f"WGS84 ({x_val}, {y_val}) is outside Chandrapur bounds "
                    f"(check lon~79.3, lat~19.9 axis order or CRS)."
                ),
            }
        )
        return None, None, None
    return x_val, y_val, None


def preview_operational_import(
    db: Session,
    payload: OperationalImportPreviewRequest,
    *,
    actor: ActorContext,
) -> OperationalImportBatchItem:
    """Validate CSV/GeoJSON upload against schema, CRS, bounds & duplicates without publishing."""
    checksum = hashlib.sha256(payload.content.encode("utf-8")).hexdigest()
    raw_rows = _extract_raw_rows(payload)
    if not raw_rows:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Uploaded dataset contains 0 data rows.",
        )

    existing_shelters = {
        (s.name.strip().lower(), s.address.strip().lower()): str(s.id)
        for s in db.scalars(select(Shelter).where(Shelter.is_test_data.is_(payload.is_test_data)))
    }
    existing_resources = {
        (r.name.strip().lower(), r.responsible_organization.strip().lower()): str(r.id)
        for r in db.scalars(
            select(ResponseResource).where(
                ResponseResource.is_test_data.is_(payload.is_test_data)
            )
        )
    }
    existing_closures = {
        rc.road_identifier.strip().lower(): str(rc.id)
        for rc in db.scalars(
            select(RoadClosure).where(RoadClosure.is_test_data.is_(payload.is_test_data))
        )
    }
    existing_contacts = {
        (c.organization.strip().lower(), c.role_title.strip().lower()): str(c.id)
        for c in db.scalars(
            select(ControlRoomContact).where(
                ControlRoomContact.is_test_data.is_(payload.is_test_data)
            )
        )
    }

    errors: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    valid_rows: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, ...]] = set()

    for row_num, props, geom in raw_rows:
        row_err_before = len(errors)
        lon, lat, normalized_geom = _parse_and_validate_coords(
            props=props,
            geojson_geom=geom,
            input_crs=payload.input_crs,
            row_number=row_num,
            errors=errors,
        )

        if payload.category == "shelters":
            name = str(props.get("name") or "").strip()
            address = str(props.get("address") or "").strip()
            raw_cap = props.get("capacity")
            fac_type = str(props.get("facility_type") or "community_hall").strip().lower()
            if len(name) < 2:
                errors.append(
                    {"row_number": row_num, "field": "name", "message": "Shelter name required."}
                )
            if len(address) < 4:
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "address",
                        "message": "Shelter address (>=4 chars) required.",
                    }
                )
            try:
                cap = int(str(raw_cap)) if raw_cap not in (None, "") else -1
                if cap < 0 or cap > 100_000:
                    raise ValueError
            except (TypeError, ValueError):
                cap = -1
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "capacity",
                        "message": "Integer capacity between 0 and 100000 is required.",
                    }
                )
            try:
                occ = int(props.get("current_occupancy") or 0)
                if occ < 0 or (cap >= 0 and occ > cap):
                    raise ValueError
            except (TypeError, ValueError):
                occ = 0
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "current_occupancy",
                        "message": "current_occupancy must be between 0 and capacity.",
                    }
                )
            if fac_type not in VALID_FACILITY_TYPES:
                fac_type = "other"

            dup_key = (name.lower(), address.lower())
            if name and address:
                if dup_key in seen_keys:
                    duplicates.append(
                        {
                            "row_number": row_num,
                            "identifier": name,
                            "match_type": "intra_file",
                            "existing_id": None,
                        }
                    )
                elif dup_key in existing_shelters:
                    duplicates.append(
                        {
                            "row_number": row_num,
                            "identifier": name,
                            "match_type": "existing_db",
                            "existing_id": existing_shelters[dup_key],
                        }
                    )
                seen_keys.add(dup_key)

            if len(errors) == row_err_before:
                valid_rows.append(
                    {
                        "name": name[:160],
                        "address": address[:500],
                        "capacity": cap,
                        "current_occupancy": occ,
                        "facility_type": fac_type,
                        "has_medical": _as_bool(props.get("has_medical")),
                        "has_water": _as_bool(props.get("has_water")),
                        "has_food": _as_bool(props.get("has_food")),
                        "has_electricity": _as_bool(props.get("has_electricity")),
                        "lon": lon,
                        "lat": lat,
                    }
                )

        elif payload.category in RESOURCE_CATEGORY_MAP:
            name = str(props.get("name") or "").strip()
            org = str(
                props.get("responsible_organization")
                or props.get("organization")
                or payload.source_organization
            ).strip()
            unit = str(props.get("unit") or "unit").strip()
            try:
                raw_qty = props.get("quantity")
                qty = float(str(raw_qty)) if raw_qty not in (None, "") else 1.0
                if qty < 0:
                    raise ValueError
            except (TypeError, ValueError):
                qty = -1.0
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "quantity",
                        "message": "Non-negative numeric quantity required.",
                    }
                )
            if len(name) < 2:
                errors.append(
                    {"row_number": row_num, "field": "name", "message": "Resource name required."}
                )
            res_cat = RESOURCE_CATEGORY_MAP[payload.category]
            if payload.category == "emergency_supplies":
                sub = str(props.get("subcategory") or "").strip().lower()
                allowed_sup = {
                    "medical_supplies",
                    "food_supplies",
                    "water_supplies",
                    "rescue_equipment",
                }
                if sub in allowed_sup:
                    res_cat = sub

            dup_key = (name.lower(), org.lower())
            if name and org:
                if dup_key in seen_keys:
                    duplicates.append(
                        {
                            "row_number": row_num,
                            "identifier": name,
                            "match_type": "intra_file",
                            "existing_id": None,
                        }
                    )
                elif dup_key in existing_resources:
                    duplicates.append(
                        {
                            "row_number": row_num,
                            "identifier": name,
                            "match_type": "existing_db",
                            "existing_id": existing_resources[dup_key],
                        }
                    )
                seen_keys.add(dup_key)

            if len(errors) == row_err_before:
                valid_rows.append(
                    {
                        "name": name[:160],
                        "category": res_cat,
                        "quantity": qty,
                        "unit": unit[:32],
                        "responsible_organization": org[:120],
                        "current_location_text": (
                            str(
                                props.get("location") or props.get("current_location") or ""
                            ).strip()[:160]
                            or None
                        ),
                        "lon": lon,
                        "lat": lat,
                    }
                )

        elif payload.category == "road_closures":
            road_id = str(props.get("road_identifier") or props.get("road_name") or "").strip()
            reason = str(props.get("reason") or "").strip()
            if len(road_id) < 2:
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "road_identifier",
                        "message": "road_identifier required.",
                    }
                )
            if len(reason) < 3:
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "reason",
                        "message": "Closure reason required.",
                    }
                )
            ev_ref = str(props.get("evidence_reference") or "").strip()
            if ev_ref.lower().startswith(_UNSAFE_SCHEMES):
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "evidence_reference",
                        "message": "Unsafe evidence URI scheme rejected.",
                    }
                )

            closure_dup_key: tuple[str, ...] = (road_id.lower(),)
            if road_id:
                if closure_dup_key in seen_keys:
                    duplicates.append(
                        {
                            "row_number": row_num,
                            "identifier": road_id,
                            "match_type": "intra_file",
                            "existing_id": None,
                        }
                    )
                elif road_id.lower() in existing_closures:
                    duplicates.append(
                        {
                            "row_number": row_num,
                            "identifier": road_id,
                            "match_type": "existing_db",
                            "existing_id": existing_closures[road_id.lower()],
                        }
                    )
                seen_keys.add(closure_dup_key)

            if len(errors) == row_err_before:
                valid_rows.append(
                    {
                        "road_identifier": road_id[:160],
                        "reason": reason[:1500],
                        "evidence_references": [ev_ref] if ev_ref else [],
                        "lon": lon,
                        "lat": lat,
                        "geometry": normalized_geom,
                    }
                )

        elif payload.category == "control_room_contacts":
            org = str(props.get("organization") or payload.source_organization).strip()
            role_title = str(props.get("role_title") or props.get("role") or "").strip()
            phone = str(props.get("phone_number") or props.get("phone") or "").strip() or None
            if len(org) < 2:
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "organization",
                        "message": "Organization required.",
                    }
                )
            if len(role_title) < 2:
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "role_title",
                        "message": "role_title required.",
                    }
                )
            if phone is not None and not _PHONE_PATTERN.match(phone):
                errors.append(
                    {
                        "row_number": row_num,
                        "field": "phone_number",
                        "message": "Invalid phone number format.",
                    }
                )

            dup_key = (org.lower(), role_title.lower())
            if org and role_title:
                if dup_key in seen_keys:
                    duplicates.append(
                        {
                            "row_number": row_num,
                            "identifier": f"{org} / {role_title}",
                            "match_type": "intra_file",
                            "existing_id": None,
                        }
                    )
                elif dup_key in existing_contacts:
                    duplicates.append(
                        {
                            "row_number": row_num,
                            "identifier": f"{org} / {role_title}",
                            "match_type": "existing_db",
                            "existing_id": existing_contacts[dup_key],
                        }
                    )
                seen_keys.add(dup_key)

            if len(errors) == row_err_before:
                valid_rows.append(
                    {
                        "organization": org[:160],
                        "role_title": role_title[:160],
                        "contact_name": (
                            str(props.get("contact_name") or "").strip()[:120] or None
                        ),
                        "phone_number": phone,
                        "alternate_phone": (
                            str(props.get("alternate_phone") or "").strip()[:48] or None
                        ),
                        "email": str(props.get("email") or "").strip()[:160] or None,
                        "taluka_scope": str(props.get("taluka_scope") or "").strip()[:120] or None,
                    }
                )

    if errors:
        logger.warning(
            "Operational data import preview flagged validation errors",
            extra={"status_code": 200},
        )

    now = datetime.now(UTC)
    batch = OperationalImportBatch(
        id=uuid.uuid4(),
        category=payload.category,
        source_format=payload.source_format,
        filename=payload.filename.strip()[:255],
        file_checksum_sha256=checksum,
        source_organization=payload.source_organization.strip(),
        last_verified_at=payload.last_verified_at,
        input_crs=payload.input_crs,
        is_test_data=payload.is_test_data,
        status="previewed",
        total_rows=len(raw_rows),
        valid_rows=len(valid_rows),
        invalid_rows=len({e["row_number"] for e in errors}),
        duplicate_rows=len(duplicates),
        validation_errors_json=errors,
        duplicate_details_json=duplicates,
        normalized_rows_json=valid_rows,
        uploaded_by=actor.actor_id,
        created_at=now,
    )
    db.add(batch)
    record_audit_event(
        db,
        actor=actor,
        action="operations.import_previewed",
        entity_type="operational_import_batch",
        entity_id=str(batch.id),
        new_state={
            "category": batch.category,
            "total_rows": batch.total_rows,
            "valid_rows": batch.valid_rows,
            "invalid_rows": batch.invalid_rows,
            "is_test_data": batch.is_test_data,
        },
    )
    db.commit()
    return _serialize_batch(batch)


def list_import_batches(
    db: Session,
    *,
    category: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> OperationalImportBatchListResponse:
    stmt = select(OperationalImportBatch)
    if category:
        stmt = stmt.where(OperationalImportBatch.category == category)
    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.scalars(
        stmt.order_by(OperationalImportBatch.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return OperationalImportBatchListResponse(
        items=[_serialize_batch(b) for b in rows],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def approve_and_publish_import_batch(
    db: Session,
    batch_id: uuid.UUID,
    payload: OperationalImportApproveRequest,
    *,
    actor: ActorContext,
) -> OperationalImportBatchItem:
    """Explicitly approve & publish valid rows from a staged batch into operational tables."""
    batch = db.scalar(
        select(OperationalImportBatch)
        .where(OperationalImportBatch.id == batch_id)
        .with_for_update()
    )
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import batch not found.")
    if batch.status == "published":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Import batch already published."
        )
    if batch.status == "rejected":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Rejected import batch cannot be published.",
        )
    if batch.valid_rows == 0 or not batch.normalized_rows_json:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Import batch has zero valid rows to publish.",
        )

    now = datetime.now(UTC)
    has_verified_ts = batch.last_verified_at is not None
    inserted = 0

    for row in batch.normalized_rows_json:
        if batch.category == "shelters":
            wkb = lonlat_to_utm_wkb(row.get("lon"), row.get("lat"))
            ver_status = "verified" if has_verified_ts else "unverified"
            op_status = (
                "full"
                if (
                    has_verified_ts
                    and row["capacity"] > 0
                    and row["current_occupancy"] == row["capacity"]
                )
                else ("operational" if has_verified_ts else "unverified")
            )
            db.add(
                Shelter(
                    id=uuid.uuid4(),
                    name=row["name"],
                    address=row["address"],
                    geom=WKBElement(wkb, srid=32644) if wkb is not None else None,
                    capacity=row["capacity"],
                    current_occupancy=row["current_occupancy"],
                    facility_type=row["facility_type"],
                    has_medical=row["has_medical"],
                    has_water=row["has_water"],
                    has_food=row["has_food"],
                    has_electricity=row["has_electricity"],
                    operational_status=op_status,
                    verification_status=ver_status,
                    verified_by=actor.actor_id if has_verified_ts else None,
                    data_source=batch.source_organization,
                    is_test_data=batch.is_test_data,
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
            )
            inserted += 1
        elif batch.category in RESOURCE_CATEGORY_MAP:
            wkb = lonlat_to_utm_wkb(row.get("lon"), row.get("lat"))
            db.add(
                ResponseResource(
                    id=uuid.uuid4(),
                    name=row["name"],
                    category=row["category"],
                    quantity=row["quantity"],
                    unit=row["unit"],
                    current_location_text=row.get("current_location_text"),
                    geom=WKBElement(wkb, srid=32644) if wkb is not None else None,
                    availability_status="available",
                    responsible_organization=row["responsible_organization"],
                    is_test_data=batch.is_test_data,
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
            )
            inserted += 1
        elif batch.category == "road_closures":
            wkb = (
                geojson_geometry_to_utm_wkb(row["geometry"])
                if row.get("geometry") is not None
                else lonlat_to_utm_wkb(row.get("lon"), row.get("lat"))
            )
            ver_status = "verified" if has_verified_ts else "unverified"
            rc_status = "verified_closed" if has_verified_ts else "reported"
            db.add(
                RoadClosure(
                    id=uuid.uuid4(),
                    road_identifier=row["road_identifier"],
                    geom=WKBElement(wkb, srid=32644) if wkb is not None else None,
                    reason=row["reason"],
                    status=rc_status,
                    verification_status=ver_status,
                    start_time=batch.last_verified_at or now,
                    reported_by=actor.actor_id,
                    verified_by=actor.actor_id if has_verified_ts else None,
                    evidence_references=row.get("evidence_references", []),
                    is_test_data=batch.is_test_data,
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
            )
            inserted += 1
        elif batch.category == "control_room_contacts":
            phone = row.get("phone_number")
            ver_status = "verified" if (has_verified_ts and phone) else "unverified"
            db.add(
                ControlRoomContact(
                    id=uuid.uuid4(),
                    organization=row["organization"],
                    role_title=row["role_title"],
                    contact_name=row.get("contact_name"),
                    phone_number=phone,
                    alternate_phone=row.get("alternate_phone"),
                    email=row.get("email"),
                    taluka_scope=row.get("taluka_scope"),
                    verification_status=ver_status,
                    source_dataset=batch.source_organization,
                    last_verified_at=batch.last_verified_at,
                    is_active=True,
                    is_test_data=batch.is_test_data,
                    created_at=now,
                    updated_at=now,
                )
            )
            inserted += 1

    batch.status = "published"
    batch.approved_by = actor.actor_id
    batch.approval_note = payload.approval_note
    batch.published_at = now
    record_audit_event(
        db,
        actor=actor,
        action="operations.import_published",
        entity_type="operational_import_batch",
        entity_id=str(batch.id),
        new_state={
            "category": batch.category,
            "published_count": inserted,
            "verified_timestamp_present": has_verified_ts,
            "is_test_data": batch.is_test_data,
        },
        reason=payload.approval_note,
    )
    db.commit()
    return _serialize_batch(batch)


def create_contact(
    db: Session, payload: ControlRoomContactCreateRequest, *, actor: ActorContext
) -> ControlRoomContactItem:
    now = datetime.now(UTC)
    ver_status = "verified" if (payload.last_verified_at and payload.phone_number) else "unverified"
    contact = ControlRoomContact(
        id=uuid.uuid4(),
        organization=payload.organization.strip(),
        role_title=payload.role_title.strip(),
        contact_name=payload.contact_name.strip() if payload.contact_name else None,
        phone_number=payload.phone_number.strip() if payload.phone_number else None,
        alternate_phone=payload.alternate_phone.strip() if payload.alternate_phone else None,
        email=payload.email.strip().lower() if payload.email else None,
        taluka_scope=payload.taluka_scope.strip() if payload.taluka_scope else None,
        verification_status=ver_status,
        source_dataset=payload.source_dataset.strip(),
        last_verified_at=payload.last_verified_at,
        is_active=True,
        is_test_data=payload.is_test_data,
        created_at=now,
        updated_at=now,
    )
    db.add(contact)
    record_audit_event(
        db,
        actor=actor,
        action="contact.created",
        entity_type="control_room_contact",
        entity_id=str(contact.id),
        new_state={"organization": contact.organization, "verification_status": ver_status},
    )
    db.commit()
    return ControlRoomContactItem(
        id=str(contact.id),
        organization=contact.organization,
        role_title=contact.role_title,
        contact_name=contact.contact_name,
        phone_number=contact.phone_number,
        alternate_phone=contact.alternate_phone,
        email=contact.email,
        taluka_scope=contact.taluka_scope,
        verification_status=contact.verification_status,
        source_dataset=contact.source_dataset,
        last_verified_at=contact.last_verified_at,
        is_active=contact.is_active,
        is_test_data=contact.is_test_data,
        created_at=contact.created_at,
        updated_at=contact.updated_at,
    )


def list_contacts(
    db: Session,
    *,
    include_test_data: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> ControlRoomContactListResponse:
    stmt = select(ControlRoomContact)
    if not include_test_data:
        stmt = stmt.where(ControlRoomContact.is_test_data.is_(False))
    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.scalars(
        stmt.order_by(ControlRoomContact.organization.asc()).limit(limit).offset(offset)
    ).all()
    return ControlRoomContactListResponse(
        items=[
            ControlRoomContactItem(
                id=str(c.id),
                organization=c.organization,
                role_title=c.role_title,
                contact_name=c.contact_name,
                phone_number=c.phone_number,
                alternate_phone=c.alternate_phone,
                email=c.email,
                taluka_scope=c.taluka_scope,
                verification_status=c.verification_status,
                source_dataset=c.source_dataset,
                last_verified_at=c.last_verified_at,
                is_active=c.is_active,
                is_test_data=c.is_test_data,
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
            for c in rows
        ],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )
