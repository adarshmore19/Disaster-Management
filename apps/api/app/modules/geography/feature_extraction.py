"""Reproducible terrain, hydrological proximity, and land-cover feature extraction."""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.features import geometry_mask, rasterize
from rasterio.windows import Window
from shapely import wkb as shapely_wkb
from shapely.geometry.base import BaseGeometry
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.geography import Locality, LocalityFeature, RasterDataset, RiverSegment

FEATURE_PROCESSING_VERSION = "phase1_2_v1"
HAND_PROCESSING_VERSION = "phase1_4_hand_v1"
LOW_ELEVATION_BAND_M = 190.0

WORLDCOVER_CLASS_FEATURES: dict[int, tuple[str, str]] = {
    10: ("landcover_tree_cover_frac", "ESA WorldCover class 10: Tree cover"),
    20: ("landcover_shrubland_frac", "ESA WorldCover class 20: Shrubland"),
    30: ("landcover_grassland_frac", "ESA WorldCover class 30: Grassland"),
    40: ("landcover_cropland_frac", "ESA WorldCover class 40: Cropland"),
    50: ("landcover_builtup_frac", "ESA WorldCover class 50: Built-up"),
    60: ("landcover_bare_sparse_frac", "ESA WorldCover class 60: Bare / sparse vegetation"),
    80: ("landcover_water_frac", "ESA WorldCover class 80: Permanent water bodies"),
    90: ("landcover_wetland_frac", "ESA WorldCover class 90: Herbaceous wetland"),
}


@dataclass(frozen=True)
class ExtractedMetric:
    """Single scalar feature ready for provenance-tracked storage."""

    feature_name: str
    feature_value: float
    unit: str
    validity_status: str
    metadata_json: dict[str, Any]


def compute_nodata_safe_slope_deg(
    elevation: np.ndarray,
    valid_mask: np.ndarray,
    cell_x_m: float,
    cell_y_m: float,
) -> np.ndarray:
    """Compute local slope in degrees while masking out NoData neighbors."""
    elev = np.where(valid_mask, elevation.astype(np.float64), np.nan)
    rows, cols = elev.shape
    dz_dx = np.full((rows, cols), np.nan, dtype=np.float64)
    dz_dy = np.full((rows, cols), np.nan, dtype=np.float64)

    if cols >= 3:
        both_lr = valid_mask[:, :-2] & valid_mask[:, 2:]
        dz_dx[:, 1:-1] = np.where(
            both_lr, (elev[:, 2:] - elev[:, :-2]) / (2.0 * cell_x_m), np.nan
        )
    if cols >= 2:
        # One-sided fallback at edges or adjacent to NoData margins when central pair unavailable.
        right_only = np.isnan(dz_dx[:, :-1]) & valid_mask[:, :-1] & valid_mask[:, 1:]
        dz_dx[:, :-1] = np.where(
            right_only, (elev[:, 1:] - elev[:, :-1]) / cell_x_m, dz_dx[:, :-1]
        )
        left_only = np.isnan(dz_dx[:, 1:]) & valid_mask[:, 1:] & valid_mask[:, :-1]
        dz_dx[:, 1:] = np.where(
            left_only, (elev[:, 1:] - elev[:, :-1]) / cell_x_m, dz_dx[:, 1:]
        )

    if rows >= 3:
        both_tb = valid_mask[:-2, :] & valid_mask[2:, :]
        dz_dy[1:-1, :] = np.where(
            both_tb, (elev[2:, :] - elev[:-2, :]) / (2.0 * cell_y_m), np.nan
        )
    if rows >= 2:
        down_only = np.isnan(dz_dy[:-1, :]) & valid_mask[:-1, :] & valid_mask[1:, :]
        dz_dy[:-1, :] = np.where(
            down_only, (elev[1:, :] - elev[:-1, :]) / cell_y_m, dz_dy[:-1, :]
        )
        up_only = np.isnan(dz_dy[1:, :]) & valid_mask[1:, :] & valid_mask[:-1, :]
        dz_dy[1:, :] = np.where(
            up_only, (elev[1:, :] - elev[:-1, :]) / cell_y_m, dz_dy[1:, :]
        )

    both_grad = valid_mask & np.isfinite(dz_dx) & np.isfinite(dz_dy)
    slope = np.full((rows, cols), np.nan, dtype=np.float64)
    slope[both_grad] = np.degrees(np.arctan(np.hypot(dz_dx[both_grad], dz_dy[both_grad])))
    return slope


