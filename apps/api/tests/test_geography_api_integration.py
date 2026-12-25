"""Live PostGIS integration tests for GIS tables, spatial indexes, APIs, and Phase 1.2."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.session import DatabaseManager
from app.main import create_app
from app.modules.geography.data_source_registry import register_data_source
from tests.conftest import IntegrationTestEnv


@pytest.mark.integration
def test_postgis_gis_tables_spatial_indexes_and_crs(
    integration_env: IntegrationTestEnv,
) -> None:
    settings = integration_env.settings
    spec = integration_env.spec
    assert settings.database_url is not None

    manager = DatabaseManager(settings)
    assert manager.engine is not None
    try:
        with manager.engine.connect() as conn:
            index_rows = conn.execute(
                text("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'")
            ).all()
            indexes: set[str] = {str(row[0]) for row in index_rows}
            for expected_idx in (
                "idx_districts_geom",
                "idx_talukas_geom",
                "idx_localities_geom",
                "idx_river_segments_geom",
                "idx_monitoring_stations_geom",
                "idx_raster_datasets_geom",
            ):
                assert expected_idx in indexes

            dist_count = int(conn.execute(text("SELECT count(*) FROM districts")).scalar_one())
            loc_count = int(conn.execute(text("SELECT count(*) FROM localities")).scalar_one())
            riv_count = int(conn.execute(text("SELECT count(*) FROM river_segments")).scalar_one())
            sta_count = int(
                conn.execute(text("SELECT count(*) FROM monitoring_stations")).scalar_one()
            )
            ras_count = int(conn.execute(text("SELECT count(*) FROM raster_datasets")).scalar_one())

            assert dist_count >= 1
            assert loc_count == spec.total_localities
            assert riv_count >= 100
            assert sta_count == spec.total_stations
            assert ras_count >= spec.total_rasters

            bad_srid = int(
                conn.execute(
                    text("SELECT count(*) FROM localities WHERE ST_SRID(geom) != 32644")
                ).scalar_one()
            )
            invalid_geoms = int(
                conn.execute(
                    text("SELECT count(*) FROM localities WHERE NOT ST_IsValid(geom)")
                ).scalar_one()
            )
            assert bad_srid == 0
            assert invalid_geoms == 0
    finally:
        manager.dispose()


@pytest.mark.integration
def test_data_source_registry_never_overwrites_existing_checksum(
    integration_env: IntegrationTestEnv,
) -> None:
    settings = integration_env.settings
    assert settings.database_url is not None
    manager = DatabaseManager(settings)
    assert manager.session_factory is not None
    try:
        with manager.session_factory() as session:
            rec1, created1 = register_data_source(
                session,
                provider="TestProvider",
                dataset_name="TestDataset",
                source_url="https://example.org/test.geojson",
                downloaded_at=datetime.now(UTC),
                retrieval_method="test",
                license_name="CC BY 4.0",
                source_crs="EPSG:4326",
                target_crs="EPSG:32644",
                dataset_version="v1",
                file_checksum="sha256:test-immutable-checksum-001",
                geographic_coverage="Synthetic test zone",
                temporal_coverage="2026",
                validation_status="validated",
            )
            rec2, created2 = register_data_source(
                session,
                provider="TestProvider",
                dataset_name="TestDataset",
                source_url="https://example.org/mutated.geojson",
                downloaded_at=datetime.now(UTC),
                retrieval_method="test",
                license_name="DIFFERENT_LICENSE",
                source_crs="EPSG:4326",
                target_crs="EPSG:32644",
                dataset_version="v2",
                file_checksum="sha256:test-immutable-checksum-001",
                geographic_coverage="Synthetic test zone",
                temporal_coverage="2026",
                validation_status="failed",
            )
            assert created1 is True
            assert created2 is False
            assert rec1.id == rec2.id
            assert rec2.license == "CC BY 4.0"
            session.rollback()
    finally:
        manager.dispose()


@pytest.mark.integration
def test_geography_api_endpoints_pagination_bbox_and_geojson(
    integration_env: IntegrationTestEnv,
) -> None:
    settings = integration_env.settings
    spec = integration_env.spec
    app = create_app(settings)
    with TestClient(app) as client:
        dist_res = client.get("/api/v1/geography/districts")
        assert dist_res.status_code == 200
        dist_json = dist_res.json()
        assert dist_json["type"] == "FeatureCollection"
        assert dist_json["pagination"]["total"] >= 1
        district_id = dist_json["features"][0]["properties"]["id"]

        dist_detail = client.get(f"/api/v1/geography/districts/{district_id}")
        assert dist_detail.status_code == 200
        assert dist_detail.json()["name"] == spec.district_name
        assert dist_detail.json()["locality_count"] == spec.total_localities

        loc_page = client.get(
            f"/api/v1/geography/localities?limit=25&offset=0&bbox={spec.sub_bbox_4326}"
        )
        assert loc_page.status_code == 200
        loc_json = loc_page.json()
        assert loc_json["type"] == "FeatureCollection"
        assert len(loc_json["features"]) == 25
        assert loc_json["pagination"]["total"] > 25

        # Unbounded limit must be rejected by API validation.
        unbounded = client.get("/api/v1/geography/localities?limit=5000")
        assert unbounded.status_code == 422

        first_loc_id = loc_json["features"][0]["properties"]["id"]
        loc_detail = client.get(f"/api/v1/geography/localities/{first_loc_id}")
        assert loc_detail.status_code == 200
        assert loc_detail.json()["geometry"]["type"] in ("Polygon", "MultiPolygon")

        rivers_res = client.get(
            f"/api/v1/geography/rivers?limit=100&min_order=3&bbox={spec.full_bbox_4326}"
        )
        assert rivers_res.status_code == 200
        river_feats = rivers_res.json()["features"]
        assert len(river_feats) > 0
        for feat in river_feats:
            props = feat["properties"]
            if props["river_role"] != "mainstem":
                # HydroRIVERS tributaries & unclassified segments must not carry invented names.
                assert props["name"] is None
            else:
                assert props["attribution_confidence"] == "verified_anchor_topology"
                assert props["river_system"] in ("Wardha", "Wainganga", "Pranhita")

        stations_res = client.get("/api/v1/geography/stations")
        assert stations_res.status_code == 200
        stations = stations_res.json()["features"]
        assert len(stations) == spec.total_stations
        verified = [s for s in stations if s["properties"]["verification_status"] == "verified_cwc"]
        unverified = [
            s for s in stations if s["properties"]["verification_status"] == "unverified_location"
        ]
        assert len(verified) == spec.verified_stations
        assert len(unverified) == spec.unverified_stations
        assert all(s["geometry"] is not None for s in verified)
        assert all(s["geometry"] is None for s in unverified)

        sources_res = client.get("/api/v1/geography/data-sources")
        assert sources_res.status_code == 200
        assert len(sources_res.json()) >= spec.total_data_sources

        rasters_res = client.get("/api/v1/geography/rasters")
        assert rasters_res.status_code == 200
        kinds = {r["dataset_kind"] for r in rasters_res.json()}
        assert {"dem_copernicus_glo30", "landcover_esa_worldcover"}.issubset(kinds)


@pytest.mark.integration
def test_phase1_2_features_river_attribution_stations_and_reconciliation_apis(
    integration_env: IntegrationTestEnv,
) -> None:
    settings = integration_env.settings
    spec = integration_env.spec
    app = create_app(settings)
    with TestClient(app) as client:
        # 1. River attribution & unclassified segments preserved
        wardha_res = client.get(
            "/api/v1/geography/rivers?limit=50&river_system=Wardha&river_role=mainstem"
        )
        assert wardha_res.status_code == 200
        assert wardha_res.json()["pagination"]["total"] >= 10

        unclass_res = client.get(
            "/api/v1/geography/rivers?limit=50&river_system=unclassified"
        )
        assert unclass_res.status_code == 200
        assert unclass_res.json()["pagination"]["total"] >= 1
        assert all(
            f["properties"]["river_role"] == "unclassified"
            and f["properties"]["name"] is None
            for f in unclass_res.json()["features"]
        )

        # 2. Station quality metadata & NULL coords on unverified locations
        stations_res = client.get("/api/v1/geography/stations")
        assert stations_res.status_code == 200
        by_code = {f["properties"]["station_code"]: f for f in stations_res.json()["features"]}
        assert by_code["SYN-GAUGE-01"]["properties"]["source_crs"] == "EPSG:4326"
        assert (
            "1965-12-01..2020-05-27"
            in by_code["SYN-GAUGE-01"]["properties"]["historical_data_availability"]
        )
        assert by_code["SYN-UNVERIFIED-01"]["properties"]["source_crs"] is None
        assert by_code["SYN-UNVERIFIED-01"]["geometry"] is None

        # 3. Locality extracted DEM & WorldCover features + provenance
        loc_page = client.get("/api/v1/geography/localities?limit=5&offset=100")
        assert loc_page.status_code == 200
        sample_loc_id = loc_page.json()["features"][0]["properties"]["id"]

        loc_detail = client.get(f"/api/v1/geography/localities/{sample_loc_id}")
        assert loc_detail.status_code == 200
        feats = {f["feature_name"]: f for f in loc_detail.json()["features"]}
        assert "elevation_mean_m" in feats
        assert "slope_mean_deg" in feats
        assert "dist_nearest_classified_river_m" in feats
        assert feats["elevation_mean_m"]["processing_version"] == "phase1_2_v1"
        assert feats["elevation_mean_m"]["source_dataset"].startswith("Copernicus DEM")

        feat_list = client.get(f"/api/v1/geography/localities/{sample_loc_id}/features")
        assert feat_list.status_code == 200
        lc_sum = sum(
            f["feature_value"]
            for f in feat_list.json()
            if f["feature_name"].startswith("landcover_")
        )
        assert lc_sum == pytest.approx(1.0, abs=1e-3)

        # 4. Reconciliation summary & downloadable report
        summary_res = client.get("/api/v1/geography/reconciliation/summary")
        assert summary_res.status_code == 200
        summary = summary_res.json()
        assert summary["total_locality_polygons"] == spec.total_localities
        assert summary["unnamed_polygons_count"] == spec.unnamed_localities
        assert summary["lgd_reference_status"] == "BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED"

        decisions_res = client.get("/api/v1/geography/reconciliation/decisions?limit=10")
        assert decisions_res.status_code == 200
        assert decisions_res.json()["pagination"]["total"] == spec.total_localities

        csv_report = client.get("/api/v1/geography/reconciliation/report?format=csv")
        assert csv_report.status_code == 200
        assert "locality_id,source_record_id,name" in csv_report.text

        # Invalid LGD CSV upload must fail cleanly with 422
        bad_upload = client.post(
            "/api/v1/geography/reconciliation/lgd-csv",
            json={"file_name": "bad.csv", "csv_content": "foo,bar\n1,2\n"},
        )
        assert bad_upload.status_code == 422
