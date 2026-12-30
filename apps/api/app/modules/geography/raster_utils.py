"""Terrain (Copernicus DEM) and land cover (ESA WorldCover) raster processing helpers."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.enums import Resampling
from rasterio.mask import mask
from rasterio.merge import merge
from rasterio.vrt import WarpedVRT
from rasterio.warp import calculate_default_transform, reproject
from shapely.geometry import box, mapping
from shapely.geometry.base import BaseGeometry

from app.modules.geography.geometry_utils import reproject_geometry


@dataclass(frozen=True)
class RasterMetadata:
    """Extracted metadata for a raw or processed GeoTIFF."""

    source_crs: str
    target_crs: str
    resolution_m: float
    nodata_value: float | None
    width: int
    height: int
    bounds_4326: dict[str, float]
    footprint_32644: BaseGeometry


def copernicus_glo30_tile_names(minx: float, miny: float, maxx: float, maxy: float) -> list[str]:
    """Return 1x1 degree Copernicus DEM GLO-30 tile keys intersecting an EPSG:4326 bbox."""
    tiles: list[str] = []
    lat_start = math.floor(miny)
    lat_end = math.floor(maxy)
    lon_start = math.floor(minx)
    lon_end = math.floor(maxx)
    for lat in range(lat_start, lat_end + 1):
        ns = f"N{lat:02d}" if lat >= 0 else f"S{abs(lat):02d}"
        for lon in range(lon_start, lon_end + 1):
            ew = f"E{lon:03d}" if lon >= 0 else f"W{abs(lon):03d}"
            tiles.append(f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM")
    return tiles


def worldcover_tile_names(minx: float, miny: float, maxx: float, maxy: float) -> list[str]:
    """Return 3x3 degree ESA WorldCover tile IDs intersecting an EPSG:4326 bbox."""
    tiles: list[str] = []
    lat_start = math.floor(miny / 3.0) * 3
    lat_end = math.floor(maxy / 3.0) * 3
    lon_start = math.floor(minx / 3.0) * 3
    lon_end = math.floor(maxx / 3.0) * 3
    for lat in range(lat_start, lat_end + 1, 3):
        ns = f"N{lat:02d}" if lat >= 0 else f"S{abs(lat):02d}"
        for lon in range(lon_start, lon_end + 1, 3):
            ew = f"E{lon:03d}" if lon >= 0 else f"W{abs(lon):03d}"
            tiles.append(f"{ns}{ew}")
    return tiles


def inspect_geotiff(
    path: Path, nominal_resolution_m: float, target_crs: str = "EPSG:32644"
) -> RasterMetadata:
    """Read CRS, NoData, bounds, and reprojected footprint from a GeoTIFF."""
    with rasterio.open(path) as src:
        src_crs = src.crs.to_string() if src.crs else "EPSG:4326"
        left, bottom, right, top = src.bounds
        geom_src = box(left, bottom, right, top)

        if CRS.from_user_input(src_crs) != CRS.from_user_input("EPSG:4326"):
            t4326 = Transformer.from_crs(src_crs, "EPSG:4326", always_xy=True)
            geom_4326 = reproject_geometry(geom_src, t4326)
        else:
            geom_4326 = geom_src

        if CRS.from_user_input(src_crs) != CRS.from_user_input(target_crs):
            t_dst = Transformer.from_crs(src_crs, target_crs, always_xy=True)
            geom_dst = reproject_geometry(geom_src, t_dst)
        else:
            geom_dst = geom_src

        b4326 = geom_4326.bounds
        return RasterMetadata(
            source_crs=src_crs,
            target_crs=target_crs,
            resolution_m=nominal_resolution_m,
            nodata_value=float(src.nodata) if src.nodata is not None else None,
            width=src.width,
            height=src.height,
            bounds_4326={
                "minx": round(b4326[0], 6),
                "miny": round(b4326[1], 6),
                "maxx": round(b4326[2], 6),
                "maxy": round(b4326[3], 6),
            },
            footprint_32644=geom_dst,
        )


def clip_and_reproject_rasters(
    raw_paths: list[Path],
    out_path: Path,
    clip_geom_4326: BaseGeometry,
    *,
    target_crs: str = "EPSG:32644",
    target_resolution_m: float,
    resampling: Resampling,
    target_nodata: float,
    dtype: str,
) -> RasterMetadata:
    """Merge/clip raw GeoTIFFs to the Chandrapur boundary and reproject to EPSG:32644."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    buffered_4326 = clip_geom_4326.buffer(0.05)

    # Clip each source tile to the buffered Chandrapur AOI before merging/warping.
    clipped_datasets: list[Any] = []
    memfiles: list[rasterio.MemoryFile] = []
    try:
        for raw_path in raw_paths:
            with rasterio.open(raw_path) as src:
                tile_box = box(*src.bounds)
                if not tile_box.intersects(buffered_4326):
                    continue
                clipped, clipped_transform = mask(
                    src,
                    [mapping(buffered_4326)],
                    crop=True,
                    nodata=src.nodata if src.nodata is not None else target_nodata,
                )
                profile = src.profile.copy()
                profile.update(
                    height=clipped.shape[1],
                    width=clipped.shape[2],
                    transform=clipped_transform,
                    nodata=src.nodata if src.nodata is not None else target_nodata,
                )
                mem = rasterio.MemoryFile()
                memfiles.append(mem)
                ds = mem.open(**profile)
                ds.write(clipped)
                clipped_datasets.append(ds)

        if not clipped_datasets:
            raise ValueError("No input raster tiles intersected the target geometry")

        merged, merged_transform = merge(clipped_datasets)
        src_crs = clipped_datasets[0].crs
        src_nodata = clipped_datasets[0].nodata

        # Compute exact clipped bounds in EPSG:32644.
        t_dst = Transformer.from_crs("EPSG:4326", target_crs, always_xy=True)
        clip_geom_dst = reproject_geometry(clip_geom_4326, t_dst)

        dst_crs = CRS.from_user_input(target_crs)
        dst_transform, dst_width, dst_height = calculate_default_transform(
            src_crs,
            dst_crs,
            merged.shape[2],
            merged.shape[1],
            left=merged_transform.c,
            bottom=merged_transform.f + merged_transform.e * merged.shape[1],
            right=merged_transform.c + merged_transform.a * merged.shape[2],
            top=merged_transform.f,
            resolution=(target_resolution_m, target_resolution_m),
        )

        # Reproject into an in-memory destination dataset, then mask tightly to district polygon.
        dst_profile = {
            "driver": "GTiff",
            "height": dst_height,
            "width": dst_width,
            "count": merged.shape[0],
            "dtype": dtype,
            "crs": dst_crs,
            "transform": dst_transform,
            "nodata": target_nodata,
            "compress": "lzw",
            "tiled": True,
        }
        dst_arr = np.full((merged.shape[0], dst_height, dst_width), target_nodata, dtype=dtype)
        for band_idx in range(merged.shape[0]):
            reproject(
                source=merged[band_idx],
                destination=dst_arr[band_idx],
                src_transform=merged_transform,
                src_crs=src_crs,
                src_nodata=src_nodata,
                dst_transform=dst_transform,
                dst_crs=dst_crs,
                dst_nodata=target_nodata,
                resampling=resampling,
            )

        with rasterio.MemoryFile() as dst_mem:
            with dst_mem.open(**dst_profile) as dst_ds:
                dst_ds.write(dst_arr)
                final_arr, final_transform = mask(
                    dst_ds,
                    [mapping(clip_geom_dst)],
                    crop=True,
                    nodata=target_nodata,
                )

        final_profile = dst_profile.copy()
        final_profile.update(
            height=final_arr.shape[1],
            width=final_arr.shape[2],
            transform=final_transform,
        )
        with rasterio.open(out_path, "w", **final_profile) as out_ds:
            out_ds.write(final_arr)

        # Validate bounds via WarpedVRT sanity check on final output.
        with rasterio.open(out_path) as check_ds, WarpedVRT(check_ds, crs="EPSG:4326") as vrt:
            b4326 = vrt.bounds
            footprint_dst = box(*check_ds.bounds)
            return RasterMetadata(
                source_crs=src_crs.to_string(),
                target_crs=target_crs,
                resolution_m=target_resolution_m,
                nodata_value=target_nodata,
                width=check_ds.width,
                height=check_ds.height,
                bounds_4326={
                    "minx": round(b4326[0], 6),
                    "miny": round(b4326[1], 6),
                    "maxx": round(b4326[2], 6),
                    "maxy": round(b4326[3], 6),
                },
                footprint_32644=footprint_dst,
            )
    finally:
        for ds in clipped_datasets:
            ds.close()
        for mem in memfiles:
            mem.close()


