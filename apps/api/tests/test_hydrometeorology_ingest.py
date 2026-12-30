"""Deterministic unit tests for hydrometeorology ingestion & spatial aggregation."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import MultiPolygon, Polygon, box

from app.modules.hydrometeorology.ingest_gpm_imerg import (
    _grid_arrays_to_dataframe,
    get_gpm_product_info,
)
from app.modules.hydrometeorology.ingest_hydrology import (
    StationLookupEntry,
    parse_cwc_gauge_csv,
    parse_indofloods_events_csv,
)
from app.modules.hydrometeorology.ingest_rainfall import (
    aggregate_gridded_rainfall_to_localities,
)
from app.modules.hydrometeorology.ingest_satellite import (
    footprint_to_32644_multipolygon,
    normalize_sentinel1_scenes,
)


def _to_32644(geom: Polygon) -> Polygon:
    projected = gpd.GeoSeries([geom], crs="EPSG:4326").to_crs("EPSG:32644").iloc[0]
    assert isinstance(projected, Polygon)
    return projected


def test_area_weighted_rainfall_aggregation_across_overlapping_cells() -> None:
    """Verify exact area-weighted mean and bounded coverage_fraction without `/ 1821`."""
    # Two 0.25-deg cells centered at (19.875, 79.375) and (19.875, 79.625),
    # sharing a vertical boundary at lon = 79.50.
    # Locality 1 lies completely inside cell 1 -> coverage_fraction == 1.0, value == 40.0 mm.
    # Locality 2 spans [79.45, 79.55] x [19.85, 19.90] (50% in cell 1, 50% in cell 2)
    # -> coverage_fraction == 1.0, value ~= (40 + 80) / 2 == 60.0 mm.
    # Locality 3 extends outside valid cells ([79.20, 79.30], half outside cell 1's [79.25, 79.50])
    # -> partial coverage_fraction in (0, 1), value == 40.0 mm.
    loc1 = _to_32644(box(79.30, 19.80, 79.40, 19.90))
    loc2 = _to_32644(box(79.45, 19.85, 79.55, 19.90))
    loc3 = _to_32644(box(79.20, 19.85, 79.30, 19.90))

    locality_gdf = gpd.GeoDataFrame(
        {"locality_id": [101, 102, 103], "geometry": [loc1, loc2, loc3]},
        geometry="geometry",
        crs="EPSG:32644",
    )

    grid_df = pd.DataFrame(
        [
            {
                "observation_date": datetime(2023, 7, 19, tzinfo=UTC),
                "lat": 19.875,
                "lon": 79.375,
                "rainfall_mm": 40.0,
            },
            {
                "observation_date": datetime(2023, 7, 19, tzinfo=UTC),
                "lat": 19.875,
                "lon": 79.625,
                "rainfall_mm": 80.0,
            },
            # NaN cell on same day must be ignored, not treated as zero.
            {
                "observation_date": datetime(2023, 7, 19, tzinfo=UTC),
                "lat": 20.125,
                "lon": 79.375,
                "rainfall_mm": float("nan"),
            },
        ]
    )

    agg = aggregate_gridded_rainfall_to_localities(
        grid_df, locality_gdf, grid_resolution_deg=0.25
    )

    assert list(agg["locality_id"]) == [101, 102, 103]
    by_id = agg.set_index("locality_id")

    assert by_id.loc[101, "value_mm"] == pytest.approx(40.0, abs=1e-4)
    assert by_id.loc[101, "grid_coverage_fraction"] == pytest.approx(1.0, abs=1e-6)

    # Half in 40 mm cell and half in 80 mm cell -> ~60 mm (UTM area ratio nearly 1:1).
    assert 59.5 < float(by_id.loc[102, "value_mm"]) < 60.5
    assert by_id.loc[102, "grid_coverage_fraction"] == pytest.approx(1.0, abs=1e-5)

    # Half of loc3 lies west of 79.25 -> partial coverage ~0.5, never divided by 1821.
    assert by_id.loc[103, "value_mm"] == pytest.approx(40.0, abs=1e-4)
    assert 0.45 < float(by_id.loc[103, "grid_coverage_fraction"]) < 0.55


def test_gpm_grid_arrays_alignment_and_optional_parser_guard(tmp_path: Path) -> None:
    """Verify 2D GPM meshgrid alignment for both (lat, lon) and (lon, lat) shapes."""
    lat = np.array([19.55, 19.65])
    lon = np.array([79.25, 79.35, 79.45])
    obs_dt = datetime(2023, 7, 20, tzinfo=UTC)

    precip_lat_lon = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    df1 = _grid_arrays_to_dataframe(lat, lon, precip_lat_lon, obs_dt)
    assert len(df1) == 6
    val_1965_7945 = df1[(df1["lat"] == 19.65) & (df1["lon"] == 79.45)]["precipitation_mm"].iloc[0]
    assert val_1965_7945 == pytest.approx(6.0)

    # Transposed (lon, lat) array must yield identical coordinates and values.
    df2 = _grid_arrays_to_dataframe(lat, lon, precip_lat_lon.T, obs_dt)
    assert len(df2) == 6
    val2 = df2[(df2["lat"] == 19.65) & (df2["lon"] == 79.45)]["precipitation_mm"].iloc[0]
    assert val2 == pytest.approx(6.0)

    # Optional dependency error must be explicit if h5py/xarray is absent, or reject missing file.
    dummy_h5 = tmp_path / "sample.h5"
    dummy_h5.write_bytes(b"not-a-real-hdf5")
    with pytest.raises((RuntimeError, OSError)):
        get_gpm_product_info(dummy_h5)


def test_cwc_gauge_csv_separates_measurement_types_and_excludes_unverified() -> None:
    """Verify strict station_code matching, unverified exclusion, and WL vs discharge split."""
    stations_by_code = {
        "INDOFLOODS-gauge-609": StationLookupEntry(
            id=1, station_code="INDOFLOODS-gauge-609", verification_status="verified_cwc"
        ),
        "CWC-UNVERIFIED-GHUGUS": StationLookupEntry(
            id=3, station_code="CWC-UNVERIFIED-GHUGUS", verification_status="unverified_location"
        ),
    }

    df = pd.DataFrame(
        [
            {
                "station_id": "INDOFLOODS-gauge-609",
                "observation_time": "2023-07-19 08:30:00",
                "water_level_m": 173.25,
                "discharge_cms": 4120.5,
            },
            {
                "station_id": "CWC-UNVERIFIED-GHUGUS",
                "observation_time": "2023-07-19 08:30:00",
                "water_level_m": 181.0,
                "discharge_cms": None,
            },
            {
                "station_id": "UNKNOWN-STATION",
                "observation_time": "2023-07-19 08:30:00",
                "water_level_m": 170.0,
                "discharge_cms": 100.0,
            },
        ]
    )

    batch = parse_cwc_gauge_csv(df, stations_by_code)
    assert batch.matched_station_codes == ["INDOFLOODS-gauge-609"]
    assert batch.excluded_unverified_rows == 1
    assert batch.unmatched_station_codes == ["UNKNOWN-STATION"]
    assert len(batch.observations) == 2

    wl_obs = next(o for o in batch.observations if o["measurement_type"] == "water_level")
    q_obs = next(o for o in batch.observations if o["measurement_type"] == "discharge")

    assert wl_obs["monitoring_station_id"] == 1
    assert wl_obs["value"] == pytest.approx(173.25)
    assert wl_obs["unit"] == "m"
    assert wl_obs["observation_time"].tzinfo == UTC

    assert q_obs["monitoring_station_id"] == 1
    assert q_obs["value"] == pytest.approx(4120.5)
    assert q_obs["unit"] == "cms"


def test_indofloods_events_csv_preserves_district_scope_only() -> None:
    """Verify Chandrapur district filtering and non-fabrication of village labels."""
    df = pd.DataFrame(
        [
            {
                "event_id": "IFI-CH-2022-01",
                "event_name": "Wardha Monsoon Surge Aug 2022",
                "event_type": "riverine_flood",
                "start_date": "09-08-2022",
                "end_date": "12-08-2022",
                "district": "Chandrapur",
            },
            {
                "event_id": "IFI-NG-2022-02",
                "event_name": "Nagpur Urban Event",
                "event_type": "urban_flood",
                "start_date": "10-08-2022",
                "end_date": "11-08-2022",
                "district": "Nagpur",
            },
        ]
    )

    events = parse_indofloods_events_csv(df, district_id=1)
    assert len(events) == 1
    ev = events[0]
    assert ev["district_id"] == 1
    assert ev["source_record_id"] == "IFI-CH-2022-01"
    assert ev["source_references"]["scope"] == "district_level_only"
    assert ev["start_date"] == datetime(2022, 8, 9, tzinfo=UTC)
    assert ev["end_date"] == datetime(2022, 8, 12, tzinfo=UTC)


def test_sentinel1_scene_normalization_and_footprint_reprojection() -> None:
    """Verify Sentinel-1 GeoJSON/WKT footprint reprojection to EPSG:32644 MultiPolygon."""
    geojson_poly = {
        "type": "Polygon",
        "coordinates": [[[79.1, 19.7], [79.6, 19.7], [79.6, 20.2], [79.1, 20.2], [79.1, 19.7]]],
    }
    wkt_poly = "POLYGON ((79.1 19.7, 79.5 19.7, 79.5 20.1, 79.1 20.1, 79.1 19.7))"

    mp1 = footprint_to_32644_multipolygon(geojson_poly)
    mp2 = footprint_to_32644_multipolygon(wkt_poly)
    assert isinstance(mp1, MultiPolygon)
    assert isinstance(mp2, MultiPolygon)
    assert mp1.is_valid
    assert mp1.bounds[0] > 250_000  # UTM 44N meters, not degrees
    assert footprint_to_32644_multipolygon(None) is None

    scenes = normalize_sentinel1_scenes(
        [
            {
                "product_id": "S1A_IW_GRDH_1SDV_20220809T003412",
                "acquisition_date": "2022-08-09T00:34:12Z",
                "orbit": "DESCENDING",
                "polarization": "VV+VH",
                "footprint": geojson_poly,
                "flood_extent_available": False,
            }
        ]
    )
    assert len(scenes) == 1
    assert scenes[0]["scene_id"] == "S1A_IW_GRDH_1SDV_20220809T003412"
    assert scenes[0]["acquisition_date"] == datetime(2022, 8, 9, 0, 34, 12, tzinfo=UTC)
    assert isinstance(scenes[0]["footprint_geom"], MultiPolygon)
    assert scenes[0]["product_type"] == "GRD"

    with pytest.raises(ValueError, match="missing required"):
        normalize_sentinel1_scenes([{"acquisition_date": "2022-08-09T00:34:12Z"}])
