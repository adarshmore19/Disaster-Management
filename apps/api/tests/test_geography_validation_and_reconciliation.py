"""Unit tests for geometry validation, CRS transform, reconciliation, and bbox parsing."""

from __future__ import annotations

import pytest
from fastapi import HTTPException
from shapely.geometry import LineString, MultiPolygon, Point, Polygon

from app.modules.geography.geometry_utils import (
    GeometryValidationError,
    validate_and_reproject_geometry,
)
from app.modules.geography.queries import parse_bbox
from app.modules.geography.raster_utils import (
    copernicus_glo30_tile_names,
    worldcover_tile_names,
)
from app.modules.geography.reconciliation import (
    LgdVillageRecord,
    SourceVillageRecord,
    reconcile_villages,
)


def test_reproject_valid_chandrapur_polygon_to_utm44n() -> None:
    poly = Polygon([(79.25, 19.95), (79.35, 19.95), (79.35, 20.05), (79.25, 20.05), (79.25, 19.95)])
    res = validate_and_reproject_geometry(
        poly, source_crs="EPSG:4326", target_crs="EPSG:32644", expected_kind="polygon"
    )
    assert res.is_repaired is False
    assert isinstance(res.geometry, MultiPolygon)
    assert res.geometry.is_valid
    minx, miny, maxx, maxy = res.geometry.bounds
    assert 300_000 < minx < maxx < 400_000
    assert 2_200_000 < miny < maxy < 2_250_000


def test_invalid_bowtie_polygon_is_repaired_and_documented() -> None:
    # Self-intersecting bowtie polygon
    bowtie = Polygon([(79.0, 20.0), (79.02, 20.02), (79.02, 20.0), (79.0, 20.02), (79.0, 20.0)])
    assert not bowtie.is_valid
    res = validate_and_reproject_geometry(
        bowtie, source_crs="EPSG:4326", target_crs="EPSG:32644", expected_kind="polygon"
    )
    assert res.is_repaired is True
    assert res.repair_note is not None
    assert "make_valid" in res.repair_note
    assert res.geometry.is_valid


def test_empty_and_wrong_kind_geometries_are_rejected() -> None:
    with pytest.raises(GeometryValidationError):
        validate_and_reproject_geometry(Polygon(), source_crs="EPSG:4326")

    with pytest.raises(GeometryValidationError):
        validate_and_reproject_geometry(
            Point(79.3, 20.0), source_crs="EPSG:4326", expected_kind="polygon"
        )

    with pytest.raises(GeometryValidationError):
        validate_and_reproject_geometry(
            LineString([(79.3, 20.0), (79.4, 20.1)]),
            source_crs="EPSG:4326",
            expected_kind="polygon",
        )


def test_reconciliation_handles_exact_unmatched_and_ambiguous_without_silent_merge() -> None:
    dm_rows = [
        SourceVillageRecord("dm-1", "Karwa", "541297", "4071", "Chandrapur"),
        SourceVillageRecord("dm-2", "Rampur", None, "4071", "Chandrapur"),
        SourceVillageRecord("dm-3", "Rampur", None, "4071", "Chandrapur"),
        SourceVillageRecord("dm-4", "Forest Block", None, "4071", "Chandrapur"),
    ]
    lgd_rows = [
        LgdVillageRecord("100001", "Karwa", "541297", "Chandrapur"),
        LgdVillageRecord("100002", "Rampur", "541999", "Chandrapur"),
        LgdVillageRecord("100003", "New Village", "542000", "Mul"),
    ]

    outcomes, report = reconcile_villages(dm_rows, lgd_rows=lgd_rows)
    assert report.lgd_reference_status == "RECONCILED_WITH_LOCAL_LGD_EXPORT"
    assert outcomes["dm-1"].reconciliation_status == "matched_lgd"
    assert outcomes["dm-1"].lgd_code == "100001"
    # Both Rampur rows in same taluka must be flagged ambiguous, never auto-merged.
    assert outcomes["dm-2"].reconciliation_status == "ambiguous_name"
    assert outcomes["dm-2"].is_duplicate_name_in_taluka is True
    assert outcomes["dm-3"].reconciliation_status == "ambiguous_name"
    assert outcomes["dm-4"].reconciliation_status == "unmatched_datameet"
    assert len(report.unmatched_lgd_records) == 2


def test_bbox_validation_and_raster_tile_selection() -> None:
    assert parse_bbox("78.8,19.4,80.0,20.8") == (78.8, 19.4, 80.0, 20.8)
    with pytest.raises(HTTPException):
        parse_bbox("80.0,19.4,78.8,20.8")
    with pytest.raises(HTTPException):
        parse_bbox("invalid")

    dem_tiles = copernicus_glo30_tile_names(78.8, 19.4, 80.0, 20.8)
    assert "Copernicus_DSM_COG_10_N19_00_E079_00_DEM" in dem_tiles
    assert "Copernicus_DSM_COG_10_N20_00_E079_00_DEM" in dem_tiles
    assert worldcover_tile_names(78.8, 19.4, 80.0, 20.8) == ["N18E078"]

