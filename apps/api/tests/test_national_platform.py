"""PostGIS integration tests for India-wide national multi-hazard APIs & workflows."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.auth import hash_password
from app.core.config import Settings
from app.db.session import DatabaseManager
from app.main import create_app
from app.models.data_source import DataSource
from app.models.national import (
    NATIONAL_SRID,
    AdminUnit,
    HistoricalDisaster,
    HistoricalDisasterSource,
)
from app.models.operations import UserAccount
from app.modules.national.ingestion import sync_reference_catalogs
from tests.conftest import IntegrationTestEnv


def _seed_national_test_fixtures(env: IntegrationTestEnv) -> tuple[int, uuid.UUID]:
    """Seed minimal EPSG:4326 test state/district + test historical disaster into test DB."""
    manager = DatabaseManager(env.settings)
    assert manager.session_factory is not None
    try:
        with manager.session_factory() as db:
            sync_reference_catalogs(db)
            ds = DataSource(
                provider="Synthetic Test Geo",
                dataset_name="test-ind-boundaries",
                source_url="https://example.invalid/test",
                downloaded_at=datetime.now(UTC),
                retrieval_method="test_fixture",
                license="CC0",
                source_crs="EPSG:4326",
                target_crs="EPSG:4326",
                dataset_version="test-v1",
                file_checksum=f"test-{uuid.uuid4().hex}",
                geographic_coverage="Test State/District",
                temporal_coverage="2026",
                validation_status="validated",
                record_count=2,
                metadata_json={"synthetic": True},
            )
            db.add(ds)
            db.flush()

            state_geom = (
                "SRID=4326;MULTIPOLYGON(((78.5 19.5, 80.5 19.5, 80.5 21.0, 78.5 21.0, 78.5 19.5)))"
            )
            state_unit = db.execute(
                select(AdminUnit).where(AdminUnit.canonical_code == "TEST-IN-MH")
            ).scalar_one_or_none()
            if state_unit is None:
                state_unit = AdminUnit(
                    level="state",
                    country_iso3="IND",
                    name="Test Maharashtra",
                    canonical_code="TEST-IN-MH",
                    state_name="Test Maharashtra",
                    centroid_lat=20.25,
                    centroid_lon=79.5,
                    geom=func.ST_GeomFromEWKT(state_geom),
                    is_current=True,
                    version_tag="v1",
                    source_id=ds.id,
                    verification_status="verified",
                )
                db.add(state_unit)
                db.flush()

            dist_geom = (
                "SRID=4326;MULTIPOLYGON(((79.0 19.8, 79.8 19.8, 79.8 20.5, 79.0 20.5, 79.0 19.8)))"
            )
            dist_unit = db.execute(
                select(AdminUnit).where(AdminUnit.canonical_code == "TEST-DIST-CHP")
            ).scalar_one_or_none()
            if dist_unit is None:
                dist_unit = AdminUnit(
                    parent_id=state_unit.id,
                    level="district",
                    country_iso3="IND",
                    name="Test Chandrapur",
                    canonical_code="TEST-DIST-CHP",
                    lgd_code="LGD-TEST-507",
                    state_name="Test Maharashtra",
                    district_name="Test Chandrapur",
                    centroid_lat=20.1,
                    centroid_lon=79.4,
                    geom=func.ST_GeomFromEWKT(dist_geom),
                    is_current=True,
                    version_tag="v1",
                    source_id=ds.id,
                    verification_status="verified",
                )
                db.add(dist_unit)
                db.flush()

            stale_rows = db.execute(
                select(HistoricalDisaster).where(
                    HistoricalDisaster.event_name.like("Wardha Monsoon Spill%")
                )
            ).scalars().all()
            for sr in stale_rows:
                db.delete(sr)
            db.flush()

            existing_dis = db.execute(
                select(HistoricalDisaster).where(HistoricalDisaster.event_code == "TEST-EQ-2024-01")
            ).scalar_one_or_none()
            if existing_dis is not None:
                existing_dis.conflicting_reports_flag = False
                stale_sources = db.execute(
                    select(HistoricalDisasterSource).where(
                        HistoricalDisasterSource.disaster_id == existing_dis.id,
                        HistoricalDisasterSource.source_event_ref != "usgs-test-1",
                    )
                ).scalars().all()
                for ss in stale_sources:
                    db.delete(ss)
            else:
                existing_dis = HistoricalDisaster(
                    event_code="TEST-EQ-2024-01",
                    event_name="Synthetic Quake Near Test Chandrapur",
                    hazard_id="earthquake",
                    hazard_category="geological",
                    hazard_subtype="earthquake",
                    start_date=datetime(2024, 7, 15, tzinfo=UTC).date(),
                    end_date=datetime(2024, 7, 15, tzinfo=UTC).date(),
                    date_precision="exact_day",
                    country_iso3="IND",
                    primary_admin_unit_id=dist_unit.id,
                    state_name="Test Maharashtra",
                    district_name="Test Chandrapur",
                    location_accuracy="district_verified",
                    latitude=20.15,
                    longitude=79.35,
                    point_geom=func.ST_SetSRID(func.ST_MakePoint(79.35, 20.15), NATIONAL_SRID),
                    severity="high",
                    deaths=None,  # Explicitly NULL rather than coerced to 0
                    primary_source_org="USGS Test Fixture",
                    verification_status="NEEDS_REVIEW",
                    confidence_level="medium",
                    is_test_data=False,
                )
                db.add(existing_dis)
                db.flush()
                db.add(
                    HistoricalDisasterSource(
                        disaster_id=existing_dis.id,
                        source_org="USGS Test Fixture",
                        source_event_ref="usgs-test-1",
                        reported_deaths=None,
                        reported_severity="high",
                        raw_payload_json={"mag": 5.4},
                    )
                )

            db.commit()
            return dist_unit.id, existing_dis.id
    finally:
        manager.dispose()


def test_national_catalogs_hierarchy_geojson_and_mvt(integration_env: IntegrationTestEnv) -> None:
    dist_id, dis_id = _seed_national_test_fixtures(integration_env)
    with TestClient(create_app(integration_env.settings)) as client:
        haz_res = client.get("/api/v1/national/hazards")
        assert haz_res.status_code == 200
        hazards = haz_res.json()
        categories = {h["parent_category"] for h in hazards}
        assert {
            "hydrological",
            "geological",
            "cryospheric",
            "meteorological",
            "wildfire",
            "agricultural_climatic",
            "coastal_marine",
            "other_hazards",
        }.issubset(categories)
        cryo_ids = {h["id"] for h in hazards if h["parent_category"] == "cryospheric"}
        assert "ice_avalanche" in cryo_ids
        assert "glacier_collapse" in cryo_ids
        assert "ice_slide" not in cryo_ids

        readiness_res = client.get("/api/v1/national/predictions/readiness")
        assert readiness_res.status_code == 200
        models = readiness_res.json()
        assert len(models) == 10
        assert all(m["metrics_json"] is None for m in models)

        geo_res = client.get("/api/v1/national/geography/units", params={"q": "LGD-TEST-507"})
        assert geo_res.status_code == 200
        assert geo_res.json()["items"][0]["id"] == dist_id

        detail_res = client.get(f"/api/v1/national/geography/units/{dist_id}")
        assert detail_res.status_code == 200
        assert detail_res.json()["unit"]["name"] == "Test Chandrapur"
        assert detail_res.json()["geometry_geojson"] is not None

        bnd_res = client.get(
            "/api/v1/national/geography/boundaries",
            params={"level": "district", "state_name": "Test Maharashtra"},
        )
        assert bnd_res.status_code == 200
        assert bnd_res.json()["metadata"]["srid"] == "EPSG:4326"
        assert len(bnd_res.json()["features"]) >= 1

        # Z=6 tile covering 79.4E, 20.1N -> x=46, y=28
        mvt_res = client.get("/api/v1/national/geography/tiles/district/6/46/28.mvt")
        assert mvt_res.status_code == 200
        assert mvt_res.headers["content-type"] == "application/vnd.mapbox-vector-tile"
        assert len(mvt_res.content) > 0

        dis_detail = client.get(f"/api/v1/national/disasters/{dis_id}")
        assert dis_detail.status_code == 200
        assert dis_detail.json()["disaster"]["deaths"] is None  # NULL kept intact


def test_national_ingestion_dedup_conflict_rollback_and_rbac(
    integration_env: IntegrationTestEnv,
) -> None:
    _seed_national_test_fixtures(integration_env)
    manager = DatabaseManager(integration_env.settings)
    assert manager.session_factory is not None
    try:
        with manager.session_factory() as db:
            now = datetime.now(UTC)
            roles = [("nat_officer", "ddma_officer"), ("nat_viewer", "readonly_reviewer")]
            for uname, role in roles:
                if db.execute(
                    select(UserAccount).where(UserAccount.username == uname)
                ).scalar_one_or_none() is None:
                    db.add(
                        UserAccount(
                            username=uname,
                            email=f"{uname}@sentinel.test",
                            full_name=f"{uname} full",
                            role=role,
                            password_hash=hash_password("TestSecret#2027"),
                            is_active=True,
                            created_at=now,
                            updated_at=now,
                        )
                    )
            db.commit()
    finally:
        manager.dispose()

    auth_settings = Settings(
        _env_file=None,
        environment="test",
        database_url=integration_env.settings.database_url,
        auth_required=True,
        session_cookie_secure=False,
    )
    with TestClient(create_app(auth_settings)) as client:
        # Anonymous write is blocked (401)
        anon_stage = client.post(
            "/api/v1/national/ingestion/jobs/stage",
            json={
                "source_name": "Anon Test",
                "filename": "test.csv",
                "content_text": "event_name,hazard_id\nx,earthquake\n",
                "is_test_data": True,
            },
        )
        assert anon_stage.status_code == 401

        # Readonly reviewer login -> forbidden (403) on ingestion staging
        viewer_login = client.post(
            "/api/v1/auth/login",
            json={"username": "nat_viewer", "password": "TestSecret#2027"},
        )
        assert viewer_login.status_code == 200
        viewer_csrf = viewer_login.json()["csrf_token"]
        forbidden_stage = client.post(
            "/api/v1/national/ingestion/jobs/stage",
            headers={"X-CSRF-Token": viewer_csrf},
            json={
                "source_name": "Viewer Attempt",
                "filename": "test.csv",
                "content_text": "event_name,hazard_id\nx,earthquake\n",
                "is_test_data": True,
            },
        )
        assert forbidden_stage.status_code == 403

        # DDMA officer stages CSV: 1) new flood, 2) duplicate quake (conflict), 3) invalid hazard
        client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": viewer_csrf})
        off_login = client.post(
            "/api/v1/auth/login",
            json={"username": "nat_officer", "password": "TestSecret#2027"},
        )
        assert off_login.status_code == 200
        csrf = off_login.json()["csrf_token"]

        tag = uuid.uuid4().hex[:6]
        csv_body = (
            "event_name,hazard_id,start_date,latitude,longitude,severity,deaths,source_event_ref\n"
            f"Wardha Monsoon Spill 2024,riverine_flood,2024-08-12,20.20,79.30,high,,sdma-{tag}-1\n"
            f"Alt Quake Report,earthquake,2024-07-15,20.16,79.36,critical,12,sdma-{tag}-2\n"
            f"Bad Hazard Row,not_a_real_hazard,2024-07-15,20.1,79.3,medium,0,sdma-{tag}-3\n"
        )

        stage_res = client.post(
            "/api/v1/national/ingestion/jobs/stage",
            headers={"X-CSRF-Token": csrf},
            json={
                "source_name": "SDMA Test CSV",
                "filename": "sdma_events.csv",
                "content_text": csv_body,
                "is_test_data": False,
            },
        )
        assert stage_res.status_code == 201
        job = stage_res.json()
        assert job["total_records"] == 3
        assert job["invalid_records"] == 1
        assert job["deduplicated_records"] == 1
        job_id = job["id"]

        pub_res = client.post(
            f"/api/v1/national/ingestion/jobs/{job_id}/publish",
            headers={"X-CSRF-Token": csrf},
        )
        assert pub_res.status_code == 200
        pub_job = pub_res.json()
        assert pub_job["inserted_records"] == 1
        assert pub_job["deduplicated_records"] == 1
        assert pub_job["conflict_records"] == 1

        # Verify conflict flag raised on TEST-EQ-2024-01 while new event exists
        list_res = client.get("/api/v1/national/disasters", params={"q": "Wardha Monsoon Spill"})
        assert list_res.status_code == 200
        assert list_res.json()["total"] == 1
        spill_id = list_res.json()["items"][0]["id"]

        # Officer verifies the disaster record
        rev_res = client.post(
            f"/api/v1/national/disasters/{spill_id}/review",
            headers={"X-CSRF-Token": csrf},
            json={
                "verification_status": "VERIFIED",
                "confidence_level": "high",
                "reason": "Cross-checked with test SDMA gazette.",
            },
        )
        assert rev_res.status_code == 200
        assert rev_res.json()["verification_status"] == "VERIFIED"

        # Rollback cleans up exclusively inserted record
        rb_res = client.post(
            f"/api/v1/national/ingestion/jobs/{job_id}/rollback",
            headers={"X-CSRF-Token": csrf},
            json={"reason": "Rollback automated test publication"},
        )
        assert rb_res.status_code == 200
        assert rb_res.json()["status"] == "rolled_back"

        after_rb = client.get("/api/v1/national/disasters", params={"q": "Wardha Monsoon Spill"})
        assert after_rb.status_code == 200
        assert after_rb.json()["total"] == 0

        # Ensure data-quality endpoint reports clean totals without errors
        dq_res = client.get("/api/v1/national/data-quality")
        assert dq_res.status_code == 200
        assert "gaps" in dq_res.json()
        assert json.loads(dq_res.text)["missing_deaths_count"] >= 1


def test_national_incident_images_and_map_layers(
    integration_env: IntegrationTestEnv,
) -> None:
    """Verify incident imagery staging/verification/filters & India GIS layers."""
    _, dis_with_img = _seed_national_test_fixtures(integration_env)
    manager = DatabaseManager(integration_env.settings)
    assert manager.session_factory is not None
    no_img_id = uuid.uuid4()
    try:
        with manager.session_factory() as db:
            now = datetime.now(UTC)
            for uname, role in [
                ("nat_img_viewer", "readonly_reviewer"),
                ("nat_img_officer", "ddma_officer"),
            ]:
                if (
                    db.execute(
                        select(UserAccount).where(UserAccount.username == uname)
                    ).scalar_one_or_none()
                    is None
                ):
                    db.add(
                        UserAccount(
                            username=uname,
                            email=f"{uname}@sentinel.test",
                            full_name=f"{uname} full",
                            role=role,
                            password_hash=hash_password("TestSecret#2027"),
                            is_active=True,
                            created_at=now,
                            updated_at=now,
                        )
                    )
            db.add(
                HistoricalDisaster(
                    id=no_img_id,
                    event_code=f"TEST-EMPTY-IMG-{uuid.uuid4().hex[:6]}",
                    event_name="Unphotographed Test Monsoon Event",
                    hazard_id="riverine_flood",
                    hazard_category="hydrological",
                    hazard_subtype="Riverine flood",
                    state_name="Maharashtra",
                    location_accuracy="district_level_verified",
                    severity="moderate",
                    primary_source_org="SDMA",
                    verification_status="PARTIALLY_VERIFIED",
                    confidence_level="medium",
                    is_historical=True,
                    is_test_data=False,
                )
            )
            db.commit()
    finally:
        manager.dispose()

    auth_settings = Settings(
        _env_file=None,
        environment="test",
        database_url=integration_env.settings.database_url,
        auth_required=True,
    )
    app = create_app(auth_settings)
    with TestClient(app) as client:
        # 1. Serve Natural Earth clipped India GIS layers cleanly
        rivers = client.get("/api/v1/national/map/layers/rivers")
        assert rivers.status_code == 200
        assert rivers.json()["type"] == "FeatureCollection"
        assert len(rivers.json()["features"]) > 0
        roads_bbox = client.get(
            "/api/v1/national/map/layers/roads",
            params={"bbox": "77.0,18.0,81.0,22.0"},
        )
        assert roads_bbox.status_code == 200
        assert roads_bbox.json()["metadata"]["srid"] == "EPSG:4326"
        assert client.get("/api/v1/national/map/layers/invalid_layer").status_code == 404

        # 2. Events without images report image_count=0 and empty images array
        detail_empty = client.get(f"/api/v1/national/disasters/{no_img_id}")
        assert detail_empty.status_code == 200
        assert detail_empty.json()["disaster"]["image_count"] == 0
        assert detail_empty.json()["images"] == []

        # 3. Officer stages & verifies an image with explicit provenance classification
        target_id = str(dis_with_img)
        assert (
            client.post(
                f"/api/v1/national/disasters/{target_id}/images",
                json={
                    "filename": "unauth.jpg",
                    "source_url": "https://example.org/unauth.jpg",
                    "original_source": "Anon",
                    "publisher": "Anon",
                    "caption": "Should fail without auth",
                    "license": "CC0",
                    "attribution": "Anon",
                },
            ).status_code
            == 401
        )

        login_off = client.post(
            "/api/v1/auth/login",
            json={"username": "nat_img_officer", "password": "TestSecret#2027"},
        )
        assert login_off.status_code == 200
        csrf = login_off.json()["csrf_token"]

        staged = client.post(
            f"/api/v1/national/disasters/{target_id}/images",
            headers={"X-CSRF-Token": csrf},
            json={
                "filename": f"drill_{uuid.uuid4().hex[:6]}.jpg",
                "source_url": f"https://commons.wikimedia.org/wiki/File:Test_{uuid.uuid4().hex[:6]}.jpg",
                "original_source": "SDMA Field Survey",
                "publisher": "Maharashtra SDMA",
                "caption": "Verified field survey photograph of embankment inspection.",
                "license": "GODL-India",
                "attribution": "SDMA Field Survey Team",
                "is_test_data": True,
            },
        )
        assert staged.status_code == 201
        img_id = staged.json()["id"]
        assert staged.json()["verification_status"] == "UNVERIFIED"
        assert staged.json()["evidence_classification"] == "UNVERIFIED"

        verified = client.post(
            f"/api/v1/national/disasters/{target_id}/images/{img_id}/verify",
            headers={"X-CSRF-Token": csrf},
            json={
                "verification_status": "VERIFIED",
                "evidence_classification": "EVENT_VERIFIED",
                "evidence_confidence": "high",
                "reason": "Cross-verified date and geospatial coordinates.",
            },
        )
        assert verified.status_code == 200
        assert verified.json()["verification_status"] == "VERIFIED"
        assert verified.json()["evidence_classification"] == "EVENT_VERIFIED"

        with_imgs = client.get(
            "/api/v1/national/disasters",
            params={"has_images": True, "verified_images_only": True, "include_test_data": True},
        )
        assert with_imgs.status_code == 200
        assert any(
            it["id"] == target_id and it["image_count"] >= 1
            for it in with_imgs.json()["items"]
        )
