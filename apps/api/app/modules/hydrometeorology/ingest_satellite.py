"""Sentinel-1 and satellite scene catalogue ingestion adapter.

Normalizes scene metadata and converts EPSG:4326 GeoJSON/WKT footprints to
validated EPSG:32644 MultiPolygon geometries for PostGIS storage.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geoalchemy2.elements import WKBElement
from geoalchemy2.shape import from_shape
from shapely import wkt as shapely_wkt
from shapely.geometry import MultiPolygon, shape
from shapely.geometry.base import BaseGeometry
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.geography import PILOT_SRID
from app.models.hydrometeorology import SatelliteScene
from app.modules.geography.data_source_registry import register_data_source
from app.modules.geography.geometry_utils import (
    compute_sha256,
    validate_and_reproject_geometry,
)
from app.modules.hydrometeorology.ingest_rainfall import PROCESSING_VERSION, TARGET_CRS


def footprint_to_32644_multipolygon(
    raw_footprint: Any,
    *,
    source_crs: str = "EPSG:4326",
) -> MultiPolygon | None:
    """Validate and reproject a GeoJSON dict, WKT string, or Shapely geometry to EPSG:32644."""
    if raw_footprint is None:
        return None

    geom: BaseGeometry
    if isinstance(raw_footprint, BaseGeometry):
        geom = raw_footprint
    elif isinstance(raw_footprint, dict):
        geom = shape(raw_footprint)
    elif isinstance(raw_footprint, str):
        text = raw_footprint.strip()
        if not text:
            return None
        if text.startswith("{"):
            geom = shape(json.loads(text))
        else:
            geom = shapely_wkt.loads(text)
    else:
        raise TypeError(f"Unsupported footprint type: {type(raw_footprint).__name__}")

    validated = validate_and_reproject_geometry(
        geom,
        source_crs=source_crs,
        target_crs=TARGET_CRS,
        expected_kind="polygon",
    )
    if not isinstance(validated.geometry, MultiPolygon):
        raise ValueError(
            f"Expected MultiPolygon after coercion, got {validated.geometry.geom_type}"
        )
    return validated.geometry


def footprint_to_wkb_element(
    raw_footprint: Any,
    *,
    source_crs: str = "EPSG:4326",
) -> WKBElement | None:
    """Convert a footprint into a GeoAlchemy2 WKBElement in EPSG:32644 for PostGIS."""
    mp = footprint_to_32644_multipolygon(raw_footprint, source_crs=source_crs)
    if mp is None:
        return None
    return from_shape(mp, srid=PILOT_SRID)


def _parse_acquisition_date(raw_date: str) -> datetime:
    parsed = datetime.fromisoformat(raw_date.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def normalize_sentinel1_scenes(
    scenes_data: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Normalize raw Sentinel-1 metadata dicts into SatelliteScene attribute dictionaries."""
    normalized: list[dict[str, Any]] = []
    for raw in scenes_data:
        scene_id = str(raw.get("scene_id") or raw.get("product_id") or "").strip()
        if not scene_id:
            raise ValueError(
                "Satellite scene record is missing required 'scene_id' or 'product_id'"
            )
        acq_raw = raw.get("acquisition_date")
        if not isinstance(acq_raw, str) or not acq_raw.strip():
            raise ValueError(f"Satellite scene '{scene_id}' is missing 'acquisition_date'")

        orbit_raw = raw.get("orbit")
        pol_raw = raw.get("polarization")
        footprint_geom = footprint_to_32644_multipolygon(raw.get("footprint"))

        normalized.append(
            {
                "scene_id": scene_id,
                "acquisition_date": _parse_acquisition_date(acq_raw),
                "orbit": str(orbit_raw).strip() if orbit_raw is not None else None,
                "footprint_geom": footprint_geom,
                "polarization": str(pol_raw).strip() if pol_raw is not None else None,
                "product_type": str(raw.get("product_type") or "GRD"),
                "processing_status": str(raw.get("processing_status") or "pending"),
                "flood_extent_available": bool(raw.get("flood_extent_available", False)),
                "processing_version": PROCESSING_VERSION,
            }
        )
    return normalized


