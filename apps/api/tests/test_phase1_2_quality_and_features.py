"""Unit tests for Phase 1.2 LGD CSV parsing, matching, river DAG, and raster features."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Polygon

from app.modules.geography.feature_extraction import (
    compute_nodata_safe_slope_deg,
    extract_dem_metrics_from_dataset,
    extract_worldcover_metrics_from_dataset,
)
from app.modules.geography.reconciliation import (
    LgdCsvValidationError,
    LgdVillageRecord,
    SourceVillageRecord,
    parse_lgd_csv,
    reconcile_villages,
)
from app.modules.geography.river_attribution import RiverNode, attribute_river_network


def test_parse_lgd_csv_validates_schema_and_aliases() -> None:
    valid_csv = (
        "District Name (In English),Sub-District Name (In English),"
        "Village Code,Village Name (In English),Census 2011 Code\n"
        "Chandrapur,Ballarpur,541200,Bamni,541500\n"
        "Chandrapur,Korchi,541201,Karwa,\n"
    )
    rows, checksum, warnings = parse_lgd_csv(valid_csv, expected_district="Chandrapur")
    assert len(rows) == 2
    assert len(checksum) == 64
    assert warnings == []
    assert rows[0].lgd_code == "541200"
    assert rows[0].census_2011_code == "541500"
    assert rows[1].census_2011_code is None


def test_parse_lgd_csv_rejects_missing_columns_and_wrong_district() -> None:
    with pytest.raises(LgdCsvValidationError, match="missing required columns"):
        parse_lgd_csv("census_code,subdistrict\n541500,Ballarpur\n")

    with pytest.raises(LgdCsvValidationError, match="outside expected district"):
        parse_lgd_csv(
            "district_name,lgd_code,village_name\nNagpur,100001,Kamptee\n",
            expected_district="Chandrapur",
        )


def test_reconcile_exact_probable_ambiguous_and_unmatched_categories() -> None:
    dm_rows = [
        SourceVillageRecord("dm-1", "Karwa", "541297", "4071", "Chandrapur"),
        SourceVillageRecord("dm-2", "Ghugus (CT)", None, "4071", "Chandrapur"),
        SourceVillageRecord("dm-3", "Rampur", None, "4071", "Chandrapur"),
        SourceVillageRecord("dm-4", "Rampur", None, "4071", "Chandrapur"),
        SourceVillageRecord("dm-5", "[Unnamed polygon 27509001]", None, "4071", "Chandrapur"),
    ]
    lgd_rows = [
        LgdVillageRecord("100001", "Karwa", "541297", "Chandrapur"),
        LgdVillageRecord("100002", "Ghugus", None, "Chandrapur"),
        LgdVillageRecord("100003", "Rampur", None, "Chandrapur"),
    ]

    outcomes, report = reconcile_villages(dm_rows, lgd_rows=lgd_rows)
    assert outcomes["dm-1"].match_category == "exact"
    assert outcomes["dm-1"].lgd_code == "100001"
    # Stripped suffix "(CT)" -> probable match, LGD not silently forced before confirmation.
    assert outcomes["dm-2"].match_category == "probable"
    assert outcomes["dm-2"].matching_rule == "probable_stripped_suffix_in_taluka"
    assert outcomes["dm-2"].lgd_code is None
    assert outcomes["dm-2"].candidates[0].lgd_code == "100002"
    # Duplicate Rampur in same taluka -> ambiguous, never merged.
    assert outcomes["dm-3"].match_category == "ambiguous"
    assert outcomes["dm-4"].match_category == "ambiguous"
    assert outcomes["dm-5"].match_category == "unmatched"
    assert outcomes["dm-5"].matching_rule == "unnamed_polygon"
    assert report.exact_matches_count == 1
    assert report.probable_matches_count == 1
    assert report.ambiguous_matches_count == 2
    assert report.unmatched_datameet_count == 1


def test_river_attribution_dag_leaves_tributaries_unnamed_and_disconnected_unclassified() -> None:
    nodes = [
        # Wardha upstream -> anchor W1 -> W2 -> confluence P1 -> outlet P2
        RiverNode("W0", "W1", "P2", 6, 42000.0),
        RiverNode("W1", "W2", "P2", 6, 46300.0),
        RiverNode("W2", "P1", "P2", 6, 47100.0),
        # Unnamed Wardha tributary flowing into W1 (should NOT get an invented river name)
        RiverNode("T_ERAI_UNVERIFIED", "W1", "P2", 4, 2100.0),
        # Wainganga upstream -> anchor G1 -> confluence P1
        RiverNode("G0", "G1", "P2", 6, 30000.0),
        RiverNode("G1", "P1", "P2", 7, 35900.0),
        # Confluence & Pranhita downstream
        RiverNode("P1", "P2", "P2", 7, 99600.0),
        RiverNode("P2", "0", "P2", 7, 100500.0),
        # Disconnected edge stream leaving graph -> must stay unclassified
        RiverNode("EDGE_1", "MISSING_DOWN", "P2", 2, 45.0),
    ]

    decisions = attribute_river_network(
        nodes,
        wardha_anchor_id="W1",
        wainganga_anchor_id="G1",
        wardha_snap_dist_m=420.0,
        wainganga_snap_dist_m=250.0,
    )

    assert decisions["W0"].river_system == "Wardha"
    assert decisions["W0"].river_role == "mainstem"
    assert decisions["W1"].name == "Wardha"
    assert decisions["G1"].river_system == "Wainganga"
    assert decisions["G1"].river_role == "mainstem"
    assert decisions["P1"].river_system == "Pranhita"
    assert decisions["P1"].river_role == "mainstem"

    # Connected tributary knows its basin (Wardha) but keeps name NULL to avoid unverified naming.
    assert decisions["T_ERAI_UNVERIFIED"].river_system == "Wardha"
    assert decisions["T_ERAI_UNVERIFIED"].river_role == "tributary"
    assert decisions["T_ERAI_UNVERIFIED"].name is None

    # Disconnected edge segment stays strictly unclassified.
    assert decisions["EDGE_1"].river_system is None
    assert decisions["EDGE_1"].river_role == "unclassified"
    assert decisions["EDGE_1"].attribution_confidence == "unclassified"


def test_nodata_safe_slope_prevents_nodata_cliff_spikes() -> None:
    # Flat plateau of 200m surrounded by -9999 NoData must yield 0.0 deg slope, never ~90 deg.
    dem = np.full((5, 5), -9999.0, dtype=np.float32)
    dem[1:4, 1:4] = 200.0
    valid = dem != -9999.0
    slope = compute_nodata_safe_slope_deg(dem, valid, cell_x_m=30.0, cell_y_m=30.0)
    assert np.all(np.isfinite(slope[valid]))
    assert np.allclose(slope[valid], 0.0, atol=1e-6)
    assert np.all(np.isnan(slope[~valid]))

    # Linear east slope: dz/dx = 10m per 30m pixel -> arctan(1/3) ~ 18.4349 deg.
    ramp = np.array(
        [
            [100.0, 110.0, 120.0, 130.0],
            [100.0, 110.0, 120.0, 130.0],
            [100.0, 110.0, 120.0, 130.0],
        ],
        dtype=np.float32,
    )
    ramp_slope = compute_nodata_safe_slope_deg(
        ramp, np.ones_like(ramp, dtype=bool), cell_x_m=30.0, cell_y_m=30.0
    )
    expected_deg = np.degrees(np.arctan(10.0 / 30.0))
    assert np.allclose(ramp_slope, expected_deg, atol=1e-4)


def test_dem_and_worldcover_extraction_coverage_and_proportion_sum(tmp_path: Path) -> None:
    dem_path = tmp_path / "dem.tif"
    wc_path = tmp_path / "wc.tif"
    transform = from_origin(300000.0, 2200000.0, 30.0, 30.0)

    dem_arr = np.full((6, 6), 185.0, dtype=np.float32)
    dem_arr[:, 4:] = -9999.0  # Partial NoData on right side
    with rasterio.open(
        dem_path,
        "w",
        driver="GTiff",
        height=6,
        width=6,
        count=1,
        dtype="float32",
        crs="EPSG:32644",
        transform=transform,
        nodata=-9999.0,
    ) as dst:
        dst.write(dem_arr, 1)

    wc_arr = np.full((6, 6), 40, dtype=np.uint8)
    wc_arr[0:3, 0:4] = 10  # Tree cover
    wc_arr[:, 4:] = 0  # NoData
    with rasterio.open(
        wc_path,
        "w",
        driver="GTiff",
        height=6,
        width=6,
        count=1,
        dtype="uint8",
        crs="EPSG:32644",
        transform=transform,
        nodata=0,
    ) as dst:
        dst.write(wc_arr, 1)

    # Polygon overlapping both valid pixels and NoData columns -> partial_coverage
    partial_poly = Polygon(
        [
            (300010.0, 2199990.0),
            (300160.0, 2199990.0),
            (300160.0, 2199830.0),
            (300010.0, 2199830.0),
            (300010.0, 2199990.0),
        ]
    )
    with rasterio.open(dem_path) as dem_ds, rasterio.open(wc_path) as wc_ds:
        dem_metrics = extract_dem_metrics_from_dataset(dem_ds, partial_poly)
        dem_by_name = {m.feature_name: m for m in dem_metrics}
        assert dem_by_name["dem_valid_pixel_ratio"].validity_status == "partial_coverage"
        assert 0.5 < dem_by_name["dem_valid_pixel_ratio"].feature_value < 0.99
        assert dem_by_name["elevation_mean_m"].feature_value == pytest.approx(185.0)
        assert dem_by_name["low_elevation_fraction"].feature_value == pytest.approx(1.0)

        wc_metrics = extract_worldcover_metrics_from_dataset(wc_ds, partial_poly)
        wc_by_name = {m.feature_name: m for m in wc_metrics}
        assert wc_by_name["worldcover_valid_pixel_ratio"].validity_status == "partial_coverage"
        lc_sum = sum(
            m.feature_value for m in wc_metrics if m.feature_name.startswith("landcover_")
        )
        assert lc_sum == pytest.approx(1.0, abs=1e-4)

