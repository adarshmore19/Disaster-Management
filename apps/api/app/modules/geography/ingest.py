"""Reproducible Chandrapur GIS data acquisition, validation, and PostGIS import."""

from __future__ import annotations

import csv
import json
import logging
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import geopandas as gpd
import httpx
import pandas as pd
from geoalchemy2.shape import from_shape
from pyproj import Transformer
from rasterio.enums import Resampling
from shapely.geometry import Point
from shapely.ops import transform as shapely_transform
from shapely.ops import unary_union
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.geography import (
    PILOT_SRID,
    District,
    Locality,
    MonitoringStation,
    RasterDataset,
    RiverSegment,
    Taluka,
)
from app.modules.geography.data_source_registry import register_data_source
from app.modules.geography.geometry_utils import (
    GeometryValidationError,
    compute_sha256,
    validate_and_reproject_geometry,
)
from app.modules.geography.raster_utils import (
    clip_and_reproject_rasters,
    copernicus_glo30_tile_names,
    inspect_geotiff,
    worldcover_tile_names,
)
from app.modules.geography.reconciliation import (
    LgdVillageRecord,
    SourceVillageRecord,
    reconcile_villages,
)

logger = logging.getLogger(__name__)

DATAMEET_BASE_URL = (
    "https://raw.githubusercontent.com/datameet/indian_village_boundaries/master/mh"
)
HYDRORIVERS_ASIA_URL = (
    "https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_as_shp.zip"
)
INDOFLOODS_META_URL = (
    "https://zenodo.org/api/records/14584654"
)
COPERNICUS_DEM_S3_BASE = "https://copernicus-dem-30m.s3.amazonaws.com"
ESA_WORLDCOVER_S3_BASE = (
    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
)

CHANDRAPUR_CENSUS_2011_DISTRICT_CODE = "509"
CHANDRAPUR_LGD_DISTRICT_CODE = "473"


@dataclass(frozen=True)
class IngestSummary:
    """Observed import counts and checksums returned by Chandrapur ingestion."""

    district_count: int
    taluka_count: int
    locality_count: int
    repaired_locality_count: int
    rejected_locality_count: int
    river_segment_count: int
    station_count: int
    raster_dataset_count: int
    checksums: dict[str, str]
    reconciliation_report_path: str


def download_if_missing(url: str, dest: Path, timeout_s: float = 120.0) -> tuple[Path, bool]:
    """Download a file by streaming if not already cached locally."""
    if dest.exists() and dest.stat().st_size > 0:
        return dest, False
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest.with_suffix(dest.suffix + ".part")
    headers = {"User-Agent": "FloodActionConsole/0.1"}
    with httpx.stream("GET", url, timeout=timeout_s, follow_redirects=True, headers=headers) as r:
        r.raise_for_status()
        with tmp_path.open("wb") as handle:
            for chunk in r.iter_bytes(chunk_size=1024 * 256):
                handle.write(chunk)
    tmp_path.replace(dest)
    return dest, True


def load_optional_lgd_csv(lgd_csv_path: Path) -> list[LgdVillageRecord] | None:
    """Load an operator-exported LGD Chandrapur village CSV if present."""
    if not lgd_csv_path.exists():
        return None
    records: list[LgdVillageRecord] = []
    with lgd_csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            lgd_code = (
                row.get("Village Code")
                or row.get("village_code")
                or row.get("LGD Code")
                or ""
            ).strip()
            village_name = (
                row.get("Village Name (In English)")
                or row.get("Village Name")
                or row.get("village_name")
                or ""
            ).strip()
            sub_dist = (
                row.get("Sub-District Name (In English)")
                or row.get("Sub-District Name")
                or row.get("subdistrict_name")
                or ""
            ).strip()
            census_code = (
                row.get("Census 2011 Code")
                or row.get("census_2011_code")
                or ""
            ).strip() or None
            if lgd_code and village_name:
                records.append(
                    LgdVillageRecord(
                        lgd_code=lgd_code,
                        village_name=village_name,
                        census_2011_code=census_code,
                        sub_district_name=sub_dist or None,
                    )
                )
    return records


