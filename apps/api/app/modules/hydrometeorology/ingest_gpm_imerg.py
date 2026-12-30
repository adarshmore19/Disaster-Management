"""NASA GPM IMERG precipitation ingestion adapter.

Supports NASA GPM IMERG Final Run V07 (daily) in HDF5 (.h5) or NetCDF (.nc)
using lazy optional `h5py`/`xarray` imports and area-weighted locality aggregation.
"""

from __future__ import annotations

import importlib
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.data_source import DataSource
from app.models.hydrometeorology import WeatherObservation
from app.modules.geography.data_source_registry import register_data_source
from app.modules.geography.geometry_utils import compute_sha256
from app.modules.hydrometeorology.ingest_rainfall import (
    PROCESSING_VERSION,
    TARGET_CRS,
    aggregate_gridded_rainfall_to_localities,
    build_locality_gdf,
)

# Chandrapur + immediate hydrological buffer in EPSG:4326 for early raster subsetting.
CHANDRAPUR_BBOX_4326 = (78.54, 19.20, 80.25, 20.99)


def _require_optional_module(module_name: str, format_label: str) -> Any:
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            f"Optional dependency '{module_name}' is required to parse {format_label} files. "
            f"Install it in the API environment before ingesting {format_label} products."
        ) from exc


def _normalize_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _grid_arrays_to_dataframe(
    lat_vals: np.ndarray,
    lon_vals: np.ndarray,
    precip_2d: np.ndarray,
    observation_date: datetime,
    *,
    bbox_4326: tuple[float, float, float, float] | None = CHANDRAPUR_BBOX_4326,
) -> pd.DataFrame:
    """Flatten 1D lat/lon axes + 2D precipitation grid into a clipped DataFrame."""
    lat_1d = np.asarray(lat_vals, dtype=np.float64).ravel()
    lon_1d = np.asarray(lon_vals, dtype=np.float64).ravel()
    grid = np.asarray(precip_2d, dtype=np.float64)

    if grid.ndim != 2:
        raise ValueError(f"Expected 2D precipitation slice, got shape {grid.shape}")

    if grid.shape == (lat_1d.size, lon_1d.size):
        lon_mesh, lat_mesh = np.meshgrid(lon_1d, lat_1d)
    elif grid.shape == (lon_1d.size, lat_1d.size):
        lat_mesh, lon_mesh = np.meshgrid(lat_1d, lon_1d)
    else:
        raise ValueError(
            f"Precipitation grid shape {grid.shape} does not match "
            f"lat ({lat_1d.size}) and lon ({lon_1d.size}) axes"
        )

    df = pd.DataFrame(
        {
            "observation_date": _normalize_utc(observation_date),
            "lat": lat_mesh.ravel(),
            "lon": lon_mesh.ravel(),
            "precipitation_mm": grid.ravel(),
        }
    )
    df = df.dropna(subset=["lat", "lon", "precipitation_mm"])
    df = df[np.isfinite(df["precipitation_mm"])]

    if bbox_4326 is not None:
        minx, miny, maxx, maxy = bbox_4326
        # Keep 0.15 deg margin around AOI so boundary-overlapping cells are retained.
        df = df[
            (df["lon"] >= minx - 0.15)
            & (df["lon"] <= maxx + 0.15)
            & (df["lat"] >= miny - 0.15)
            & (df["lat"] <= maxy + 0.15)
        ]

    return df.reset_index(drop=True)


def _extract_hdf5_observation_date(
    handle: Any, explicit_date: datetime | None
) -> datetime:
    if explicit_date is not None:
        return _normalize_utc(explicit_date)

    for attr_key in ("BeginDate", "StartDate", "observation_date", "date"):
        raw = handle.attrs.get(attr_key)
        if raw is None and "Grid" in handle:
            raw = handle["Grid"].attrs.get(attr_key)
        if raw is not None:
            text = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
            parsed = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
            return _normalize_utc(parsed)

    raise ValueError(
        "Explicit observation_date is required when GPM HDF5 metadata lacks BeginDate/StartDate"
    )


def _load_hdf5(
    file_path: Path,
    *,
    observation_date: datetime | None = None,
) -> pd.DataFrame:
    """Load GPM HDF5 (/Grid/lat, /Grid/lon, /Grid/precipitation) without inventing dates."""
    h5py = _require_optional_module("h5py", "GPM IMERG HDF5")
    with h5py.File(file_path, "r") as handle:
        obs_dt = _extract_hdf5_observation_date(handle, observation_date)
        lat = np.asarray(handle["/Grid/lat"][:])
        lon = np.asarray(handle["/Grid/lon"][:])
        precip = np.asarray(handle["/Grid/precipitation"][:])
        precip_2d = precip[0, :, :] if precip.ndim == 3 else precip
        return _grid_arrays_to_dataframe(lat, lon, precip_2d, obs_dt)


