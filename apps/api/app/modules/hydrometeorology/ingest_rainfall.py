"""Rainfall data ingestion adapter and area-weighted spatial aggregation.

Supports IMD 0.25-degree daily gridded rainfall and shared area-weighted
polygon intersection for gridded precipitation products.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
from geoalchemy2.shape import to_shape
from shapely.geometry import box
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.data_source import DataSource
from app.models.geography import PILOT_SRID, Locality
from app.models.hydrometeorology import DataIngestionRun, WeatherObservation
from app.modules.geography.data_source_registry import register_data_source
from app.modules.geography.geometry_utils import compute_sha256

PROCESSING_VERSION = "phase1_3_v1"
TARGET_CRS = f"EPSG:{PILOT_SRID}"


def _ensure_utc(dt: datetime | pd.Timestamp) -> datetime:
    if isinstance(dt, datetime):
        py_dt = dt
    else:
        raw = dt.to_pydatetime()
        if not isinstance(raw, datetime):
            raise TypeError(f"Expected datetime from Timestamp, got {type(raw).__name__}")
        py_dt = raw
    if py_dt.tzinfo is None:
        return py_dt.replace(tzinfo=UTC)
    return py_dt.astimezone(UTC)


def build_locality_gdf(session: Session) -> gpd.GeoDataFrame:
    """Load Chandrapur locality polygons from PostGIS into an EPSG:32644 GeoDataFrame."""
    localities = list(session.scalars(select(Locality).order_by(Locality.id)).all())
    if not localities:
        return gpd.GeoDataFrame(
            {
                "locality_id": pd.Series(dtype="int64"),
                "geometry": gpd.GeoSeries([], crs=TARGET_CRS),
            },
            geometry="geometry",
            crs=TARGET_CRS,
        )

    return gpd.GeoDataFrame(
        {
            "locality_id": [int(loc.id) for loc in localities],
            "geometry": [to_shape(loc.geom) for loc in localities],
        },
        geometry="geometry",
        crs=TARGET_CRS,
    )


def aggregate_gridded_rainfall_to_localities(
    grid_df: pd.DataFrame,
    locality_gdf: gpd.GeoDataFrame,
    *,
    grid_resolution_deg: float = 0.25,
    date_col: str = "observation_date",
    lat_col: str = "lat",
    lon_col: str = "lon",
    value_col: str = "rainfall_mm",
) -> pd.DataFrame:
    """Aggregate gridded rainfall onto locality polygons by area-weighted intersection.

    For each unique grid cell `(lat, lon)`, builds an EPSG:4326 grid-cell polygon of
    width/height `grid_resolution_deg`, projects it to `EPSG:32644`, and computes exact
    area overlap weights against every intersecting locality polygon.

    For each `(locality_id, observation_date)` with at least one valid intersecting cell:
      - `value_mm = sum(precip_i * overlap_area_i) / sum(overlap_area_i)`
      - `grid_coverage_fraction = min(1.0, sum(overlap_area_i) / locality_area)`
    """
    output_cols = [
        "locality_id",
        "observation_date",
        "raw_value_mm",
        "value_mm",
        "grid_coverage_fraction",
        "intersecting_cell_count",
    ]
    if grid_df.empty or locality_gdf.empty:
        return pd.DataFrame(columns=output_cols)
    if grid_resolution_deg <= 0:
        raise ValueError("grid_resolution_deg must be positive")

    required_cols = {date_col, lat_col, lon_col, value_col}
    missing_cols = required_cols - set(grid_df.columns)
    if missing_cols:
        raise ValueError(f"Missing required grid columns: {sorted(missing_cols)}")

    working = grid_df[[date_col, lat_col, lon_col, value_col]].copy()
    working[lat_col] = pd.to_numeric(working[lat_col], errors="coerce")
    working[lon_col] = pd.to_numeric(working[lon_col], errors="coerce")
    working[value_col] = pd.to_numeric(working[value_col], errors="coerce")
    working = working.dropna(subset=[date_col, lat_col, lon_col, value_col])
    if working.empty:
        return pd.DataFrame(columns=output_cols)

    working["_obs_dt"] = working[date_col].apply(_ensure_utc)

    # Deduplicate same (cell, timestamp) conservatively by averaging duplicate raw cell rows.
    working = (
        working.groupby(["_obs_dt", lat_col, lon_col], as_index=False)[value_col]
        .mean()
        .reset_index(drop=True)
    )

    locs = locality_gdf[["locality_id", "geometry"]].copy()
    if locs.crs is None:
        locs = locs.set_crs(TARGET_CRS)
    elif str(locs.crs) != TARGET_CRS:
        locs = locs.to_crs(TARGET_CRS)
    locs["_locality_area_m2"] = locs.geometry.area
    locs = locs[locs["_locality_area_m2"] > 0].copy()
    if locs.empty:
        return pd.DataFrame(columns=output_cols)

    unique_cells = (
        working[[lat_col, lon_col]]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    unique_cells["_cell_id"] = unique_cells.index.astype(int)
    half = grid_resolution_deg / 2.0
    cell_geoms = [
        box(
            float(row[lon_col]) - half,
            float(row[lat_col]) - half,
            float(row[lon_col]) + half,
            float(row[lat_col]) + half,
        )
        for _, row in unique_cells.iterrows()
    ]
    cells_gdf = gpd.GeoDataFrame(unique_cells, geometry=cell_geoms, crs="EPSG:4326").to_crs(
        TARGET_CRS
    )

    intersections = gpd.overlay(
        locs[["locality_id", "_locality_area_m2", "geometry"]],
        cells_gdf[["_cell_id", lat_col, lon_col, "geometry"]],
        how="intersection",
        keep_geom_type=False,
    )
    if intersections.empty:
        return pd.DataFrame(columns=output_cols)

    intersections["_overlap_area_m2"] = intersections.geometry.area
    weights = intersections[intersections["_overlap_area_m2"] > 0][
        ["locality_id", "_locality_area_m2", "_cell_id", "_overlap_area_m2"]
    ].copy()
    if weights.empty:
        return pd.DataFrame(columns=output_cols)

    working = working.merge(unique_cells, on=[lat_col, lon_col], how="inner")
    joined = working.merge(weights, on="_cell_id", how="inner")
    if joined.empty:
        return pd.DataFrame(columns=output_cols)

    joined["_weighted_precip"] = joined[value_col] * joined["_overlap_area_m2"]

    grouped = (
        joined.groupby(["locality_id", "_obs_dt"], as_index=False)
        .agg(
            weighted_sum=("_weighted_precip", "sum"),
            overlap_sum=("_overlap_area_m2", "sum"),
            locality_area=("_locality_area_m2", "first"),
            intersecting_cell_count=("_cell_id", "nunique"),
        )
    )
    grouped = grouped[grouped["overlap_sum"] > 0].copy()
    if grouped.empty:
        return pd.DataFrame(columns=output_cols)

    grouped["raw_value_mm"] = grouped["weighted_sum"] / grouped["overlap_sum"]
    grouped["value_mm"] = grouped["raw_value_mm"].round(4)
    grouped["grid_coverage_fraction"] = (
        grouped["overlap_sum"] / grouped["locality_area"]
    ).clip(lower=0.0, upper=1.0).round(6)
    grouped = grouped.rename(columns={"_obs_dt": "observation_date"})
    grouped["locality_id"] = grouped["locality_id"].astype(int)

    return grouped[output_cols].sort_values(
        ["observation_date", "locality_id"]
    ).reset_index(drop=True)


def ingest_imd_rainfall(
    file_path: Path,
    data_source_id: uuid.UUID | None,
    ingestion_run_id: uuid.UUID | None,
    session: Session,
    *,
    grid_resolution_deg: float = 0.25,
) -> dict[str, Any]:
    """Ingest IMD 0.25-degree daily rainfall CSV into `weather_observations`.

    Expected CSV header: `date,lat,lon,rainfall_mm`
    """
    if not file_path.exists():
        raise FileNotFoundError(f"IMD rainfall file not found: {file_path}")

    df = pd.read_csv(file_path, parse_dates=["date"])
    if df.empty:
        return {
            "records_processed": 0,
            "records_inserted": 0,
            "localities_affected": 0,
            "ingestion_status": "completed",
        }

    resolved_source_id = data_source_id
    if resolved_source_id is None:
        src, _ = register_data_source(
            session,
            provider="India Meteorological Department (IMD)",
            dataset_name=f"IMD 0.25deg Daily Gridded Rainfall ({file_path.name})",
            source_url="https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html",
            downloaded_at=datetime.now(UTC),
            retrieval_method="local_csv_import",
            license_name="IMD Gridded Rainfall Data Policy (research/non-commercial)",
            source_crs="EPSG:4326",
            target_crs=TARGET_CRS,
            dataset_version="0.25deg_daily",
            file_checksum=compute_sha256(file_path),
            geographic_coverage="Chandrapur District, Maharashtra",
            temporal_coverage=None,
            validation_status="raw",
            record_count=len(df),
        )
        resolved_source_id = src.id

    locality_gdf = build_locality_gdf(session)
    agg_df = aggregate_gridded_rainfall_to_localities(
        df,
        locality_gdf,
        grid_resolution_deg=grid_resolution_deg,
        date_col="date",
        lat_col="lat",
        lon_col="lon",
        value_col="rainfall_mm",
    )

    if agg_df.empty:
        return {
            "records_processed": 0,
            "records_inserted": 0,
            "localities_affected": 0,
            "ingestion_status": "completed",
        }

    rows = [
        {
            "id": uuid.uuid4(),
            "data_source_id": resolved_source_id,
            "observation_date": row["observation_date"],
            "locality_id": int(row["locality_id"]),
            "raw_value_mm": float(row["raw_value_mm"]),
            "value_mm": float(row["value_mm"]),
            "source_dataset": "IMD_0.25_daily",
            "grid_coverage_fraction": float(row["grid_coverage_fraction"]),
            "quality_flag": "area_weighted",
            "validation_status": "raw",
            "processing_version": PROCESSING_VERSION,
            "ingestion_run_id": ingestion_run_id,
        }
        for _, row in agg_df.iterrows()
    ]

    inserted_total = 0
    batch_size = 1000
    for i in range(0, len(rows), batch_size):
        stmt = (
            pg_insert(WeatherObservation)
            .values(rows[i : i + batch_size])
            .on_conflict_do_nothing(
                index_elements=["data_source_id", "observation_date", "locality_id"]
            )
        )
        res = session.execute(stmt)
        inserted_total += int(getattr(res, "rowcount", 0) or 0)

    count_subq = (
        select(func.count(WeatherObservation.id))
        .where(WeatherObservation.data_source_id == resolved_source_id)
        .scalar_subquery()
    )
    session.execute(
        update(DataSource)
        .where(DataSource.id == resolved_source_id)
        .values(record_count=count_subq)
    )
    session.flush()

    return {
        "records_processed": len(rows),
        "records_inserted": inserted_total,
        "localities_affected": int(agg_df["locality_id"].nunique()),
        "ingestion_status": "completed",
    }


def get_ingestion_summary(
    ingestion_run_id: uuid.UUID,
    session: Session,
) -> dict[str, Any]:
    """Return weather observation summary statistics for an ingestion run."""
    row = session.execute(
        select(
            func.count(WeatherObservation.id),
            func.count(func.distinct(WeatherObservation.locality_id)),
        ).where(WeatherObservation.ingestion_run_id == ingestion_run_id)
    ).one()

    return {
        "total_observations": int(row[0] or 0),
        "localities_with_data": int(row[1] or 0),
        "run_id": str(ingestion_run_id),
        "status": "complete",
    }


def create_ingestion_run(
    run_name: str,
    session: Session,
) -> uuid.UUID:
    """Create a new `DataIngestionRun` provenance record."""
    run = DataIngestionRun(
        id=uuid.uuid4(),
        run_name=run_name,
        started_at=datetime.now(UTC),
        status="running",
    )
    session.add(run)
    session.flush()
    return run.id


def complete_ingestion_run(
    ingestion_run_id: uuid.UUID,
    summary: dict[str, Any],
    session: Session,
    *,
    status: str = "complete",
) -> None:
    """Mark an ingestion run complete and persist summary JSON."""
    session.execute(
        update(DataIngestionRun)
        .where(DataIngestionRun.id == ingestion_run_id)
        .values(
            completed_at=datetime.now(UTC),
            status=status,
            summary_json=summary,
        )
    )
    session.flush()


__all__ = [
    "aggregate_gridded_rainfall_to_localities",
    "build_locality_gdf",
    "complete_ingestion_run",
    "create_ingestion_run",
    "get_ingestion_summary",
    "ingest_imd_rainfall",
]