def ingest_administrative_geography(
    session: Session,
    data_dir: Path,
) -> tuple[District, dict[str, Any], dict[str, str]]:
    """Acquire DataMeet Maharashtra boundaries, reconcile, validate, and import Chandrapur."""
    raw_dir = data_dir / "raw" / "datameet"
    proc_dir = data_dir / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)

    mh_csv_path, _ = download_if_missing(f"{DATAMEET_BASE_URL}/mh.csv", raw_dir / "mh.csv")
    mh1_path, _ = download_if_missing(
        f"{DATAMEET_BASE_URL}/mh1.geojson", raw_dir / "mh1.geojson", timeout_s=180.0
    )

    csv_df = pd.read_csv(mh_csv_path, dtype=str).fillna("")
    ch_csv = csv_df[csv_df["district_code_2011"] == CHANDRAPUR_CENSUS_2011_DISTRICT_CODE].copy()
    ch_csv_out = proc_dir / "chandrapur_villages_datameet.csv"
    ch_csv.to_csv(ch_csv_out, index=False)

    gdf_mh1 = gpd.read_file(mh1_path)
    gdf_ch = gdf_mh1[gdf_mh1["DISTRICT"].str.strip().str.lower() == "chandrapur"].copy()

    # Check whether any Chandrapur CSV CEN_2001 codes are missing from mh1 before downloading mh2.
    mh1_cen_set = set(gdf_ch["CEN_2001"].fillna("").astype(str).str.strip())
    missing_csv_cen = set(ch_csv["CEN_2001"].astype(str).str.strip()) - mh1_cen_set
    geojson_paths_used = [mh1_path]
    if missing_csv_cen:
        mh2_path, _ = download_if_missing(
            f"{DATAMEET_BASE_URL}/mh2.geojson", raw_dir / "mh2.geojson", timeout_s=180.0
        )
        gdf_mh2 = gpd.read_file(mh2_path)
        gdf_ch2 = gdf_mh2[gdf_mh2["DISTRICT"].str.strip().str.lower() == "chandrapur"].copy()
        if len(gdf_ch2) > 0:
            gdf_ch = pd.concat([gdf_ch, gdf_ch2], ignore_index=True)
            geojson_paths_used.append(mh2_path)

    ch_geojson_out = proc_dir / "chandrapur_villages_datameet_4326.geojson"
    gdf_ch.to_file(ch_geojson_out, driver="GeoJSON")

    csv_lookup: dict[str, dict[str, str]] = {}
    for row in ch_csv.to_dict(orient="records"):
        cen2001 = str(row.get("CEN_2001", "")).strip()
        if cen2001:
            csv_lookup[cen2001] = {str(k): str(v) for k, v in row.items()}

    source_crs = gdf_ch.crs.to_string() if gdf_ch.crs else "EPSG:4326"
    source_checksum = compute_sha256(ch_geojson_out)
    csv_checksum = compute_sha256(mh_csv_path)
    checksums = {
        "datameet_mh_csv": csv_checksum,
        "datameet_mh1_geojson": compute_sha256(mh1_path),
        "datameet_chandrapur_geojson": source_checksum,
    }

    # Build SourceVillageRecords and validate geometries prior to reconciliation.
    validated_features: list[tuple[SourceVillageRecord, dict[str, str], Any, bool, str | None]] = []
    repaired_count = 0
    rejected_count = 0
    missing_geom_count = 0
    unnamed_polygon_count = 0
    matched_cen2001_in_geojson: set[str] = set()

    for idx, row in enumerate(gdf_ch.itertuples(index=False)):
        raw_name = str(getattr(row, "NAME", "") or "").strip()
        props = {
            "NAME": raw_name,
            "SUB_DIST": str(getattr(row, "SUB_DIST", "") or "").strip(),
            "TYPE": str(getattr(row, "TYPE", "village") or "village").strip().lower(),
            "CEN_2001": str(getattr(row, "CEN_2001", "") or "").strip(),
        }
        csv_meta = csv_lookup.get(props["CEN_2001"], {})
        if props["CEN_2001"]:
            matched_cen2001_in_geojson.add(props["CEN_2001"])

        cen_2011_code = csv_meta.get("village_code_2011") or None
        sub_dist_code = csv_meta.get("sub_district_code_2011") or (
            props["CEN_2001"][5:10].lstrip("0")
            if props["CEN_2001"].startswith("27509") and len(props["CEN_2001"]) >= 10
            else None
        )
        cen_2001_code = csv_meta.get("village_code_2001") or props["CEN_2001"] or None
        source_rec_id = f"datameet-ch-feat-{idx}"

        geom_raw = getattr(row, "geometry", None)
        if geom_raw is None or geom_raw.is_empty:
            missing_geom_count += 1
            continue

        try:
            validated = validate_and_reproject_geometry(
                geom_raw,
                source_crs=source_crs,
                target_crs=f"EPSG:{PILOT_SRID}",
                expected_kind="polygon",
            )
        except GeometryValidationError as exc:
            logger.warning("Rejected invalid Chandrapur geometry %s: %s", source_rec_id, exc)
            rejected_count += 1
            continue

        if validated.is_repaired:
            repaired_count += 1

        resolved_name = raw_name or csv_meta.get("village_name_2011", "").strip()
        if not resolved_name:
            unnamed_polygon_count += 1
            resolved_name = f"[Unnamed polygon {props['CEN_2001'] or idx}]"
            locality_type = "unassigned_polygon"
        else:
            locality_type = props["TYPE"] or "village"

        rec = SourceVillageRecord(
            source_record_id=source_rec_id,
            name=resolved_name,
            census_2011_code=cen_2011_code,
            sub_district_code=sub_dist_code,
            sub_district_name=props["SUB_DIST"] or None,
        )
        validated_features.append(
            (
                rec,
                {
                    "locality_type": locality_type,
                    "census_2001_code": cen_2001_code or "",
                    "sub_district_name": props["SUB_DIST"],
                },
                validated.geometry,
                validated.is_repaired,
                validated.repair_note,
            )
        )

    csv_missing_from_geojson = len(
        [
            r
            for r in ch_csv.to_dict(orient="records")
            if str(r.get("CEN_2001", "")).strip() not in matched_cen2001_in_geojson
        ]
    )

    lgd_rows = load_optional_lgd_csv(data_dir / "raw" / "lgd_chandrapur_villages.csv")
    outcomes, report = reconcile_villages(
        [item[0] for item in validated_features],
        lgd_rows=lgd_rows,
        with_valid_geometry_count=len(validated_features),
        missing_geometry_count=missing_geom_count + csv_missing_from_geojson,
        invalid_rejected_count=rejected_count,
        repaired_geometry_count=repaired_count,
    )

    report_dict = report.to_dict()
    report_dict["datameet_csv_rows_for_district_509"] = len(ch_csv)
    report_dict["datameet_geojson_features_for_chandrapur"] = len(gdf_ch)
    report_dict["datameet_csv_rows_missing_in_geojson"] = int(csv_missing_from_geojson)
    report_dict["datameet_unnamed_polygons"] = int(unnamed_polygon_count)
    report_path = proc_dir / "chandrapur_reconciliation_report.json"
    report_path.write_text(json.dumps(report_dict, indent=2), encoding="utf-8")

    validation_status = "validated_with_repairs" if repaired_count > 0 else "validated"
    source_record, _ = register_data_source(
        session,
        provider="DataMeet Community",
        dataset_name="Indian Village Boundaries — Chandrapur Extract (mh1/mh.csv)",
        source_url=f"{DATAMEET_BASE_URL}/mh1.geojson",
        downloaded_at=datetime.now(UTC),
        retrieval_method="github_raw_https",
        license_name="ODbL (Open Data Commons Open Database License)",
        source_crs=source_crs,
        target_crs=f"EPSG:{PILOT_SRID}",
        dataset_version="Census-2011-master",
        file_checksum=source_checksum,
        geographic_coverage="Chandrapur District, Maharashtra (Census 2011 code 509)",
        temporal_coverage="Census 2011 baseline",
        validation_status=validation_status,
        record_count=len(validated_features),
        metadata_json={
            "mh_csv_checksum": csv_checksum,
            "geojson_files_inspected": [p.name for p in geojson_paths_used],
            "repaired_count": repaired_count,
            "rejected_count": rejected_count,
            "lgd_reference_status": report.lgd_reference_status,
        },
    )

    # Upsert District from dissolved validated village geometries.
    all_geoms = [item[2] for item in validated_features]
    district_geom_validated = validate_and_reproject_geometry(
        unary_union(all_geoms),
        source_crs=f"EPSG:{PILOT_SRID}",
        target_crs=f"EPSG:{PILOT_SRID}",
        expected_kind="polygon",
    )
    district = session.execute(
        select(District).where(District.census_2011_code == CHANDRAPUR_CENSUS_2011_DISTRICT_CODE)
    ).scalar_one_or_none()

    if district is None:
        district = District(
            name="Chandrapur",
            state_name="Maharashtra",
            census_2011_code=CHANDRAPUR_CENSUS_2011_DISTRICT_CODE,
            lgd_code=CHANDRAPUR_LGD_DISTRICT_CODE,
            source_id=source_record.id,
            area_sq_km=round(district_geom_validated.geometry.area / 1_000_000.0, 4),
            geom=from_shape(district_geom_validated.geometry, srid=PILOT_SRID),
        )
        session.add(district)
        session.flush()

    # Group into Talukas and insert/skip existing.
    taluka_groups: dict[str, list[Any]] = {}
    taluka_names: dict[str, str] = {}
    for rec, meta, geom_32644, _, _ in validated_features:
        t_code = rec.sub_district_code or meta["sub_district_name"] or "UNKNOWN"
        taluka_groups.setdefault(t_code, []).append(geom_32644)
        taluka_names[t_code] = meta["sub_district_name"] or t_code

    taluka_id_by_code: dict[str, int] = {}
    for t_code, t_geoms in sorted(taluka_groups.items()):
        existing_taluka = session.execute(
            select(Taluka).where(
                Taluka.district_id == district.id, Taluka.census_2011_code == t_code
            )
        ).scalar_one_or_none()
        if existing_taluka is not None:
            taluka_id_by_code[t_code] = existing_taluka.id
            continue

        dissolved = validate_and_reproject_geometry(
            unary_union(t_geoms),
            source_crs=f"EPSG:{PILOT_SRID}",
            target_crs=f"EPSG:{PILOT_SRID}",
            expected_kind="polygon",
        )
        taluka = Taluka(
            district_id=district.id,
            name=taluka_names[t_code],
            census_2011_code=t_code,
            lgd_code=None,
            source_id=source_record.id,
            area_sq_km=round(dissolved.geometry.area / 1_000_000.0, 4),
            geom=from_shape(dissolved.geometry, srid=PILOT_SRID),
        )
        session.add(taluka)
        session.flush()
        taluka_id_by_code[t_code] = taluka.id

    # Insert Localities idempotently by (source_id, source_record_id).
    existing_ids = set(
        session.execute(
            select(Locality.source_record_id).where(Locality.source_id == source_record.id)
        ).scalars()
    )
    to_4326 = Transformer.from_crs(f"EPSG:{PILOT_SRID}", "EPSG:4326", always_xy=True)

    for rec, meta, geom_32644, is_repaired, repair_note in validated_features:
        if rec.source_record_id in existing_ids:
            continue
        outcome = outcomes[rec.source_record_id]
        centroid_32644 = geom_32644.centroid
        lon, lat = to_4326.transform(centroid_32644.x, centroid_32644.y)
        t_code = rec.sub_district_code or meta["sub_district_name"] or "UNKNOWN"

        session.add(
            Locality(
                district_id=district.id,
                taluka_id=taluka_id_by_code.get(t_code),
                name=rec.name,
                locality_type=meta["locality_type"],
                census_2011_code=rec.census_2011_code,
                census_2001_code=meta["census_2001_code"] or None,
                lgd_code=outcome.lgd_code,
                sub_district_name=meta["sub_district_name"] or None,
                source_record_id=rec.source_record_id,
                reconciliation_status=outcome.reconciliation_status,
                is_duplicate_name_in_taluka=outcome.is_duplicate_name_in_taluka,
                is_geometry_repaired=is_repaired,
                geometry_repair_note=repair_note,
                source_id=source_record.id,
                area_sq_km=round(geom_32644.area / 1_000_000.0, 4),
                centroid_lat=round(lat, 6),
                centroid_lon=round(lon, 6),
                geom=from_shape(geom_32644, srid=PILOT_SRID),
            )
        )

    session.flush()
    return district, report_dict, checksums


