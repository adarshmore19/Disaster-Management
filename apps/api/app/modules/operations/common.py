"""Shared geospatial projection, optimistic concurrency, and immutable audit helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from functools import lru_cache
from typing import Any

from fastapi import HTTPException, status
from pyproj import Transformer
from shapely import transform as shapely_transform
from shapely import wkb as shapely_wkb
from shapely.geometry import Point, shape
from shapely.validation import explain_validity
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import ActorContext
from app.core.logging import request_id_ctx
from app.models.geography import PILOT_SRID
from app.models.operations import AuditEvent

OUTPUT_SRID = 4326


@lru_cache(maxsize=1)
def _transformer_4326_to_32644() -> Transformer:
    return Transformer.from_crs("EPSG:4326", f"EPSG:{PILOT_SRID}", always_xy=True)


def lonlat_to_utm_wkb(lon: float | None, lat: float | None) -> bytes | None:
    """Convert WGS84 lon/lat coordinates to EPSG:32644 Point WKB bytes."""
    if lon is None or lat is None:
        return None
    if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Coordinates must be valid WGS84 longitude (-180..180) and latitude (-90..90).",
        )
    pt = Point(lon, lat)
    tf = _transformer_4326_to_32644()
    projected = shapely_transform(pt, tf.transform, interleaved=False)
    return bytes(shapely_wkb.dumps(projected))


def geojson_geometry_to_utm_wkb(geojson_geom: dict[str, Any] | None) -> bytes | None:
    """Convert WGS84 GeoJSON Point or LineString to EPSG:32644 WKB bytes."""
    if geojson_geom is None:
        return None
    try:
        geom = shape(geojson_geom)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid GeoJSON geometry: {exc}",
        ) from exc
    if geom.is_empty:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Geometry must not be empty.",
        )
    if not geom.is_valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid geometry topology: {explain_validity(geom)}",
        )
    tf = _transformer_4326_to_32644()
    projected = shapely_transform(geom, tf.transform, interleaved=False)
    return bytes(shapely_wkb.dumps(projected))


def geojson_col_expr(geom_col: Any) -> Any:
    """PostGIS expression returning WGS84 GeoJSON string or None."""
    return func.ST_AsGeoJSON(func.ST_Transform(geom_col, OUTPUT_SRID), 6)


def assert_version(current_version: int, expected_version: int | None, entity_label: str) -> None:
    """Enforce optimistic concurrency check when client supplies version."""
    if expected_version is not None and current_version != expected_version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"{entity_label} was modified concurrently "
                f"(expected version={expected_version}, current={current_version}). "
                "Refresh and retry."
            ),
        )


def record_audit_event(
    db: Session,
    *,
    actor: ActorContext | None,
    action: str,
    entity_type: str,
    entity_id: str,
    previous_state: dict[str, Any] | None = None,
    new_state: dict[str, Any] | None = None,
    reason: str | None = None,
    metadata: dict[str, Any] | None = None,
    actor_id_override: str | None = None,
    actor_role_override: str | None = None,
) -> AuditEvent:
    """Append an immutable audit ledger record within the active DB transaction."""
    ev = AuditEvent(
        actor_id=actor_id_override or (actor.actor_id if actor else "system"),
        actor_role=actor_role_override or (actor.role if actor else "system"),
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        previous_state=previous_state,
        new_state=new_state,
        reason=reason,
        request_id=request_id_ctx.get(),
        metadata_json=metadata or {},
        created_at=datetime.now(UTC),
    )
    db.add(ev)
    return ev