def compute_hand_reference(
    dem: np.ndarray,
    river_mask: np.ndarray | None = None,
    *,
    d8_neighbors: int = 8,
    nodata: float = -9999.0,
) -> np.ndarray:
    """Pure-Python D8/D4 Height Above Nearest Drainage (HAND) reference implementation."""
    if dem.ndim != 2 or dem.size == 0:
        raise ValueError("DEM must be a non-empty 2D array")
    height, width = dem.shape
    dem_f32 = np.asarray(dem, dtype=np.float32)

    if river_mask is not None and river_mask.shape != (height, width):
        raise ValueError("river_mask shape must match DEM shape")

    offsets = (
        [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0)]
        if d8_neighbors == 4
        else [
            (-1, -1, math.sqrt(2.0)),
            (-1, 0, 1.0),
            (-1, 1, math.sqrt(2.0)),
            (0, -1, 1.0),
            (0, 1, 1.0),
            (1, -1, math.sqrt(2.0)),
            (1, 0, 1.0),
            (1, 1, math.sqrt(2.0)),
        ]
    )

    valid = np.isfinite(dem_f32) & (dem_f32 != nodata)
    is_river = np.zeros((height, width), dtype=bool)
    if river_mask is not None:
        is_river = (river_mask != 0) & valid

    downstream: list[list[tuple[int, int] | None]] = [[None] * width for _ in range(height)]
    bfs_queue: deque[tuple[int, int]] = deque()

    for r in range(height):
        for c in range(width):
            if not valid[r, c] or is_river[r, c]:
                if is_river[r, c]:
                    bfs_queue.append((r, c))
                continue
            elev = float(dem_f32[r, c])
            best_slope = 0.0
            best_nb: tuple[int, int] | None = None
            for dr, dc, dist in offsets:
                nr, nc = r + dr, c + dc
                if 0 <= nr < height and 0 <= nc < width and valid[nr, nc]:
                    drop = elev - float(dem_f32[nr, nc])
                    if drop > 0.0:
                        slope = drop / dist
                        if slope > best_slope:
                            best_slope = slope
                            best_nb = (nr, nc)
            downstream[r][c] = best_nb
            if best_nb is not None:
                bfs_queue.append((r, c))

    while bfs_queue:
        cr, cc = bfs_queue.popleft()
        celev = float(dem_f32[cr, cc])
        for dr, dc, _ in offsets:
            nr, nc = cr + dr, cc + dc
            if (
                0 <= nr < height
                and 0 <= nc < width
                and valid[nr, nc]
                and not is_river[nr, nc]
                and downstream[nr][nc] is None
                and float(dem_f32[nr, nc]) == celev
            ):
                downstream[nr][nc] = (cr, cc)
                bfs_queue.append((nr, nc))

    drain_elev = np.full((height, width), np.nan, dtype=np.float32)
    total = height * width
    for r in range(height):
        for c in range(width):
            if not valid[r, c] or not np.isnan(drain_elev[r, c]):
                continue
            path: list[tuple[int, int]] = []
            cr, cc = r, c
            while True:
                if not np.isnan(drain_elev[cr, cc]):
                    sink = float(drain_elev[cr, cc])
                    break
                path.append((cr, cc))
                nxt = downstream[cr][cc]
                if nxt is None or len(path) > total:
                    sink = float(dem_f32[cr, cc])
                    break
                cr, cc = nxt
            for pr, pc in path:
                drain_elev[pr, pc] = sink

    out = np.full((height, width), nodata, dtype=np.float32)
    out[valid] = np.maximum(0.0, dem_f32[valid] - drain_elev[valid])
    return out


def compute_hand(
    dem: np.ndarray,
    river_mask: np.ndarray | None = None,
    *,
    d8_neighbors: int = 8,
    nodata: float = -9999.0,
) -> tuple[np.ndarray, str]:
    """Compute D8/D4 HAND using the Rust PyO3 kernel when built, falling back to Python."""
    dem_f32 = np.ascontiguousarray(dem, dtype=np.float32)
    try:
        import sentinelai_hand_kernel as hand_kernel

        cfg = hand_kernel.PyHandConfig(d8_neighbors=d8_neighbors, nodata=nodata)
        if river_mask is not None:
            mask_u8 = np.ascontiguousarray(river_mask, dtype=np.uint8)
            return hand_kernel.py_compute_hand_with_mask(dem_f32, mask_u8, cfg), "rust"
        return hand_kernel.py_compute_hand_array(dem_f32, None, cfg), "rust"
    except ImportError:
        return (
            compute_hand_reference(
                dem_f32, river_mask=river_mask, d8_neighbors=d8_neighbors, nodata=nodata
            ),
            "python",
        )