def ingest_hydrorivers(
    session: Session,
    data_dir: Path,
    district_bbox_4326: tuple[float, float, float, float],
) -> tuple[int, str]:
    """Acquire HydroRIVERS Asia zip, clip to Chandrapur + surroundings, and store in PostGIS."""
    raw_zip = data_dir / "raw" / "hydrorivers" / "HydroRIVERS_v10_as_shp.zip"
    download_if_missing(HYDRORIVERS_ASIA_URL, raw_zip, timeout_s=300.0)

    minx, miny, maxx, maxy = district_bbox_4326
    clip_bbox = (minx - 0.25, miny - 0.25, maxx + 0.25, maxy + 0.25)

    extract_dir = raw_zip.parent / "extracted"
    if not list(extract_dir.rglob("*.shp")):
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(raw_zip, "r") as zf:
            for member in zf.infolist():
                target = (extract_dir / member.filename).resolve()
                if not str(target).startswith(str(extract_dir.resolve())):
                    raise ValueError(f"Unsafe zip member path: {member.filename}")
            zf.extractall(extract_dir)

    shp_files = sorted(extract_dir.rglob("*.shp"))
    if not shp_files:
        raise FileNotFoundError(f"No shapefile found inside {raw_zip}")

    # Use OGR spatial filter via GeoPandas bbox so only local river segments are read.
    gdf = gpd.read_file(shp_files[0], bbox=clip_bbox)
    proc_path = data_dir / "processed" / "chandrapur_hydrorivers_4326.geojson"
    proc_path.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(proc_path, driver="GeoJSON")

    zip_checksum = compute_sha256(raw_zip)
    source_crs = gdf.crs.to_string() if gdf.crs else "EPSG:4326"
    source_record, _ = register_data_source(
        session,
        provider="WWF / HydroSHEDS",
        dataset_name="HydroRIVERS v1.0 Asia (Chandrapur & Hydrological Surroundings)",
        source_url=HYDRORIVERS_ASIA_URL,
        downloaded_at=datetime.now(UTC),
        retrieval_method="https_zip_bbox_clip",
        license_name="HydroSHEDS License Agreement (free for scientific/educational/commercial)",
        source_crs=source_crs,
        target_crs=f"EPSG:{PILOT_SRID}",
        dataset_version="v1.0",
        file_checksum=zip_checksum,
        geographic_coverage=f"BBox {clip_bbox} around Chandrapur, Maharashtra",
        temporal_coverage="Static (SRTM-derived)",
        validation_status="validated",
        record_count=len(gdf),
        metadata_json={"processed_subset_checksum": compute_sha256(proc_path)},
    )

    existing_river_ids = set(
        session.execute(
            select(RiverSegment.source_river_id).where(RiverSegment.source_id == source_record.id)
        ).scalars()
    )

    inserted = 0
    for row in gdf.itertuples(index=False):
        hyriv_id = str(getattr(row, "HYRIV_ID", "")).strip()
        if not hyriv_id or hyriv_id in existing_river_ids:
            continue
        geom_raw = getattr(row, "geometry", None)
        validated = validate_and_reproject_geometry(
            geom_raw, source_crs=source_crs, target_crs=f"EPSG:{PILOT_SRID}", expected_kind="line"
        )
        ord_stra = getattr(row, "ORD_STRA", None)
        length_km = getattr(row, "LENGTH_KM", None)
        upland_skm = getattr(row, "UPLAND_SKM", None)
        main_riv = getattr(row, "MAIN_RIV", None)
        next_down = getattr(row, "NEXT_DOWN", None)

        session.add(
            RiverSegment(
                source_river_id=hyriv_id,
                main_river_id=str(main_riv) if main_riv is not None else None,
                next_down_id=str(next_down) if next_down is not None else None,
                # HydroRIVERS v1.0 does not carry river names; keep NULL instead of guessing.
                name=None,
                river_order=int(ord_stra) if ord_stra is not None else None,
                stream_order_type="strahler_ord_stra",
                length_km=float(length_km) if length_km is not None else None,
                catchment_sq_km=float(upland_skm) if upland_skm is not None else None,
                source_id=source_record.id,
                is_geometry_repaired=validated.is_repaired,
                geometry_repair_note=validated.repair_note,
                geom=from_shape(validated.geometry, srid=PILOT_SRID),
            )
        )
        inserted += 1

    session.flush()
    return inserted, zip_checksum


