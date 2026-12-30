"""Geometry validation, explicit repair, CRS reprojection, and file checksum utilities."""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
import shapely
from pyproj import CRS, Transformer
from shapely.geometry import (
    GeometryCollection,
    LineString,
    MultiLineString,
    MultiPolygon,
    Point,
    Polygon,
)
from shapely.geometry.base import BaseGeometry
from shapely.validation import explain_validity, make_valid

ExpectedGeometryKind = Literal["polygon", "line", "point"]


class GeometryValidationError(ValueError):
    """Raised when an input geometry is empty, wrong type, or irreparably invalid."""


@dataclass(frozen=True)
class ValidatedGeometry:
    """Result of geometry validation, optional documented repair, and reprojection."""

    geometry: BaseGeometry
    is_repaired: bool
    repair_note: str | None


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 hex digest with 'sha256:' prefix for provenance records."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


def _coerce_geometry_family(
    geom: BaseGeometry, expected_kind: ExpectedGeometryKind
) -> BaseGeometry:
    if expected_kind == "polygon":
        if isinstance(geom, Polygon):
            return MultiPolygon([geom])
        if isinstance(geom, MultiPolygon):
            return geom
        if isinstance(geom, GeometryCollection):
            polys: list[Polygon] = []
            for part in geom.geoms:
                if isinstance(part, Polygon) and not part.is_empty:
                    polys.append(part)
                elif isinstance(part, MultiPolygon):
                    polys.extend(p for p in part.geoms if not p.is_empty)
            if polys:
                return MultiPolygon(polys)
        raise GeometryValidationError(f"Expected polygon geometry, got {geom.geom_type}")

    if expected_kind == "line":
        if isinstance(geom, LineString):
            return MultiLineString([geom])
        if isinstance(geom, MultiLineString):
            return geom
        if isinstance(geom, GeometryCollection):
            lines: list[LineString] = []
            for part in geom.geoms:
                if isinstance(part, LineString) and not part.is_empty:
                    lines.append(part)
                elif isinstance(part, MultiLineString):
                    lines.extend(line for line in part.geoms if not line.is_empty)
            if lines:
                return MultiLineString(lines)
        raise GeometryValidationError(f"Expected line geometry, got {geom.geom_type}")

    if isinstance(geom, Point):
        return geom
    raise GeometryValidationError(f"Expected point geometry, got {geom.geom_type}")


def reproject_geometry(geom: BaseGeometry, transformer: Transformer) -> BaseGeometry:
    """Reproject a Shapely geometry using Shapely 2.x coordinate transformation."""

    def _transform_coords(coords: np.ndarray) -> np.ndarray:
        if coords.size == 0:
            return coords
        xs, ys = transformer.transform(coords[:, 0], coords[:, 1])
        if coords.shape[1] > 2:
            return np.column_stack([xs, ys, coords[:, 2:]])
        return np.column_stack([xs, ys])

    return shapely.transform(geom, _transform_coords, include_z=geom.has_z)


def validate_and_reproject_geometry(
    geom: BaseGeometry | None,
    source_crs: str,
    target_crs: str = "EPSG:32644",
    expected_kind: ExpectedGeometryKind = "polygon",
) -> ValidatedGeometry:
    """Validate geometry, attempt documented make_valid repair if invalid, and reproject."""
    if geom is None or geom.is_empty:
        raise GeometryValidationError("Geometry is missing or empty")

    minx, miny, maxx, maxy = geom.bounds
    if not all(math.isfinite(v) for v in (minx, miny, maxx, maxy)):
        raise GeometryValidationError("Geometry contains non-finite coordinates")

    is_repaired = False
    repair_note: str | None = None
    working = geom

    if not working.is_valid:
        reason = explain_validity(working)
        repaired = make_valid(working)
        if repaired is None or repaired.is_empty or not repaired.is_valid:
            raise GeometryValidationError(f"Irreparable invalid geometry: {reason}")
        repaired_typed = _coerce_geometry_family(repaired, expected_kind)
        if expected_kind == "polygon":
            orig_area = abs(working.area)
            new_area = repaired_typed.area
            if new_area <= 0:
                raise GeometryValidationError(f"Repaired polygon has zero area: {reason}")
            if orig_area > 0 and abs(new_area - orig_area) / orig_area > 0.05:
                raise GeometryValidationError(
                    f"Geometry repair altered area by >5% ({reason}); rejecting"
                )
        working = repaired_typed
        is_repaired = True
        repair_note = f"shapely.make_valid applied ({reason})"
    else:
        working = _coerce_geometry_family(working, expected_kind)

    src = CRS.from_user_input(source_crs)
    dst = CRS.from_user_input(target_crs)
    if src != dst:
        transformer = Transformer.from_crs(src, dst, always_xy=True)
        working = reproject_geometry(working, transformer)
        working = _coerce_geometry_family(working, expected_kind)

    tminx, tminy, tmaxx, tminy2 = working.bounds
    if not all(math.isfinite(v) for v in (tminx, tminy, tmaxx, tminy2)):
        raise GeometryValidationError("Transformed geometry contains non-finite coordinates")
    if working.is_empty or not working.is_valid:
        raise GeometryValidationError("Transformed geometry failed validity check")

    return ValidatedGeometry(geometry=working, is_repaired=is_repaired, repair_note=repair_note)