def _coverage_status(valid_ratio: float) -> str:
    if valid_ratio <= 0.0:
        return "no_valid_data"
    if valid_ratio < 0.99:
        return "partial_coverage"
    return "valid"


def _read_padded_window(
    ds: rasterio.DatasetReader,
    geom: BaseGeometry,
    pad_pixels: int = 1,
) -> tuple[np.ndarray, np.ndarray, rasterio.Affine] | None:
    minx, miny, maxx, maxy = geom.bounds
    row_top, col_left = ds.index(minx, maxy)
    row_bot, col_right = ds.index(maxx, miny)

    r0 = max(0, min(row_top, row_bot) - pad_pixels)
    r1 = min(ds.height, max(row_top, row_bot) + 1 + pad_pixels)
    c0 = max(0, min(col_left, col_right) - pad_pixels)
    c1 = min(ds.width, max(col_left, col_right) + 1 + pad_pixels)
    if r1 <= r0 or c1 <= c0:
        return None

    win = Window(col_off=c0, row_off=r0, width=c1 - c0, height=r1 - r0)
    data = ds.read(1, window=win)
    win_transform = ds.window_transform(win)
    in_poly = geometry_mask(
        [geom],
        out_shape=data.shape,
        transform=win_transform,
        invert=True,
        all_touched=True,
    )
    return data, in_poly, win_transform


def extract_dem_metrics_from_dataset(
    ds: rasterio.DatasetReader,
    geom: BaseGeometry,
    *,
    low_elevation_threshold_m: float = LOW_ELEVATION_BAND_M,
) -> list[ExtractedMetric]:
    """Compute elevation & slope statistics for one geometry from an open DEM dataset."""
    nodata = ds.nodata
    read_res = _read_padded_window(ds, geom, pad_pixels=1)
    common_meta = {
        "crs": ds.crs.to_string() if ds.crs else None,
        "resolution_m": [float(abs(ds.res[0])), float(abs(ds.res[1]))],
        "nodata_value": float(nodata) if nodata is not None else None,
        "resampling_method": "bilinear (phase 1.1 clip)",
        "aggregation_method": "all_touched_window_pixels",
    }
    if read_res is None:
        return [
            ExtractedMetric(
                "dem_valid_pixel_ratio", 0.0, "ratio", "no_valid_data", common_meta
            )
        ]

    data, in_poly, _ = read_res
    total_poly_pixels = int(np.sum(in_poly))
    if total_poly_pixels == 0:
        return [
            ExtractedMetric(
                "dem_valid_pixel_ratio", 0.0, "ratio", "no_valid_data", common_meta
            )
        ]

    valid_mask = np.isfinite(data)
    if nodata is not None:
        valid_mask = valid_mask & (data != nodata)

    poly_valid = in_poly & valid_mask
    valid_count = int(np.sum(poly_valid))
    valid_ratio = valid_count / total_poly_pixels
    status = _coverage_status(valid_ratio)

    metrics: list[ExtractedMetric] = [
        ExtractedMetric(
            feature_name="dem_valid_pixel_ratio",
            feature_value=round(valid_ratio, 6),
            unit="ratio",
            validity_status=status,
            metadata_json={
                **common_meta,
                "polygon_pixels_total": total_poly_pixels,
                "polygon_pixels_valid": valid_count,
            },
        )
    ]
    if valid_count == 0:
        return metrics

    vals = data[poly_valid].astype(np.float64)
    elev_mean = float(np.mean(vals))
    elev_min = float(np.min(vals))
    elev_max = float(np.max(vals))
    elev_range = elev_max - elev_min
    low_frac = float(np.mean(vals <= low_elevation_threshold_m))

    slope_grid = compute_nodata_safe_slope_deg(
        data, valid_mask, abs(float(ds.res[0])), abs(float(ds.res[1]))
    )
    poly_slopes = slope_grid[poly_valid]
    valid_slopes = poly_slopes[np.isfinite(poly_slopes)]
    slope_mean = float(np.mean(valid_slopes)) if valid_slopes.size > 0 else 0.0

    dem_entries: list[tuple[str, float, str, dict[str, Any]]] = [
        ("elevation_mean_m", elev_mean, "m", {"datum": "EGM2008/WGS84 (Copernicus GLO-30)"}),
        ("elevation_min_m", elev_min, "m", {}),
        ("elevation_max_m", elev_max, "m", {}),
        ("elevation_range_m", elev_range, "m", {}),
        ("slope_mean_deg", slope_mean, "deg", {"method": "nodata_masked_central_difference"}),
        (
            "low_elevation_fraction",
            low_frac,
            "ratio",
            {
                "threshold_m": low_elevation_threshold_m,
                "note": "Physical terrain band <= 190m MSL; NOT a flood-risk prediction.",
            },
        ),
    ]
    for name, val, unit, extra in dem_entries:
        metrics.append(
            ExtractedMetric(
                feature_name=name,
                feature_value=round(val, 4),
                unit=unit,
                validity_status=status,
                metadata_json={**common_meta, **extra},
            )
        )
    return metrics