def ingest_upstream_hydrorivers(
    session: Session,
    data_dir: Path,
    *,
    anchor_river_ids: tuple[str, ...] = ("41195109", "41169277"),
    basin_bbox_4326: tuple[float, float, float, float] = (75.5, 19.0, 81.2, 23.0),
) -> tuple[int, int]:
    """Import upstream HydroRIVERS segments draining into Wardha (Bamni) & Wainganga (Pauni).

    Uses HydroRIVERS_v10_as.shp restricted to `basin_bbox_4326`, then keeps only segments
    topologically reachable upstream from `anchor_river_ids` that are not already in DB.
    """
    from collections import defaultdict, deque

    extract_dir = data_dir / "raw" / "hydrorivers" / "extracted"
    shp_files = sorted(extract_dir.rglob("*.shp"))
    if not shp_files:
        raise FileNotFoundError(f"HydroRIVERS shapefile not found under {extract_dir}")

    raw_zip = data_dir / "raw" / "hydrorivers" / "HydroRIVERS_v10_as_shp.zip"
    zip_checksum = compute_sha256(raw_zip) if raw_zip.exists() else compute_sha256(shp_files[0])

    gdf = gpd.read_file(shp_files[0], bbox=basin_bbox_4326)
    source_crs = gdf.crs.to_string() if gdf.crs else "EPSG:4326"

    upstream_adj: dict[str, list[str]] = defaultdict(list)
    row_by_id: dict[str, Any] = {}
    for row in gdf.itertuples(index=False):
        rid = str(getattr(row, "HYRIV_ID", "")).strip()
        nd = str(getattr(row, "NEXT_DOWN", "")).strip()
        if rid:
            row_by_id[rid] = row
            if nd and nd != "0":
                upstream_adj[nd].append(rid)

    reachable: set[str] = set()
    queue: deque[str] = deque(rid for rid in anchor_river_ids if rid in row_by_id)
    while queue:
        cur = queue.popleft()
        if cur in reachable:
            continue
        reachable.add(cur)
        for up_id in upstream_adj.get(cur, []):
            if up_id not in reachable:
                queue.append(up_id)

    source_record, _ = register_data_source(
        session,
        provider="WWF / HydroSHEDS",
        dataset_name="HydroRIVERS v1.0 Asia (Upstream Wardha & Wainganga Catchments)",
        source_url=HYDRORIVERS_ASIA_URL,
        downloaded_at=datetime.now(UTC),
        retrieval_method="local_shapefile_upstream_dag",
        license_name="HydroSHEDS License Agreement (free for scientific/educational/commercial)",
        source_crs=source_crs,
        target_crs=f"EPSG:{PILOT_SRID}",
        dataset_version="v1.0",
        file_checksum=zip_checksum,
        geographic_coverage=(
            f"Upstream Wardha (above HYRIV_ID 41195109) & Wainganga (above 41169277) "
            f"within {basin_bbox_4326}"
        ),
        temporal_coverage="Static (SRTM-derived)",
        validation_status="validated",
        record_count=len(reachable),
    )

    existing_ids = set(session.execute(select(RiverSegment.source_river_id)).scalars())
    inserted = 0
    for rid in sorted(reachable):
        if rid in existing_ids:
            continue
        row = row_by_id[rid]
        geom_raw = getattr(row, "geometry", None)
        validated = validate_and_reproject_geometry(
            geom_raw, source_crs=source_crs, target_crs=f"EPSG:{PILOT_SRID}", expected_kind="line"
        )
        ord_stra = getattr(row, "ORD_STRA", None)
        length_km = getattr(row, "LENGTH_KM", None)
        upland_skm = getattr(row, "UPLAND_SKM", None)
        main_riv = getattr(row, "MAIN_RIV", None)
        next_down = getattr(row, "NEXT_DOWN", None)

        session.add(
            RiverSegment(
                source_river_id=rid,
                main_river_id=str(main_riv) if main_riv is not None else None,
                next_down_id=str(next_down) if next_down is not None else None,
                name=None,
                hydrological_scope="upstream_catchment",
                river_order=int(ord_stra) if ord_stra is not None else None,
                stream_order_type="strahler_ord_stra",
                length_km=float(length_km) if length_km is not None else None,
                catchment_sq_km=float(upland_skm) if upland_skm is not None else None,
                source_id=source_record.id,
                is_geometry_repaired=validated.is_repaired,
                geometry_repair_note=validated.repair_note,
                geom=from_shape(validated.geometry, srid=PILOT_SRID),
            )
        )
        inserted += 1

    session.flush()
    return inserted, len(reachable)