def _load_netcdf(
    file_path: Path,
    *,
    observation_date: datetime | None = None,
) -> pd.DataFrame:
    """Load GPM NetCDF precipitation dataset with explicit lat/lon meshgrid alignment."""
    xr = _require_optional_module("xarray", "GPM IMERG NetCDF")
    with xr.open_dataset(file_path) as ds:
        precip_var = next(
            (str(var) for var in ds.data_vars if "precip" in str(var).lower()),
            None,
        )
        if precip_var is None:
            raise ValueError("No precipitation variable found in NetCDF file")

        lat_name = next((c for c in ("lat", "latitude") if c in ds.coords), None)
        lon_name = next((c for c in ("lon", "longitude") if c in ds.coords), None)
        if lat_name is None or lon_name is None:
            raise ValueError(
                "NetCDF file must contain 'lat'/'latitude' and 'lon'/'longitude' coords"
            )

        data_array = ds[precip_var].load()
        lat_vals = np.asarray(ds[lat_name].values)
        lon_vals = np.asarray(ds[lon_name].values)

        if "time" in data_array.dims:
            time_coords = ds["time"].values
            frames: list[pd.DataFrame] = []
            for t_idx in range(len(time_coords)):
                raw_t = pd.Timestamp(time_coords[t_idx]).to_pydatetime()
                obs_dt = _normalize_utc(raw_t)
                slice_da = data_array.isel(time=t_idx).transpose(lat_name, lon_name)
                frames.append(
                    _grid_arrays_to_dataframe(lat_vals, lon_vals, slice_da.values, obs_dt)
                )
            return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

        if observation_date is None:
            raise ValueError(
                "Explicit observation_date is required when GPM NetCDF lacks a 'time' coordinate"
            )
        slice_da = data_array.transpose(lat_name, lon_name)
        return _grid_arrays_to_dataframe(
            lat_vals, lon_vals, slice_da.values, _normalize_utc(observation_date)
        )


def ingest_gpm_imerg(
    file_path: Path,
    data_source_id: uuid.UUID | None,
    ingestion_run_id: uuid.UUID | None,
    session: Session,
    *,
    observation_date: datetime | None = None,
    grid_resolution_deg: float = 0.1,
) -> dict[str, Any]:
    """Ingest NASA GPM IMERG daily HDF5/NetCDF precipitation into `weather_observations`."""
    if not file_path.exists():
        raise FileNotFoundError(f"GPM IMERG file not found: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix in {".h5", ".hdf5"}:
        grid_df = _load_hdf5(file_path, observation_date=observation_date)
    elif suffix in {".nc", ".nc4"}:
        grid_df = _load_netcdf(file_path, observation_date=observation_date)
    else:
        raise ValueError(f"Unsupported GPM IMERG file format: {file_path.suffix}")

    if grid_df.empty:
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
            provider="NASA GES DISC / JAXA",
            dataset_name=f"NASA GPM IMERG V07 ({file_path.name})",
            source_url="https://disc.gsfc.nasa.gov/",
            downloaded_at=datetime.now(UTC),
            retrieval_method="local_gpm_import",
            license_name="NASA Open Data Policy",
            source_crs="EPSG:4326",
            target_crs=TARGET_CRS,
            dataset_version="V07",
            file_checksum=compute_sha256(file_path),
            geographic_coverage="Chandrapur District, Maharashtra",
            temporal_coverage=None,
            validation_status="raw",
            record_count=len(grid_df),
        )
        resolved_source_id = src.id

    locality_gdf = build_locality_gdf(session)
    agg_df = aggregate_gridded_rainfall_to_localities(
        grid_df,
        locality_gdf,
        grid_resolution_deg=grid_resolution_deg,
        date_col="observation_date",
        lat_col="lat",
        lon_col="lon",
        value_col="precipitation_mm",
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
            "source_dataset": "GPM_IMERG_V07",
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


def get_gpm_product_info(file_path: Path) -> dict[str, Any]:
    """Extract lightweight metadata from a GPM IMERG HDF5 or NetCDF file."""
    suffix = file_path.suffix.lower()
    if suffix in {".h5", ".hdf5"}:
        h5py = _require_optional_module("h5py", "GPM IMERG HDF5")
        with h5py.File(file_path, "r") as handle:
            return {
                "format": "HDF5",
                "metadata": {str(k): str(v) for k, v in handle.attrs.items()},
                "shape": tuple(handle["/Grid/precipitation"].shape),
            }
    if suffix in {".nc", ".nc4"}:
        xr = _require_optional_module("xarray", "GPM IMERG NetCDF")
        with xr.open_dataset(file_path) as ds:
            return {
                "format": "NetCDF",
                "metadata": {str(k): str(v) for k, v in ds.attrs.items()},
                "variables": [str(v) for v in ds.data_vars.keys()],
            }
    raise ValueError(f"Unsupported GPM IMERG file format: {file_path.suffix}")


__all__ = [
    "_grid_arrays_to_dataframe",
    "get_gpm_product_info",
    "ingest_gpm_imerg",
]