def extract_worldcover_metrics_from_dataset(
    ds: rasterio.DatasetReader,
    geom: BaseGeometry,
) -> list[ExtractedMetric]:
    """Compute ESA WorldCover land-cover class fractions and coverage for one geometry."""
    nodata = ds.nodata
    read_res = _read_padded_window(ds, geom, pad_pixels=0)
    common_meta = {
        "crs": ds.crs.to_string() if ds.crs else None,
        "resolution_m": [float(abs(ds.res[0])), float(abs(ds.res[1]))],
        "nodata_value": int(nodata) if nodata is not None else 0,
        "resampling_method": "nearest (phase 1.1 clip)",
        "aggregation_method": "all_touched_window_pixels",
    }
    if read_res is None:
        return [
            ExtractedMetric(
                "worldcover_valid_pixel_ratio", 0.0, "ratio", "no_valid_data", common_meta
            )
        ]

    data, in_poly, _ = read_res
    total_poly_pixels = int(np.sum(in_poly))
    if total_poly_pixels == 0:
        return [
            ExtractedMetric(
                "worldcover_valid_pixel_ratio", 0.0, "ratio", "no_valid_data", common_meta
            )
        ]

    nodata_int = int(nodata) if nodata is not None else 0
    poly_vals = data[in_poly]
    valid_vals = poly_vals[poly_vals != nodata_int]
    valid_count = int(valid_vals.size)
    valid_ratio = valid_count / total_poly_pixels
    status = _coverage_status(valid_ratio)

    metrics: list[ExtractedMetric] = [
        ExtractedMetric(
            feature_name="worldcover_valid_pixel_ratio",
            feature_value=round(valid_ratio, 6),
            unit="ratio",
            validity_status=status,
            metadata_json={
                **common_meta,
                "polygon_pixels_total": total_poly_pixels,
                "polygon_pixels_valid": valid_count,
            },
        )
    ]
    if valid_count == 0:
        return metrics

    unique_codes, counts = np.unique(valid_vals, return_counts=True)
    code_counts = {int(c): int(cnt) for c, cnt in zip(unique_codes, counts, strict=True)}
    accounted = 0
    for code, (feat_name, desc) in WORLDCOVER_CLASS_FEATURES.items():
        cnt = code_counts.get(code, 0)
        accounted += cnt
        metrics.append(
            ExtractedMetric(
                feature_name=feat_name,
                feature_value=round(cnt / valid_count, 6),
                unit="ratio",
                validity_status=status,
                metadata_json={**common_meta, "worldcover_class": code, "class_label": desc},
            )
        )

    other_cnt = valid_count - accounted
    if other_cnt > 0:
        metrics.append(
            ExtractedMetric(
                feature_name="landcover_other_valid_frac",
                feature_value=round(other_cnt / valid_count, 6),
                unit="ratio",
                validity_status=status,
                metadata_json={**common_meta, "other_codes": sorted(code_counts.keys())},
            )
        )

    return metrics