def ingest_monitoring_stations(
    session: Session,
    data_dir: Path,
    district_geom_32644: Any,
) -> tuple[int, str]:
    """Import verified CWC station metadata from INDOFLOODS + explicit unverified locations."""
    raw_dir = data_dir / "raw" / "indofloods"
    meta_path = raw_dir / "metadata_indofloods.csv"
    if not meta_path.exists() or meta_path.stat().st_size == 0:
        record_json = httpx.get(
            INDOFLOODS_META_URL,
            timeout=20.0,
            headers={"User-Agent": "FloodActionConsole/0.1"},
            follow_redirects=True,
        )
        record_json.raise_for_status()
        file_url = next(
            f["links"]["self"]
            for f in record_json.json()["files"]
            if f["key"] == "metadata_indofloods.csv"
        )
        download_if_missing(file_url, meta_path, timeout_s=30.0)

    checksum = compute_sha256(meta_path)
    source_record, _ = register_data_source(
        session,
        provider="HydroSense Lab IIT Delhi / CWC",
        dataset_name="INDOFLOODS v1 Station Metadata + CWC Reference Register",
        source_url="https://zenodo.org/records/14584654",
        downloaded_at=datetime.now(UTC),
        retrieval_method="zenodo_api",
        license_name="CC BY 4.0",
        source_crs="EPSG:4326",
        target_crs=f"EPSG:{PILOT_SRID}",
        dataset_version="v1",
        file_checksum=checksum,
        geographic_coverage="Wardha & Wainganga stations relevant to Chandrapur",
        temporal_coverage="1964-2020 metadata",
        validation_status="validated",
        record_count=4,
    )

    with meta_path.open("r", encoding="utf-8", newline="") as handle:
        rows = {row["GaugeID"]: row for row in csv.DictReader(handle)}

    station_specs: list[dict[str, Any]] = []
    for gauge_id, river_label in [
        ("INDOFLOODS-gauge-609", "Wardha"),
        ("INDOFLOODS-gauge-571", "Wainganga"),
    ]:
        row = rows[gauge_id]
        lat = float(row["Latitude"])
        lon = float(row["Longitude"])
        pt = validate_and_reproject_geometry(
            Point(lon, lat),
            source_crs="EPSG:4326",
            target_crs=f"EPSG:{PILOT_SRID}",
            expected_kind="point",
        ).geometry
        inside = bool(district_geom_32644.contains(pt))
        wl = row.get("Warning Level")
        dl = row.get("Danger Level")
        station_specs.append(
            {
                "station_code": gauge_id,
                "name": row["Station"].strip(),
                "river_name": river_label,
                "basin_name": "Godavari",
                "admin_district": (
                    "Chandrapur" if inside else "Bhandara (upstream Wainganga)"
                ),
                "station_type": "cwc_level_forecast",
                "verification_status": "verified_cwc",
                "is_inside_chandrapur": inside,
                "source_crs": "EPSG:4326",
                "latitude": lat,
                "longitude": lon,
                "warning_level_m": float(wl) if wl else None,
                "danger_level_m": float(dl) if dl else None,
                "high_flood_level_m": 176.45 if gauge_id == "INDOFLOODS-gauge-609" else 237.12,
                "historical_data_availability": (
                    f"INDOFLOODS open daily water level ({row.get('Level_Entries')} rows) "
                    f"& streamflow ({row.get('Streamflow_Entries')} rows), "
                    f"{row.get('Start_date')}..{row.get('End_date')}; live CWC telemetry unlinked."
                ),
                "last_verified_at": datetime(2026, 12, 25, tzinfo=UTC),
                "provenance_note": (
                    f"Verified from INDOFLOODS metadata_indofloods.csv ({gauge_id}, "
                    f"record window {row.get('Start_date')}..{row.get('End_date')}); "
                    "HFL per CWC station documentation."
                ),
                "geom": from_shape(pt, srid=PILOT_SRID),
            }
        )

    # Unverified coordinates for Ghugus and Ashti — NEVER invent coordinates!
    station_specs.extend(
        [
            {
                "station_code": "CWC-UNVERIFIED-GHUGUS",
                "name": "Ghugus",
                "river_name": "Wardha",
                "basin_name": "Godavari",
                "admin_district": "Chandrapur (point location unverified)",
                "station_type": "cwc_hydromet_telemetry",
                "verification_status": "unverified_location",
                "is_inside_chandrapur": True,
                "source_crs": None,
                "latitude": None,
                "longitude": None,
                "warning_level_m": None,
                "danger_level_m": None,
                "high_flood_level_m": None,
                "historical_data_availability": (
                    "Named in CWC Nagpur hydromet telemetry table; public historical "
                    "time-series and verified gauge coordinates unavailable."
                ),
                "last_verified_at": datetime(2026, 12, 25, tzinfo=UTC),
                "provenance_note": (
                    "Named in CWC Nagpur hydromet/RF telemetry listings for Wardha River "
                    "(Chandrapur district); exact CWC gauge coordinates not yet confirmed from an "
                    "official station coordinate table."
                ),
                "geom": None,
            },
            {
                "station_code": "CWC-UNVERIFIED-ASHTI",
                "name": "Ashti",
                "river_name": "Wainganga",
                "basin_name": "Godavari",
                "admin_district": "Gadchiroli border (outside Chandrapur; location unverified)",
                "station_type": "cwc_hydromet_telemetry",
                "verification_status": "unverified_location",
                "is_inside_chandrapur": False,
                "source_crs": None,
                "latitude": None,
                "longitude": None,
                "warning_level_m": None,
                "danger_level_m": None,
                "high_flood_level_m": None,
                "historical_data_availability": (
                    "Named in CWC Nagpur telemetry table near confluence region; public "
                    "historical time-series and verified gauge coordinates unavailable."
                ),
                "last_verified_at": datetime(2026, 12, 25, tzinfo=UTC),
                "provenance_note": (
                    "Named in CWC Nagpur Wainganga telemetry listings near the Wainganga-Wardha "
                    "confluence region (bordering Gadchiroli district, outside Chandrapur); exact "
                    "gauge coordinates not yet confirmed."
                ),
                "geom": None,
            },
        ]
    )

    inserted = 0
    for spec in station_specs:
        existing = session.execute(
            select(MonitoringStation).where(
                MonitoringStation.station_code == spec["station_code"]
            )
        ).scalar_one_or_none()
        if existing is not None:
            for field_name in (
                "admin_district",
                "source_crs",
                "historical_data_availability",
                "last_verified_at",
                "provenance_note",
            ):
                setattr(existing, field_name, spec[field_name])
            continue
        session.add(MonitoringStation(source_id=source_record.id, **spec))
        inserted += 1

    session.flush()
    return inserted, checksum