def ingest_sentinel1_metadata(
    metadata_file: Path,
    data_source_id: uuid.UUID | None,
    ingestion_run_id: uuid.UUID | None,
    session: Session,
) -> dict[str, Any]:
    """Ingest Sentinel-1 scene metadata JSON into `satellite_scenes`."""
    if not metadata_file.exists():
        raise FileNotFoundError(f"Satellite metadata file not found: {metadata_file}")

    with metadata_file.open("r", encoding="utf-8") as handle:
        scenes_data = json.load(handle)

    if not isinstance(scenes_data, list):
        raise ValueError("Satellite metadata JSON must be a list of scene objects")

    normalized = normalize_sentinel1_scenes(scenes_data)

    resolved_source_id = data_source_id
    if resolved_source_id is None:
        src, _ = register_data_source(
            session,
            provider="ESA Copernicus Data Space Ecosystem (CDSE)",
            dataset_name=f"Sentinel-1 GRD Catalogue ({metadata_file.name})",
            source_url="https://catalogue.dataspace.copernicus.eu/odata/v1/Products",
            downloaded_at=datetime.now(UTC),
            retrieval_method="cdse_odata_metadata",
            license_name="Copernicus Free, Full and Open Data Policy",
            source_crs="EPSG:4326",
            target_crs=TARGET_CRS,
            dataset_version="Sentinel-1-GRD",
            file_checksum=compute_sha256(metadata_file),
            geographic_coverage="Chandrapur District, Maharashtra",
            temporal_coverage=None,
            validation_status="validated",
            record_count=len(normalized),
        )
        resolved_source_id = src.id

    rows = [
        {
            "id": uuid.uuid4(),
            "data_source_id": resolved_source_id,
            "scene_id": item["scene_id"],
            "acquisition_date": item["acquisition_date"],
            "orbit": item["orbit"],
            "footprint": (
                from_shape(item["footprint_geom"], srid=PILOT_SRID)
                if item["footprint_geom"] is not None
                else None
            ),
            "polarization": item["polarization"],
            "product_type": item["product_type"],
            "processing_status": item["processing_status"],
            "flood_extent_available": item["flood_extent_available"],
            "processing_version": item["processing_version"],
            "ingestion_run_id": ingestion_run_id,
        }
        for item in normalized
    ]

    inserted_total = 0
    batch_size = 500
    for i in range(0, len(rows), batch_size):
        stmt = (
            pg_insert(SatelliteScene)
            .values(rows[i : i + batch_size])
            .on_conflict_do_nothing(index_elements=["data_source_id", "scene_id"])
        )
        res = session.execute(stmt)
        inserted_total += int(getattr(res, "rowcount", 0) or 0)

    session.flush()
    return {
        "scenes_ingested": len(rows),
        "scenes_inserted": inserted_total,
        "ingestion_status": "completed",
    }


def update_scene_processing_status(
    scene_id: str,
    new_status: str,
    flood_extent_available: bool,
    session: Session,
) -> None:
    """Update a scene's processing status after external SAR flood-extent processing."""
    session.execute(
        update(SatelliteScene)
        .where(SatelliteScene.scene_id == scene_id)
        .values(
            processing_status=new_status,
            flood_extent_available=flood_extent_available,
        )
    )
    session.flush()


def get_scene_catalog(
    session: Session,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> dict[str, Any]:
    """Return catalog of scenes with optional date range filters."""
    query = select(SatelliteScene).order_by(SatelliteScene.acquisition_date.desc())
    if start_date is not None:
        query = query.where(SatelliteScene.acquisition_date >= start_date)
    if end_date is not None:
        query = query.where(SatelliteScene.acquisition_date <= end_date)

    scenes = list(session.scalars(query).all())
    return {
        "total_scenes": len(scenes),
        "scenes": [
            {
                "id": str(s.id),
                "scene_id": s.scene_id,
                "date": s.acquisition_date.isoformat(),
                "orbit": s.orbit,
                "polarization": s.polarization,
                "product_type": s.product_type,
                "processing_status": s.processing_status,
                "flood_extent_available": s.flood_extent_available,
            }
            for s in scenes
        ],
    }


__all__ = [
    "footprint_to_32644_multipolygon",
    "footprint_to_wkb_element",
    "get_scene_catalog",
    "ingest_sentinel1_metadata",
    "normalize_sentinel1_scenes",
    "update_scene_processing_status",
]