def run_locality_feature_extraction(
    session: Session,
    data_dir: Path,
    *,
    processing_version: str = FEATURE_PROCESSING_VERSION,
) -> dict[str, Any]:
    """Extract and persist terrain, river-distance, and WorldCover features for all localities."""
    proc_dir = data_dir / "processed"
    dem_path = proc_dir / "chandrapur_dem_glo30_32644.tif"
    wc_path = proc_dir / "chandrapur_worldcover_2021_32644.tif"
    if not dem_path.exists():
        raise FileNotFoundError(f"Processed DEM raster missing: {dem_path}")
    if not wc_path.exists():
        raise FileNotFoundError(f"Processed WorldCover raster missing: {wc_path}")

    dem_ds_row = session.scalar(
        select(RasterDataset)
        .where(RasterDataset.dataset_kind == "dem_copernicus_glo30")
        .limit(1)
    )
    wc_ds_row = session.scalar(
        select(RasterDataset)
        .where(RasterDataset.dataset_kind == "landcover_esa_worldcover")
        .limit(1)
    )
    river_source_id = session.scalar(
        select(RiverSegment.source_id).where(RiverSegment.river_system.is_not(None)).limit(1)
    )

    localities = session.execute(
        select(Locality.id, func.ST_AsBinary(Locality.geom).label("wkb")).order_by(Locality.id)
    ).all()
    if not localities:
        raise RuntimeError("No locality polygons found in database.")

    # Compute distance to nearest attributed river & mainstem river in PostGIS (EPSG:32644 meters).
    attributed_dist_rows = session.execute(
        select(
            Locality.id,
            func.min(func.ST_Distance(Locality.geom, RiverSegment.geom)).label("min_dist"),
        )
        .select_from(Locality)
        .join(RiverSegment, RiverSegment.river_system.is_not(None))
        .group_by(Locality.id)
    ).all()
    dist_classified_map = {int(r.id): float(r.min_dist) for r in attributed_dist_rows}

    mainstem_dist_rows = session.execute(
        select(
            Locality.id,
            func.min(func.ST_Distance(Locality.geom, RiverSegment.geom)).label("min_dist"),
        )
        .select_from(Locality)
        .join(RiverSegment, RiverSegment.river_role == "mainstem")
        .group_by(Locality.id)
    ).all()
    dist_mainstem_map = {int(r.id): float(r.min_dist) for r in mainstem_dist_rows}

    # Replace any existing rows for this specific processing_version cleanly (reproducible batch).
    session.execute(
        delete(LocalityFeature).where(LocalityFeature.processing_version == processing_version)
    )

    now = datetime.now(UTC)
    feature_rows: list[LocalityFeature] = []
    dem_valid_count = 0
    dem_partial_count = 0
    wc_valid_count = 0
    wc_partial_count = 0

    with rasterio.open(dem_path) as dem_ds, rasterio.open(wc_path) as wc_ds:
        for loc_row in localities:
            loc_id = int(loc_row.id)
            geom = shapely_wkb.loads(bytes(loc_row.wkb))

            dem_metrics = extract_dem_metrics_from_dataset(dem_ds, geom)
            dem_ratio_metric = next(
                m for m in dem_metrics if m.feature_name == "dem_valid_pixel_ratio"
            )
            if dem_ratio_metric.validity_status == "valid":
                dem_valid_count += 1
            elif dem_ratio_metric.validity_status == "partial_coverage":
                dem_partial_count += 1

            for m in dem_metrics:
                feature_rows.append(
                    LocalityFeature(
                        locality_id=loc_id,
                        feature_name=m.feature_name,
                        feature_value=m.feature_value,
                        unit=m.unit,
                        source_dataset="Copernicus DEM GLO-30 (clipped EPSG:32644)",
                        source_id=dem_ds_row.source_id if dem_ds_row else None,
                        processing_timestamp=now,
                        processing_version=processing_version,
                        validity_status=m.validity_status,
                        metadata_json=m.metadata_json,
                    )
                )

            wc_metrics = extract_worldcover_metrics_from_dataset(wc_ds, geom)
            wc_ratio_metric = next(
                m for m in wc_metrics if m.feature_name == "worldcover_valid_pixel_ratio"
            )
            if wc_ratio_metric.validity_status == "valid":
                wc_valid_count += 1
            elif wc_ratio_metric.validity_status == "partial_coverage":
                wc_partial_count += 1

            for m in wc_metrics:
                feature_rows.append(
                    LocalityFeature(
                        locality_id=loc_id,
                        feature_name=m.feature_name,
                        feature_value=m.feature_value,
                        unit=m.unit,
                        source_dataset="ESA WorldCover v200 2021 (clipped EPSG:32644)",
                        source_id=wc_ds_row.source_id if wc_ds_row else None,
                        processing_timestamp=now,
                        processing_version=processing_version,
                        validity_status=m.validity_status,
                        metadata_json=m.metadata_json,
                    )
                )

            if loc_id in dist_classified_map:
                feature_rows.append(
                    LocalityFeature(
                        locality_id=loc_id,
                        feature_name="dist_nearest_classified_river_m",
                        feature_value=round(dist_classified_map[loc_id], 2),
                        unit="m",
                        source_dataset="HydroRIVERS v1.0 (Wardha/Wainganga/Pranhita attributed)",
                        source_id=river_source_id,
                        processing_timestamp=now,
                        processing_version=processing_version,
                        validity_status="valid",
                        metadata_json={
                            "crs": "EPSG:32644",
                            "note": (
                                "Planar distance to nearest attributed river segment; "
                                "NOT a complete flood-risk measure."
                            ),
                        },
                    )
                )
            if loc_id in dist_mainstem_map:
                feature_rows.append(
                    LocalityFeature(
                        locality_id=loc_id,
                        feature_name="dist_nearest_mainstem_river_m",
                        feature_value=round(dist_mainstem_map[loc_id], 2),
                        unit="m",
                        source_dataset="HydroRIVERS v1.0 (CWC-anchored mainstem segments)",
                        source_id=river_source_id,
                        processing_timestamp=now,
                        processing_version=processing_version,
                        validity_status="valid",
                        metadata_json={
                            "crs": "EPSG:32644",
                            "note": "Planar distance to Wardha/Wainganga/Pranhita mainstem.",
                        },
                    )
                )

    session.bulk_save_objects(feature_rows)
    session.commit()

    return {
        "processing_version": processing_version,
        "localities_processed": len(localities),
        "feature_rows_written": len(feature_rows),
        "dem_full_coverage": dem_valid_count,
        "dem_partial_coverage": dem_partial_count,
        "worldcover_full_coverage": wc_valid_count,
        "worldcover_partial_coverage": wc_partial_count,
    }