def ingest_terrain_and_landcover(
    session: Session,
    data_dir: Path,
    district_geom_4326: Any,
) -> tuple[int, dict[str, str]]:
    """Download intersecting Copernicus DEM GLO-30 & ESA WorldCover tiles and clip to EPSG:32644."""
    minx, miny, maxx, maxy = district_geom_4326.bounds
    checksums: dict[str, str] = {}
    proc_dir = data_dir / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)
    inserted_rasters = 0

    # 1. Copernicus DEM GLO-30 tiles
    dem_raw_dir = data_dir / "raw" / "copernicus_dem"
    dem_tiles = copernicus_glo30_tile_names(minx, miny, maxx, maxy)
    dem_raw_paths: list[Path] = []
    for tile_key in dem_tiles:
        url = f"{COPERNICUS_DEM_S3_BASE}/{tile_key}/{tile_key}.tif"
        dest = dem_raw_dir / f"{tile_key}.tif"
        try:
            download_if_missing(url, dest, timeout_s=180.0)
            dem_raw_paths.append(dest)
            checksums[f"dem_{tile_key}"] = compute_sha256(dest)
        except httpx.HTTPStatusError as exc:
            logger.warning("Skipping unavailable DEM tile %s: %s", tile_key, exc)

    if dem_raw_paths:
        dem_proc_path = proc_dir / "chandrapur_dem_glo30_32644.tif"
        dem_meta = clip_and_reproject_rasters(
            dem_raw_paths,
            dem_proc_path,
            district_geom_4326,
            target_crs=f"EPSG:{PILOT_SRID}",
            target_resolution_m=30.0,
            resampling=Resampling.bilinear,
            target_nodata=-9999.0,
            dtype="float32",
        )
        dem_proc_checksum = compute_sha256(dem_proc_path)
        checksums["dem_processed_32644"] = dem_proc_checksum

        dem_source, _ = register_data_source(
            session,
            provider="European Union / ESA Copernicus",
            dataset_name="Copernicus DEM GLO-30 (Chandrapur Clipped Mosaic)",
            source_url=COPERNICUS_DEM_S3_BASE,
            downloaded_at=datetime.now(UTC),
            retrieval_method="aws_s3_public_https",
            license_name="CC BY 4.0 (© Copernicus contributors)",
            source_crs=dem_meta.source_crs,
            target_crs=f"EPSG:{PILOT_SRID}",
            dataset_version="GLO-30",
            file_checksum=dem_proc_checksum,
            geographic_coverage="Chandrapur District, Maharashtra",
            temporal_coverage="Static (TanDEM-X 2010-2015)",
            validation_status="validated",
            record_count=len(dem_raw_paths),
            metadata_json={
                "raw_tiles": [p.name for p in dem_raw_paths],
                "raw_tile_checksums": {k: v for k, v in checksums.items() if k.startswith("dem_C")},
                "resolution_m": 30.0,
                "nodata_value": -9999.0,
            },
        )
        existing_dem = session.execute(
            select(RasterDataset).where(
                RasterDataset.source_id == dem_source.id,
                RasterDataset.tile_id == "CHANDRAPUR_MOSAIC_30M",
            )
        ).scalar_one_or_none()
        if existing_dem is None:
            session.add(
                RasterDataset(
                    source_id=dem_source.id,
                    dataset_kind="dem_copernicus_glo30",
                    tile_id="CHANDRAPUR_MOSAIC_30M",
                    raw_file_path=str(dem_raw_dir.relative_to(data_dir.parent)),
                    processed_file_path=str(dem_proc_path.relative_to(data_dir.parent)),
                    source_crs=dem_meta.source_crs,
                    target_crs=dem_meta.target_crs,
                    resolution_m=dem_meta.resolution_m,
                    nodata_value=dem_meta.nodata_value,
                    acquisition_date="2010-2015 (TanDEM-X)",
                    processing_history=(
                        f"Downloaded {len(dem_raw_paths)} GLO-30 tiles; masked to Chandrapur "
                        "boundary and reprojected via bilinear resampling to EPSG:32644 (30m)."
                    ),
                    bounds_4326=dem_meta.bounds_4326,
                    geom=from_shape(dem_meta.footprint_32644, srid=PILOT_SRID),
                )
            )
            inserted_rasters += 1

    # 2. ESA WorldCover 2021 (10m)
    wc_raw_dir = data_dir / "raw" / "esa_worldcover"
    wc_tiles = worldcover_tile_names(minx, miny, maxx, maxy)
    wc_raw_paths: list[Path] = []
    for tile_id in wc_tiles:
        fname = f"ESA_WorldCover_10m_2021_v200_{tile_id}_Map.tif"
        url = f"{ESA_WORLDCOVER_S3_BASE}/{fname}"
        dest = wc_raw_dir / fname
        download_if_missing(url, dest, timeout_s=300.0)
        wc_raw_paths.append(dest)
        checksums[f"worldcover_{tile_id}"] = compute_sha256(dest)

    if wc_raw_paths:
        raw_info = inspect_geotiff(wc_raw_paths[0], nominal_resolution_m=10.0)
        wc_proc_path = proc_dir / "chandrapur_worldcover_2021_32644.tif"
        wc_meta = clip_and_reproject_rasters(
            wc_raw_paths,
            wc_proc_path,
            district_geom_4326,
            target_crs=f"EPSG:{PILOT_SRID}",
            target_resolution_m=10.0,
            resampling=Resampling.nearest,
            target_nodata=0.0,
            dtype="uint8",
        )
        wc_proc_checksum = compute_sha256(wc_proc_path)
        checksums["worldcover_processed_32644"] = wc_proc_checksum

        wc_source, _ = register_data_source(
            session,
            provider="European Space Agency (ESA)",
            dataset_name="ESA WorldCover 10m 2021 v200 (Chandrapur Clipped)",
            source_url=ESA_WORLDCOVER_S3_BASE,
            downloaded_at=datetime.now(UTC),
            retrieval_method="aws_s3_public_https",
            license_name="CC BY 4.0",
            source_crs=raw_info.source_crs,
            target_crs=f"EPSG:{PILOT_SRID}",
            dataset_version="v200-2021",
            file_checksum=wc_proc_checksum,
            geographic_coverage="Chandrapur District, Maharashtra",
            temporal_coverage="2021",
            validation_status="validated",
            record_count=len(wc_raw_paths),
            metadata_json={
                "raw_tiles": [p.name for p in wc_raw_paths],
                "resolution_m": 10.0,
                "nodata_value": 0.0,
            },
        )
        existing_wc = session.execute(
            select(RasterDataset).where(
                RasterDataset.source_id == wc_source.id,
                RasterDataset.tile_id == "CHANDRAPUR_WORLDCOVER_2021_10M",
            )
        ).scalar_one_or_none()
        if existing_wc is None:
            session.add(
                RasterDataset(
                    source_id=wc_source.id,
                    dataset_kind="landcover_esa_worldcover",
                    tile_id="CHANDRAPUR_WORLDCOVER_2021_10M",
                    raw_file_path=str(wc_raw_dir.relative_to(data_dir.parent)),
                    processed_file_path=str(wc_proc_path.relative_to(data_dir.parent)),
                    source_crs=wc_meta.source_crs,
                    target_crs=wc_meta.target_crs,
                    resolution_m=wc_meta.resolution_m,
                    nodata_value=wc_meta.nodata_value,
                    acquisition_date="2021",
                    processing_history=(
                        f"Downloaded {len(wc_raw_paths)} ESA WorldCover 2021 v200 tiles; masked "
                        "to Chandrapur boundary and reprojected via nearest-neighbor to EPSG:32644 "
                        "(10m)."
                    ),
                    bounds_4326=wc_meta.bounds_4326,
                    geom=from_shape(wc_meta.footprint_32644, srid=PILOT_SRID),
                )
            )
            inserted_rasters += 1

    session.flush()
    return inserted_rasters, checksums


