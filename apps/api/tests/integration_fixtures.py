"""Deterministic synthetic PostGIS GIS fixtures for CI and isolated integration tests."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from geoalchemy2.shape import from_shape
from pyproj import Transformer
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.data_source import DataSource
from app.models.geography import (
    PILOT_SRID,
    District,
    LgdReconciliationDecision,
    LgdReconciliationRun,
    Locality,
    LocalityFeature,
    MonitoringStation,
    RasterDataset,
    RiverSegment,
    Taluka,
)
from app.modules.geography.lgd_service import run_lgd_reconciliation

SYNTHETIC_DISTRICT_NAME = "Synthetic Test District"
SYNTHETIC_LOCALITY_COUNT = 120
SYNTHETIC_UNNAMED_COUNT = 6
SYNTHETIC_WARDHA_MAINSTEM_COUNT = 15
SYNTHETIC_UNCLASSIFIED_RIVER_COUNT = 15
SYNTHETIC_TOTAL_RIVER_COUNT = 110


@dataclass(frozen=True)
class SyntheticFixtureSpec:
    """Deterministic expected counts and bounding box for seeded integration tests."""

    district_name: str = SYNTHETIC_DISTRICT_NAME
    total_localities: int = SYNTHETIC_LOCALITY_COUNT
    unnamed_localities: int = SYNTHETIC_UNNAMED_COUNT
    total_rivers: int = SYNTHETIC_TOTAL_RIVER_COUNT
    wardha_mainstem_rivers: int = SYNTHETIC_WARDHA_MAINSTEM_COUNT
    unclassified_rivers: int = SYNTHETIC_UNCLASSIFIED_RIVER_COUNT
    total_stations: int = 4
    verified_stations: int = 2
    unverified_stations: int = 2
    total_rasters: int = 2
    total_data_sources: int = 4
    sub_bbox_4326: str = "79.60900,19.46798,79.72262,19.55555"
    full_bbox_4326: str = "79.56171,19.42966,79.80812,19.59409"


def _utm44_to_wgs84(x: float, y: float) -> tuple[float, float]:
    transformer = Transformer.from_crs(f"EPSG:{PILOT_SRID}", "EPSG:4326", always_xy=True)
    lon, lat = transformer.transform(x, y)
    return float(lon), float(lat)


def _upsert_source(
    session: Session,
    *,
    checksum: str,
    provider: str,
    dataset_name: str,
    source_crs: str,
    target_crs: str,
    record_count: int,
) -> DataSource:
    existing = session.scalar(select(DataSource).where(DataSource.file_checksum == checksum))
    if existing is not None:
        return existing
    src = DataSource(
        id=uuid.uuid5(uuid.NAMESPACE_URL, checksum),
        provider=provider,
        dataset_name=dataset_name,
        source_url="https://example.invalid/ci-synthetic-fixture",
        downloaded_at=datetime(2026, 12, 25, tzinfo=UTC),
        retrieval_method="ci_synthetic_fixture",
        license="CC0-1.0 (Synthetic Integration Fixture)",
        source_crs=source_crs,
        target_crs=target_crs,
        dataset_version="ci-fixture-v1",
        file_checksum=checksum,
        geographic_coverage="Synthetic UTM Zone 44N test grid (EPSG:32644)",
        temporal_coverage="Synthetic baseline",
        validation_status="validated",
        record_count=record_count,
    )
    session.add(src)
    session.flush()
    return src


def seed_synthetic_gis_fixtures(session: Session) -> SyntheticFixtureSpec:
    """Seed an empty test database with deterministic SRID 32644 GIS & Phase 1.2 records.

    Refuses to modify a database that already holds non-fixture domain districts.
    Idempotent: returns cleanly if synthetic fixtures are already seeded.
    """
    existing_districts = list(session.scalars(select(District)).all())
    if existing_districts:
        if (
            len(existing_districts) == 1
            and existing_districts[0].name == SYNTHETIC_DISTRICT_NAME
            and session.execute(select(func.count(Locality.id))).scalar_one()
            == SYNTHETIC_LOCALITY_COUNT
            and session.execute(select(func.count(RiverSegment.id))).scalar_one()
            == SYNTHETIC_TOTAL_RIVER_COUNT
            and session.execute(select(func.count(LocalityFeature.id))).scalar_one()
            == SYNTHETIC_LOCALITY_COUNT * 13
            and session.execute(select(func.count(LgdReconciliationRun.id))).scalar_one() >= 1
        ):
            return SyntheticFixtureSpec()
        non_synthetic = [d.name for d in existing_districts if d.name != SYNTHETIC_DISTRICT_NAME]
        if non_synthetic:
            raise RuntimeError(
                "Refusing to seed synthetic fixtures into non-test database containing "
                f"districts: {non_synthetic}."
            )
        # Clean partial synthetic state before re-seeding cleanly.
        session.execute(delete(LgdReconciliationDecision))
        session.execute(delete(LgdReconciliationRun))
        session.execute(delete(LocalityFeature))
        session.execute(delete(MonitoringStation))
        session.execute(delete(RasterDataset))
        session.execute(delete(RiverSegment))
        session.execute(delete(Locality))
        session.execute(delete(Taluka))
        session.execute(delete(District))
        session.flush()

    src_admin = _upsert_source(
        session,
        checksum="sha256:ci-synthetic-admin-v1",
        provider="CI Synthetic Fixtures",
        dataset_name="Synthetic Admin Boundaries (1 District, 2 Talukas, 120 Localities)",
        source_crs="EPSG:4326",
        target_crs=f"EPSG:{PILOT_SRID}",
        record_count=SYNTHETIC_LOCALITY_COUNT,
    )
    src_hydro = _upsert_source(
        session,
        checksum="sha256:ci-synthetic-hydro-v1",
        provider="CI Synthetic Fixtures",
        dataset_name="Synthetic Hydrological Network (Wardha, Wainganga, Pranhita, Unclassified)",
        source_crs="EPSG:4326",
        target_crs=f"EPSG:{PILOT_SRID}",
        record_count=SYNTHETIC_TOTAL_RIVER_COUNT,
    )
    src_stations = _upsert_source(
        session,
        checksum="sha256:ci-synthetic-stations-v1",
        provider="CI Synthetic Fixtures",
        dataset_name="Synthetic Station Register (2 Verified, 2 Unverified)",
        source_crs="EPSG:4326",
        target_crs=f"EPSG:{PILOT_SRID}",
        record_count=4,
    )
    src_rasters = _upsert_source(
        session,
        checksum="sha256:ci-synthetic-rasters-v1",
        provider="CI Synthetic Fixtures",
        dataset_name="Synthetic Terrain & Land-Cover Derivatives",
        source_crs=f"EPSG:{PILOT_SRID}",
        target_crs=f"EPSG:{PILOT_SRID}",
        record_count=2,
    )

    # Synthetic 24km x 16km bounding rectangle in EPSG:32644.
    min_x, min_y = 350_000.0, 2_150_000.0
    cols, rows = 12, 10
    cell_w, cell_h = 2_000.0, 1_600.0
    max_x = min_x + cols * cell_w
    max_y = min_y + rows * cell_h

    district_poly = MultiPolygon(
        [Polygon([(min_x, min_y), (max_x, min_y), (max_x, max_y), (min_x, max_y), (min_x, min_y)])]
    )
    district = District(
        name=SYNTHETIC_DISTRICT_NAME,
        state_name="Maharashtra (Synthetic CI)",
        census_2011_code="999",
        lgd_code="9999",
        source_id=src_admin.id,
        area_sq_km=round(district_poly.area / 1_000_000.0, 4),
        geom=from_shape(district_poly, srid=PILOT_SRID),
    )
    session.add(district)
    session.flush()

    mid_y = min_y + 5 * cell_h
    taluka_south_poly = MultiPolygon(
        [Polygon([(min_x, min_y), (max_x, min_y), (max_x, mid_y), (min_x, mid_y), (min_x, min_y)])]
    )
    taluka_north_poly = MultiPolygon(
        [Polygon([(min_x, mid_y), (max_x, mid_y), (max_x, max_y), (min_x, max_y), (min_x, mid_y)])]
    )
    taluka_south = Taluka(
        district_id=district.id,
        name="Synthetic Taluka South",
        census_2011_code="9901",
        lgd_code=None,
        source_id=src_admin.id,
        area_sq_km=round(taluka_south_poly.area / 1_000_000.0, 4),
        geom=from_shape(taluka_south_poly, srid=PILOT_SRID),
    )
    taluka_north = Taluka(
        district_id=district.id,
        name="Synthetic Taluka North",
        census_2011_code="9902",
        lgd_code=None,
        source_id=src_admin.id,
        area_sq_km=round(taluka_north_poly.area / 1_000_000.0, 4),
        geom=from_shape(taluka_north_poly, srid=PILOT_SRID),
    )
    session.add_all([taluka_south, taluka_north])
    session.flush()

    localities: list[Locality] = []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            idx += 1
            x0 = min_x + c * cell_w
            y0 = min_y + r * cell_h
            x1 = x0 + cell_w
            y1 = y0 + cell_h
            poly = MultiPolygon(
                [Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])]
            )
            lon, lat = _utm44_to_wgs84((x0 + x1) / 2.0, (y0 + y1) / 2.0)
            taluka = taluka_south if r < 5 else taluka_north
            is_unnamed = idx > (SYNTHETIC_LOCALITY_COUNT - SYNTHETIC_UNNAMED_COUNT)
            name = (
                f"[Unnamed polygon syn-{idx:03d}]"
                if is_unnamed
                else f"Synthetic Locality {idx:03d}"
            )
            if idx in (10, 11):
                # Deterministic duplicate name within same taluka for testing.
                name = "Synthetic Duplicate Name"
            loc = Locality(
                district_id=district.id,
                taluka_id=taluka.id,
                name=name,
                locality_type="unassigned_polygon" if is_unnamed else "village",
                census_2011_code=None if is_unnamed else f"99{idx:04d}",
                census_2001_code=None,
                lgd_code=None,
                sub_district_name=taluka.name,
                source_record_id=f"syn-loc-{idx:03d}",
                reconciliation_status="unreconciled_no_lgd",
                is_duplicate_name_in_taluka=idx in (10, 11),
                is_geometry_repaired=False,
                geometry_repair_note=None,
                source_id=src_admin.id,
                area_sq_km=round(poly.area / 1_000_000.0, 4),
                centroid_lat=round(lat, 6),
                centroid_lon=round(lon, 6),
                geom=from_shape(poly, srid=PILOT_SRID),
            )
            localities.append(loc)
    session.add_all(localities)
    session.flush()

    # River segments: 110 total (>=100), including 15 Wardha mainstems (>=10) & 15 unclassified.
    river_rows: list[RiverSegment] = []
    seg_seq = 0

    def _add_rivers(
        count: int,
        *,
        river_system: str | None,
        river_role: str,
        confidence: str,
        name: str | None,
        order: int,
        y_offset: float,
    ) -> None:
        nonlocal seg_seq
        for i in range(count):
            seg_seq += 1
            rx0 = min_x + (i % 10) * 2_000.0
            rx1 = rx0 + 1_800.0
            ry = min_y + y_offset + (i // 10) * 400.0
            line = MultiLineString([LineString([(rx0, ry), (rx1, ry + 250.0)])])
            river_rows.append(
                RiverSegment(
                    source_river_id=f"SYN-RIV-{seg_seq:04d}",
                    main_river_id="SYN-MAIN-1",
                    next_down_id=f"SYN-RIV-{seg_seq + 1:04d}" if river_system else "0",
                    name=name,
                    river_system=river_system,
                    river_role=river_role,
                    attribution_confidence=confidence,
                    attribution_method=(
                        "cwc_anchor_dag_trace"
                        if river_role == "mainstem"
                        else "hydrorivers_next_down_bfs"
                        if river_role == "tributary"
                        else None
                    ),
                    attribution_provenance="Synthetic CI fixture river attribution",
                    hydrological_scope="chandrapur_local",
                    river_order=order,
                    stream_order_type="strahler_ord_stra",
                    length_km=1.82,
                    catchment_sq_km=46000.0 if order >= 6 else 1200.0,
                    source_id=src_hydro.id,
                    is_geometry_repaired=False,
                    geometry_repair_note=None,
                    geom=from_shape(line, srid=PILOT_SRID),
                )
            )

    _add_rivers(
        SYNTHETIC_WARDHA_MAINSTEM_COUNT,
        river_system="Wardha",
        river_role="mainstem",
        confidence="verified_anchor_topology",
        name="Wardha",
        order=6,
        y_offset=2_000.0,
    )
    _add_rivers(
        45,
        river_system="Wardha",
        river_role="tributary",
        confidence="hydrorivers_connectivity",
        name=None,
        order=3,
        y_offset=4_000.0,
    )
    _add_rivers(
        20,
        river_system="Wainganga",
        river_role="mainstem",
        confidence="verified_anchor_topology",
        name="Wainganga",
        order=7,
        y_offset=7_500.0,
    )
    _add_rivers(
        15,
        river_system="Pranhita",
        river_role="tributary",
        confidence="hydrorivers_connectivity",
        name=None,
        order=4,
        y_offset=10_000.0,
    )
    _add_rivers(
        SYNTHETIC_UNCLASSIFIED_RIVER_COUNT,
        river_system=None,
        river_role="unclassified",
        confidence="unclassified",
        name=None,
        order=2,
        y_offset=12_500.0,
    )
    session.add_all(river_rows)
    session.flush()

    # 4 monitoring stations: 2 verified with coords, 2 unverified_location with NULL coords.
    pt_a = Point(min_x + 6_000.0, min_y + 4_000.0)
    lon_a, lat_a = _utm44_to_wgs84(pt_a.x, pt_a.y)
    pt_b = Point(min_x + 18_000.0, min_y + 11_000.0)
    lon_b, lat_b = _utm44_to_wgs84(pt_b.x, pt_b.y)

    session.add_all(
        [
            MonitoringStation(
                station_code="SYN-GAUGE-01",
                name="Synthetic Gauge Alpha",
                river_name="Wardha",
                basin_name="Godavari",
                admin_district=SYNTHETIC_DISTRICT_NAME,
                station_type="cwc_level_forecast",
                verification_status="verified_cwc",
                is_inside_chandrapur=True,
                source_crs="EPSG:4326",
                latitude=round(lat_a, 6),
                longitude=round(lon_a, 6),
                warning_level_m=171.5,
                danger_level_m=174.0,
                high_flood_level_m=176.45,
                historical_data_availability=(
                    "Synthetic CI fixture series (1965-12-01..2020-05-27); no live feed."
                ),
                last_verified_at=datetime(2026, 12, 25, tzinfo=UTC),
                source_id=src_stations.id,
                provenance_note="Synthetic CI verified gauge fixture",
                geom=from_shape(pt_a, srid=PILOT_SRID),
            ),
            MonitoringStation(
                station_code="SYN-GAUGE-02",
                name="Synthetic Gauge Beta",
                river_name="Wainganga",
                basin_name="Godavari",
                admin_district="Upstream Synthetic",
                station_type="cwc_level_forecast",
                verification_status="verified_cwc",
                is_inside_chandrapur=False,
                source_crs="EPSG:4326",
                latitude=round(lat_b, 6),
                longitude=round(lon_b, 6),
                warning_level_m=226.73,
                danger_level_m=227.73,
                high_flood_level_m=237.12,
                historical_data_availability="Synthetic CI fixture series; no live feed.",
                last_verified_at=datetime(2026, 12, 25, tzinfo=UTC),
                source_id=src_stations.id,
                provenance_note="Synthetic CI verified upstream gauge fixture",
                geom=from_shape(pt_b, srid=PILOT_SRID),
            ),
            MonitoringStation(
                station_code="SYN-UNVERIFIED-01",
                name="Synthetic Unverified West",
                river_name="Wardha",
                basin_name="Godavari",
                admin_district=f"{SYNTHETIC_DISTRICT_NAME} (location unverified)",
                station_type="cwc_hydromet_telemetry",
                verification_status="unverified_location",
                is_inside_chandrapur=True,
                source_crs=None,
                latitude=None,
                longitude=None,
                warning_level_m=None,
                danger_level_m=None,
                high_flood_level_m=None,
                historical_data_availability="Unverified coordinates omitted in fixture.",
                last_verified_at=datetime(2026, 12, 25, tzinfo=UTC),
                source_id=src_stations.id,
                provenance_note="Synthetic unverified location fixture",
                geom=None,
            ),
            MonitoringStation(
                station_code="SYN-UNVERIFIED-02",
                name="Synthetic Unverified East",
                river_name="Wainganga",
                basin_name="Godavari",
                admin_district="Border (location unverified)",
                station_type="cwc_hydromet_telemetry",
                verification_status="unverified_location",
                is_inside_chandrapur=False,
                source_crs=None,
                latitude=None,
                longitude=None,
                warning_level_m=None,
                danger_level_m=None,
                high_flood_level_m=None,
                historical_data_availability="Unverified coordinates omitted in fixture.",
                last_verified_at=datetime(2026, 12, 25, tzinfo=UTC),
                source_id=src_stations.id,
                provenance_note="Synthetic unverified location fixture",
                geom=None,
            ),
        ]
    )

    foot_poly = Polygon(
        [(min_x, min_y), (max_x, min_y), (max_x, max_y), (min_x, max_y), (min_x, min_y)]
    )
    session.add_all(
        [
            RasterDataset(
                source_id=src_rasters.id,
                dataset_kind="dem_copernicus_glo30",
                tile_id="SYNTHETIC_DEM_30M",
                raw_file_path="synthetic/dem_raw.tif",
                processed_file_path="synthetic/dem_32644.tif",
                source_crs="EPSG:4326",
                target_crs=f"EPSG:{PILOT_SRID}",
                resolution_m=30.0,
                nodata_value=-9999.0,
                acquisition_date="2026-12-25",
                processing_history="Synthetic CI raster metadata fixture",
                bounds_4326={"minx": 79.56, "miny": 19.43, "maxx": 79.80, "maxy": 19.59},
                geom=from_shape(foot_poly, srid=PILOT_SRID),
            ),
            RasterDataset(
                source_id=src_rasters.id,
                dataset_kind="landcover_esa_worldcover",
                tile_id="SYNTHETIC_WC_10M",
                raw_file_path="synthetic/wc_raw.tif",
                processed_file_path="synthetic/wc_32644.tif",
                source_crs="EPSG:4326",
                target_crs=f"EPSG:{PILOT_SRID}",
                resolution_m=10.0,
                nodata_value=0.0,
                acquisition_date="2021",
                processing_history="Synthetic CI raster metadata fixture",
                bounds_4326={"minx": 79.56, "miny": 19.43, "maxx": 79.80, "maxy": 19.59},
                geom=from_shape(foot_poly, srid=PILOT_SRID),
            ),
        ]
    )
    session.flush()

    # Seed provenance-tracked Phase 1.2 locality features without downloading large GeoTIFFs.
    now = datetime(2026, 12, 25, tzinfo=UTC)
    feat_rows: list[LocalityFeature] = []
    for loc in localities:
        metric_specs = [
            ("dem_valid_pixel_ratio", 1.0, "ratio", "Copernicus DEM GLO-30 (synthetic fixture)"),
            ("elevation_mean_m", 185.5, "m", "Copernicus DEM GLO-30 (synthetic fixture)"),
            ("elevation_min_m", 178.0, "m", "Copernicus DEM GLO-30 (synthetic fixture)"),
            ("elevation_max_m", 194.0, "m", "Copernicus DEM GLO-30 (synthetic fixture)"),
            ("elevation_range_m", 16.0, "m", "Copernicus DEM GLO-30 (synthetic fixture)"),
            ("slope_mean_deg", 1.25, "deg", "Copernicus DEM GLO-30 (synthetic fixture)"),
            ("low_elevation_fraction", 0.75, "ratio", "Copernicus DEM GLO-30 (synthetic fixture)"),
            (
                "dist_nearest_classified_river_m",
                450.0,
                "m",
                "HydroRIVERS synthetic fixture",
            ),
            (
                "dist_nearest_mainstem_river_m",
                1200.0,
                "m",
                "HydroRIVERS synthetic fixture",
            ),
            ("worldcover_valid_pixel_ratio", 1.0, "ratio", "ESA WorldCover (synthetic fixture)"),
            ("landcover_cropland_frac", 0.65, "ratio", "ESA WorldCover (synthetic fixture)"),
            ("landcover_tree_cover_frac", 0.25, "ratio", "ESA WorldCover (synthetic fixture)"),
            ("landcover_water_frac", 0.10, "ratio", "ESA WorldCover (synthetic fixture)"),
        ]
        for fname, fval, unit, ds_label in metric_specs:
            feat_rows.append(
                LocalityFeature(
                    locality_id=loc.id,
                    feature_name=fname,
                    feature_value=fval,
                    unit=unit,
                    source_dataset=ds_label,
                    source_id=src_rasters.id,
                    processing_timestamp=now,
                    processing_version="phase1_2_v1",
                    validity_status="valid",
                    metadata_json={"synthetic_ci": True},
                )
            )
    session.bulk_save_objects(feat_rows)
    session.flush()

    # Seed initial pending LGD reconciliation run + 120 decision rows.
    run_lgd_reconciliation(session, created_by="ci_synthetic_seed")
    session.commit()
    return SyntheticFixtureSpec()