def run_chandrapur_hand_extraction(
    session: Session,
    data_dir: Path,
    *,
    processing_version: str = HAND_PROCESSING_VERSION,
    write_raster: bool = True,
) -> dict[str, Any]:
    """Compute D8 HAND across Chandrapur via Rust kernel and persist per-locality stats."""
    from app.modules.geography.raster_utils import compute_hand

    proc_dir = data_dir / "processed"
    dem_path = proc_dir / "chandrapur_dem_glo30_32644.tif"
    if not dem_path.exists():
        raise FileNotFoundError(f"Processed DEM raster missing: {dem_path}")

    dem_ds_row = session.scalar(
        select(RasterDataset)
        .where(RasterDataset.dataset_kind == "dem_copernicus_glo30")
        .limit(1)
    )
    river_rows = session.execute(
        select(func.ST_AsBinary(RiverSegment.geom).label("wkb")).where(
            RiverSegment.river_system.is_not(None)
        )
    ).all()
    if not river_rows:
        raise RuntimeError("No attributed river segments found for HAND drainage mask.")

    localities = session.execute(
        select(Locality.id, func.ST_AsBinary(Locality.geom).label("wkb")).order_by(Locality.id)
    ).all()
    if not localities:
        raise RuntimeError("No locality polygons found in database.")

    river_geoms = [shapely_wkb.loads(bytes(r.wkb)) for r in river_rows]

    t_start = time.perf_counter()
    with rasterio.open(dem_path) as dem_ds:
        dem = dem_ds.read(1).astype(np.float32)
        nodata = float(dem_ds.nodata) if dem_ds.nodata is not None else -9999.0
        transform = dem_ds.transform
        profile = dem_ds.profile.copy()

        river_mask = rasterize(
            [(g, 1) for g in river_geoms],
            out_shape=dem.shape,
            transform=transform,
            fill=0,
            all_touched=True,
            dtype=np.uint8,
        )

        hand_arr, backend = compute_hand(dem, river_mask=river_mask, d8_neighbors=8, nodata=nodata)
        hand_compute_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

        if write_raster:
            out_tif = proc_dir / "chandrapur_hand_32644.tif"
            profile.update(dtype="float32", count=1, nodata=nodata, compress="deflate")
            with rasterio.open(out_tif, "w", **profile) as dst:
                dst.write(hand_arr, 1)

        # Extract per-locality HAND stats via zonal window masking cleanly handling overlaps.
        now = datetime.now(UTC)
        session.execute(
            delete(LocalityFeature).where(LocalityFeature.processing_version == processing_version)
        )
        rows_to_insert: list[LocalityFeature] = []
        valid_localities = 0
        height, width = hand_arr.shape

        for loc_row in localities:
            loc_id = int(loc_row.id)
            geom = shapely_wkb.loads(bytes(loc_row.wkb))
            bounds = geom.bounds
            win = dem_ds.window(*bounds).round_offsets().round_lengths()
            col_off = max(0, int(win.col_off))
            row_off = max(0, int(win.row_off))
            col_end = min(width, int(win.col_off + win.width))
            row_end = min(height, int(win.row_off + win.height))
            if col_end <= col_off or row_end <= row_off:
                continue

            sub_win = Window(col_off, row_off, col_end - col_off, row_end - row_off)
            sub_transform = dem_ds.window_transform(sub_win)
            in_poly = ~geometry_mask(
                [geom],
                out_shape=(row_end - row_off, col_end - col_off),
                transform=sub_transform,
                all_touched=True,
            )
            sub_hand = hand_arr[row_off:row_end, col_off:col_end]
            poly_vals = sub_hand[in_poly]
            valid_vals = poly_vals[np.isfinite(poly_vals) & (poly_vals != nodata)]
            if valid_vals.size == 0:
                continue

            valid_localities += 1
            ratio = float(valid_vals.size / max(1, int(np.sum(in_poly))))
            status = _coverage_status(ratio)
            meta = {
                "crs": "EPSG:32644",
                "engine": backend,
                "d8_neighbors": 8,
                "drainage_segments": len(river_geoms),
                "polygon_pixels_valid": int(valid_vals.size),
                "note": (
                    "Height Above Nearest Drainage (D8 flow paths to attributed HydroRIVERS); "
                    "physical terrain indicator only, NOT an event flood prediction."
                ),
            }
            entries = [
                ("hand_mean_m", float(np.mean(valid_vals)), "m"),
                ("hand_min_m", float(np.min(valid_vals)), "m"),
                ("hand_max_m", float(np.max(valid_vals)), "m"),
                ("hand_le_2m_frac", float(np.mean(valid_vals <= 2.0)), "ratio"),
                ("hand_le_5m_frac", float(np.mean(valid_vals <= 5.0)), "ratio"),
            ]
            for feat_name, val, unit in entries:
                rows_to_insert.append(
                    LocalityFeature(
                        locality_id=loc_id,
                        feature_name=feat_name,
                        feature_value=round(val, 4),
                        unit=unit,
                        source_dataset="Copernicus DEM GLO-30 + HydroRIVERS v1.0 (Rust D8 HAND)",
                        source_id=dem_ds_row.source_id if dem_ds_row else None,
                        processing_timestamp=now,
                        processing_version=processing_version,
                        validity_status=status,
                        metadata_json=meta,
                    )
                )

    session.bulk_save_objects(rows_to_insert)
    session.commit()
    return {
        "processing_version": processing_version,
        "engine": backend,
        "hand_compute_ms": hand_compute_ms,
        "dem_shape": [int(height), int(width)],
        "localities_with_hand": valid_localities,
        "feature_rows_written": len(rows_to_insert),
    }