def run_chandrapur_ingestion(session: Session, data_dir: Path) -> IngestSummary:
    """Execute full reproducible Chandrapur geography, river, station, and raster import."""
    district, report_dict, admin_checksums = ingest_administrative_geography(session, data_dir)

    # Reconstruct district polygon in 32644 & 4326 for spatial filtering and clipping.
    from geoalchemy2.shape import to_shape

    district_geom_32644 = to_shape(district.geom)
    to_4326 = Transformer.from_crs(f"EPSG:{PILOT_SRID}", "EPSG:4326", always_xy=True)
    district_geom_4326 = shapely_transform(to_4326.transform, district_geom_32644)

    river_count, river_checksum = ingest_hydrorivers(session, data_dir, district_geom_4326.bounds)
    station_count, station_checksum = ingest_monitoring_stations(
        session, data_dir, district_geom_32644
    )
    raster_count, raster_checksums = ingest_terrain_and_landcover(
        session, data_dir, district_geom_4326
    )

    session.commit()

    taluka_count = len(
        session.execute(select(Taluka.id).where(Taluka.district_id == district.id)).all()
    )
    locality_count = len(
        session.execute(select(Locality.id).where(Locality.district_id == district.id)).all()
    )

    checksums = {
        **admin_checksums,
        "hydrorivers_asia_zip": river_checksum,
        "indofloods_metadata_csv": station_checksum,
        **raster_checksums,
    }
    return IngestSummary(
        district_count=1,
        taluka_count=taluka_count,
        locality_count=locality_count,
        repaired_locality_count=int(report_dict["datameet_repaired_geometries"]),
        rejected_locality_count=int(report_dict["datameet_invalid_rejected"]),
        river_segment_count=river_count,
        station_count=station_count,
        raster_dataset_count=raster_count,
        checksums=checksums,
        reconciliation_report_path=str(
            data_dir / "processed" / "chandrapur_reconciliation_report.json"
        ),
    )
