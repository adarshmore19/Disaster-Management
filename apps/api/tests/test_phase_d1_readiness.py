"""Phase D.1 operational readiness, security hardening, CSV/GeoJSON import & 14-step drill."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.auth import hash_password, login_rate_limiter
from app.core.config import Settings
from app.db.session import DatabaseManager
from app.main import create_app
from app.models.operations import AuditEvent, UserAccount
from tests.conftest import IntegrationTestEnv


def _auth_settings(base: Settings) -> Settings:
    return Settings(
        _env_file=None,
        environment="test",
        database_url=base.database_url,
        auth_required=True,
    )


def _ensure_users(manager: DatabaseManager) -> dict[str, UserAccount]:
    assert manager.session_factory is not None
    now = datetime.now(UTC)
    specs = [
        ("d1_admin", "d1_admin@test.local", "D1 Admin", "admin"),
        ("d1_officer", "d1_officer@test.local", "D1 DDMA Officer", "ddma_officer"),
        ("d1_operator", "d1_operator@test.local", "D1 Control Operator", "control_room_operator"),
        ("d1_responder", "d1_responder@test.local", "D1 Field Responder", "field_responder"),
        ("d1_ngo", "d1_ngo@test.local", "D1 NGO Liaison", "ngo_coordinator"),
        ("d1_reviewer", "d1_reviewer@test.local", "D1 Read Reviewer", "readonly_reviewer"),
    ]
    out: dict[str, UserAccount] = {}
    with manager.session_factory() as db:
        for uname, email, fname, role in specs:
            existing = db.scalar(select(UserAccount).where(UserAccount.username == uname))
            if existing is not None:
                existing.password_hash = hash_password("InitialPass!2026")
                existing.is_active = True
                existing.updated_at = now
                out[uname] = existing
                continue
            u = UserAccount(
                id=uuid.uuid4(),
                username=uname,
                email=email,
                full_name=fname,
                role=role,
                organization="Chandrapur DDMA",
                password_hash=hash_password("InitialPass!2026"),
                is_active=True,
                created_at=now,
                updated_at=now,
            )
            db.add(u)
            out[uname] = u
        db.commit()
    return out


def _login(
    app: FastAPI, username: str, password: str | None = None
) -> tuple[TestClient, str]:
    c = TestClient(app)
    r = c.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password or "InitialPass!2026"},
    )
    assert r.status_code == 200, r.text
    csrf = r.json()["csrf_token"]
    assert csrf
    return c, csrf


@pytest.mark.integration
def test_d1_security_hardening_rbac_leak_rotation_ratelimit_xss(
    integration_env: IntegrationTestEnv,
) -> None:
    """Verify AUD-S1..S4, AUD-V1, SQLi/XSS defenses, and password rotation revocation."""
    login_rate_limiter._attempts.clear()
    login_rate_limiter._ip_attempts.clear()
    settings = _auth_settings(integration_env.settings)
    manager = DatabaseManager(settings)
    users = _ensure_users(manager)
    app = create_app(settings)

    admin_c, admin_csrf = _login(app, "d1_admin")
    officer_c, officer_csrf = _login(app, "d1_officer")
    resp_c, resp_csrf = _login(app, "d1_responder")
    ngo_c, _ngo_csrf = _login(app, "d1_ngo")
    rev_c, _rev_csrf = _login(app, "d1_reviewer")

    # AUD-S1: field_responder & ngo_coordinator do NOT receive recent_audit on /operations/overview.
    assert resp_c.get("/api/v1/audit").status_code == 403
    assert ngo_c.get("/api/v1/audit").status_code == 403
    resp_ov = resp_c.get("/api/v1/operations/overview")
    ngo_ov = ngo_c.get("/api/v1/operations/overview")
    assert resp_ov.status_code == 200
    assert ngo_ov.status_code == 200
    assert resp_ov.json()["recent_audit"] == []
    assert ngo_ov.json()["recent_audit"] == []

    # ddma_officer & readonly_reviewer retain audit:read.
    assert officer_c.get("/api/v1/audit").status_code == 200
    assert rev_c.get("/api/v1/audit").status_code == 200

    # AUD-S2: readonly_reviewer/field_responder/ngo_coordinator denied /auth/users & /responders.
    for unpriv in (resp_c, ngo_c, rev_c):
        assert unpriv.get("/api/v1/auth/users").status_code == 403
        assert unpriv.get("/api/v1/auth/responders").status_code == 403
    roster_resp = officer_c.get("/api/v1/auth/responders")
    assert roster_resp.status_code == 200
    assert all("email" not in row for row in roster_resp.json())

    # AUD-S3: Self-service password change revokes OTHER sessions; admin reset revokes all.
    resp_second, _ = _login(app, "d1_responder")
    rot_res = resp_c.post(
        "/api/v1/auth/change-password",
        headers={"X-CSRF-Token": resp_csrf},
        json={
            "current_password": "InitialPass!2026",
            "new_password": "RotatedPass!2026",
        },
    )
    assert rot_res.status_code == 200
    assert int(rot_res.json()["revoked_other_sessions"]) >= 1
    assert resp_second.get("/api/v1/auth/me").status_code == 401
    assert resp_c.get("/api/v1/auth/me").status_code == 200

    # Admin reset revokes ALL active sessions for responder, then restores InitialPass.
    adm_rst = admin_c.post(
        f"/api/v1/auth/users/{users['d1_responder'].id}/reset-password",
        headers={"X-CSRF-Token": admin_csrf},
        json={"new_password": "InitialPass!2026", "reason": "Drill reset"},
    )
    assert adm_rst.status_code == 200
    assert resp_c.get("/api/v1/auth/me").status_code == 401

    # AUD-S4: Per-IP rate limit triggers 429 even across different usernames from same IP.
    spray_c = TestClient(app)
    statuses = [
        spray_c.post(
            "/api/v1/auth/login",
            json={"username": f"spray_user_{i}", "password": "BadPassword!1"}
        ).status_code
        for i in range(25)
    ]
    assert 429 in statuses
    login_rate_limiter._attempts.clear()
    login_rate_limiter._ip_attempts.clear()

    # AUD-V1: Half-coordinates, unsafe javascript: URI, & invalid geometry blocked 422; SQLi safe.
    assert (
        officer_c.post(
            "/api/v1/incidents",
            headers={"X-CSRF-Token": officer_csrf},
            json={
                "title": "Half Coords Blocked",
                "description": "Missing lat must fail",
                "category": "flooding",
                "lon": 79.35,
            },
        ).status_code
        == 422
    )
    assert (
        officer_c.post(
            "/api/v1/incidents",
            headers={"X-CSRF-Token": officer_csrf},
            json={
                "title": "XSS URI Blocked",
                "description": "Unsafe javascript URI must be rejected",
                "category": "flooding",
                "evidence_references": ["javascript:alert(1)"],
            },
        ).status_code
        == 422
    )
    assert (
        officer_c.post(
            "/api/v1/road-closures",
            headers={"X-CSRF-Token": officer_csrf},
            json={
                "road_identifier": "Bowtie Road",
                "reason": "Self-intersecting polygon must fail topology check",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]],
                },
            },
        ).status_code
        == 422
    )
    sqli_list = officer_c.get("/api/v1/incidents", params={"search": "'; DROP TABLE incidents; --"})
    assert sqli_list.status_code == 200
    manager.dispose()


@pytest.mark.integration
def test_d1_csv_geojson_import_preview_validation_duplicates_and_approval(
    integration_env: IntegrationTestEnv,
) -> None:
    """Validate 2-stage CSV/GeoJSON import: CRS bounds, errors, duplicates, & explicit publish."""
    settings = _auth_settings(integration_env.settings)
    manager = DatabaseManager(settings)
    _ensure_users(manager)
    app = create_app(settings)

    officer_c, officer_csrf = _login(app, "d1_officer")
    rev_c, rev_csrf = _login(app, "d1_reviewer")
    tag = uuid.uuid4().hex[:8]
    base_prod_shelters = officer_c.get("/api/v1/shelters").json()["pagination"]["total"]
    base_all_shelters = officer_c.get(
        "/api/v1/shelters", params={"include_test_data": True}
    ).json()["pagination"]["total"]

    # Stage shelter CSV with: 1 valid row, 1 intra-file duplicate, 1 swapped lon/lat row, 1 bad cap.
    shelter_csv = "\n".join(
        [
            "name,address,capacity,current_occupancy,facility_type,has_water,lon,lat",
            f"D1 Valid Camp {tag},Ballarpur Wardha Rd,200,0,school,true,79.35,19.85",
            f"D1 Valid Camp {tag},Ballarpur Wardha Rd,200,0,school,true,79.35,19.85",
            f"D1 Swapped Coords {tag},Warora Main Rd,100,0,school,true,19.85,79.35",
            f"D1 Bad Cap {tag},Mul Rd,-5,0,school,true,79.67,20.07",
        ]
    )
    prev_res = officer_c.post(
        "/api/v1/operations/imports/preview",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "category": "shelters",
            "source_format": "csv",
            "filename": f"test_chandrapur_shelters_{tag}.csv",
            "source_organization": "DDMA Test Fixture",
            "input_crs": "EPSG:4326",
            "last_verified_at": "2026-12-30T10:00:00Z",
            "is_test_data": True,
            "content": shelter_csv,
        },
    )
    assert prev_res.status_code == 201, prev_res.text
    batch = prev_res.json()
    assert batch["status"] == "previewed"
    assert batch["total_rows"] == 4
    assert batch["valid_rows"] == 2
    assert batch["invalid_rows"] == 2
    assert batch["duplicate_rows"] == 1
    assert any("outside Chandrapur bounds" in e["message"] for e in batch["validation_errors"])

    # Staged batch MUST NOT yet appear in shelters list.
    assert (
        officer_c.get("/api/v1/shelters", params={"include_test_data": True}).json()["pagination"][
            "total"
        ]
        == base_all_shelters
    )

    # Readonly reviewer cannot approve batch (403).
    assert (
        rev_c.post(
            f"/api/v1/operations/imports/{batch['id']}/approve",
            headers={"X-CSRF-Token": rev_csrf},
            json={},
        ).status_code
        == 403
    )

    # Officer explicitly approves batch -> publishes test shelter rows; 2nd approve returns 409.
    app_res = officer_c.post(
        f"/api/v1/operations/imports/{batch['id']}/approve",
        headers={"X-CSRF-Token": officer_csrf},
        json={"approval_note": "Verified CSV schema and coordinates"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "published"
    assert (
        officer_c.post(
            f"/api/v1/operations/imports/{batch['id']}/approve",
            headers={"X-CSRF-Token": officer_csrf},
            json={},
        ).status_code
        == 409
    )

    # Production query excludes is_test_data by default; include_test_data=true shows published.
    assert officer_c.get("/api/v1/shelters").json()["pagination"]["total"] == base_prod_shelters
    all_shelters_res = officer_c.get(
        "/api/v1/shelters", params={"include_test_data": True, "page_size": 100}
    ).json()
    assert all_shelters_res["pagination"]["total"] == base_all_shelters + 2
    new_test_shelters = [s for s in all_shelters_res["items"] if tag in s["name"]]
    assert len(new_test_shelters) == 2
    assert all(
        s["is_test_data"] is True and s["verification_status"] == "verified"
        for s in new_test_shelters
    )

    # Stage & approve EPSG:32644 GeoJSON road closure FeatureCollection + Contacts missing phone.
    geojson_fc = json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[326000, 2195000], [326800, 2195500]],
                    },
                    "properties": {
                        "road_identifier": f"[TEST DRILL] SH-264 UTM {tag}",
                        "reason": "Flood approach check in UTM 44N",
                    },
                }
            ],
        }
    )
    rc_prev = officer_c.post(
        "/api/v1/operations/imports/preview",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "category": "road_closures",
            "source_format": "geojson",
            "filename": f"utm_closures_{tag}.geojson",
            "source_organization": "PWD Chandrapur Test",
            "input_crs": "EPSG:32644",
            "is_test_data": True,
            "content": geojson_fc,
        },
    ).json()
    assert rc_prev["valid_rows"] == 1
    assert officer_c.post(
        f"/api/v1/operations/imports/{rc_prev['id']}/approve",
        headers={"X-CSRF-Token": officer_csrf},
        json={},
    ).status_code == 200

    # Undated contact without phone stays unverified with phone_number=None.
    c_prev = officer_c.post(
        "/api/v1/operations/imports/preview",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "category": "control_room_contacts",
            "source_format": "csv",
            "filename": f"contacts_missing_phone_{tag}.csv",
            "source_organization": "DDMA Roster",
            "input_crs": "EPSG:4326",
            "is_test_data": True,
            "content": (
                f"organization,role_title,phone_number\n"
                f"Mul Tahsil EOC {tag},Night Officer,\n"
            ),
        },
    ).json()
    assert c_prev["valid_rows"] == 1
    assert (
        officer_c.post(
            f"/api/v1/operations/imports/{c_prev['id']}/approve",
            headers={"X-CSRF-Token": officer_csrf},
            json={},
        ).status_code
        == 200
    )
    test_contacts = officer_c.get(
        "/api/v1/operations/contacts", params={"include_test_data": True}
    ).json()["items"]
    matched_contact = next(
        c for c in test_contacts if c["organization"] == f"Mul Tahsil EOC {tag}"
    )
    assert matched_contact["phone_number"] is None
    assert matched_contact["verification_status"] == "unverified"
    manager.dispose()


@pytest.mark.integration
def test_d1_end_to_end_14_step_chandrapur_flood_drill_and_isolation(
    integration_env: IntegrationTestEnv,
) -> None:
    """Execute complete 14-step synthetic disaster-response drill + failure checks + isolation."""
    settings = _auth_settings(integration_env.settings)
    manager = DatabaseManager(settings)
    users = _ensure_users(manager)
    app = create_app(settings)

    officer_c, officer_csrf = _login(app, "d1_officer")
    op_c, op_csrf = _login(app, "d1_operator")
    resp_c, resp_csrf = _login(app, "d1_responder")
    rev_c, rev_csrf = _login(app, "d1_reviewer")
    tag = uuid.uuid4().hex[:8]
    base_ov = op_c.get("/api/v1/operations/overview").json()

    # Seed 1 test resource & 1 real production resource to verify non-mixing guard.
    test_boat = officer_c.post(
        "/api/v1/resources",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "name": f"[TEST DRILL {tag}] NDRF Boat 1",
            "category": "boat",
            "quantity": 1,
            "unit": "vessel",
            "responsible_organization": "NDRF Drill Unit",
            "lon": 79.35,
            "lat": 19.85,
            "is_test_data": True,
        },
    ).json()
    real_boat = officer_c.post(
        "/api/v1/resources",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "name": f"[TEST NON-TEST GUARD {tag}] Boat",
            "category": "boat",
            "quantity": 1,
            "unit": "vessel",
            "responsible_organization": "DDMA Chandrapur",
            "is_test_data": False,
        },
    ).json()

    # Step 1: Citizen report submitted (test fixture).
    inc = resp_c.post(
        "/api/v1/incidents",
        headers={"X-CSRF-Token": resp_csrf},
        json={
            "title": f"[TEST DRILL {tag}] Wardha Gauge Bund Overflow",
            "description": "Hypothetical drill report of water crossing bund at Bamni.",
            "category": "flooding",
            "severity": "critical",
            "lon": 79.352,
            "lat": 19.849,
            "source": "citizen_report",
            "reporter_name": "Drill Citizen 1",
            "reporter_contact": "+91-00000-00000",
            "is_test_data": True,
        },
    ).json()
    inc_id = inc["id"]
    assert inc["is_test_data"] is True
    assert inc["verification_status"] == "unverified"

    # Step 2: Control room reviews list & sees zero leakage in production overview.
    prod_ov = op_c.get("/api/v1/operations/overview").json()
    assert prod_ov["incidents"]["total"] == base_ov["incidents"]["total"]
    assert (
        prod_ov["data_quality"]["excluded_test_incidents"]
        == base_ov["data_quality"]["excluded_test_incidents"] + 1
    )

    # Failure checks: unverified incident assignment (422) and unauthorized verify (403).
    assert (
        officer_c.post(
            "/api/v1/assignments",
            headers={"X-CSRF-Token": officer_csrf},
            json={"incident_id": inc_id, "responder_id": str(users["d1_responder"].id)},
        ).status_code
        == 422
    )
    assert (
        rev_c.post(
            f"/api/v1/incidents/{inc_id}/verify",
            headers={"X-CSRF-Token": rev_csrf},
            json={"expected_version": inc["version"]},
        ).status_code
        == 403
    )

    # Step 3: Operator moves incident reported -> under_review.
    under_rev = op_c.post(
        f"/api/v1/incidents/{inc_id}/transition",
        headers={"X-CSRF-Token": op_csrf},
        json={"to_status": "under_review", "expected_version": inc["version"]},
    ).json()

    # Step 4: Officer verifies incident.
    verified_inc = officer_c.post(
        f"/api/v1/incidents/{inc_id}/verify",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "note": "[TEST DRILL] Confirmed by field patrol",
            "expected_version": under_rev["version"],
        },
    ).json()
    assert verified_inc["verification_status"] == "verified"

    # Step 5 & Failure check: mixing real boat into test drill incident rejected 422.
    assert (
        officer_c.post(
            "/api/v1/assignments",
            headers={"X-CSRF-Token": officer_csrf},
            json={
                "incident_id": inc_id,
                "responder_id": str(users["d1_responder"].id),
                "resource_ids": [real_boat["id"]],
            },
        ).status_code
        == 422
    )

    # Step 6: Officer dispatches test boat + responder.
    asgn = officer_c.post(
        "/api/v1/assignments",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "incident_id": inc_id,
            "responder_id": str(users["d1_responder"].id),
            "resource_ids": [test_boat["id"]],
            "priority": "critical",
        },
    ).json()

    # Failure check: duplicate resource allocation rejected 409.
    assert (
        officer_c.post(
            "/api/v1/assignments",
            headers={"X-CSRF-Token": officer_csrf},
            json={
                "incident_id": inc_id,
                "responder_id": str(users["d1_officer"].id),
                "resource_ids": [test_boat["id"]],
            },
        ).status_code
        == 409
    )

    # Step 7 & Failure check: Invalid assignment transition rejected 422; then Accept.
    assert (
        resp_c.post(
            f"/api/v1/assignments/{asgn['id']}/progress",
            headers={"X-CSRF-Token": resp_csrf},
            json={"to_status": "on_scene", "expected_version": asgn["version"]},
        ).status_code
        == 422
    )
    a1 = resp_c.post(
        f"/api/v1/assignments/{asgn['id']}/accept",
        headers={"X-CSRF-Token": resp_csrf},
        json={"expected_version": asgn["version"]},
    ).json()

    # Step 8: Responder progresses en_route -> on_scene -> in_progress.
    a2 = resp_c.post(
        f"/api/v1/assignments/{asgn['id']}/progress",
        headers={"X-CSRF-Token": resp_csrf},
        json={"to_status": "en_route", "expected_version": a1["version"]},
    ).json()
    a3 = resp_c.post(
        f"/api/v1/assignments/{asgn['id']}/progress",
        headers={"X-CSRF-Token": resp_csrf},
        json={"to_status": "on_scene", "expected_version": a2["version"]},
    ).json()
    a4 = resp_c.post(
        f"/api/v1/assignments/{asgn['id']}/progress",
        headers={"X-CSRF-Token": resp_csrf},
        json={"to_status": "in_progress", "expected_version": a3["version"]},
    ).json()

    # Step 9 & 10: Road closure reported -> reviewer blocked 403 -> officer verifies closure.
    rc = resp_c.post(
        "/api/v1/road-closures",
        headers={"X-CSRF-Token": resp_csrf},
        json={
            "road_identifier": "[TEST DRILL] Bamni Culvert",
            "reason": "Simulated flood approach water",
            "lon": 79.351,
            "lat": 19.848,
            "is_test_data": True,
        },
    ).json()
    assert (
        rev_c.post(
            f"/api/v1/road-closures/{rc['id']}/verify",
            headers={"X-CSRF-Token": rev_csrf},
            json={"status": "verified_closed", "expected_version": rc["version"]},
        ).status_code
        == 403
    )
    officer_c.post(
        f"/api/v1/road-closures/{rc['id']}/verify",
        headers={"X-CSRF-Token": officer_csrf},
        json={"status": "verified_closed", "expected_version": rc["version"]},
    )

    # Step 11: Incident note updates version; stale update gets 409.
    cur_inc = officer_c.get(f"/api/v1/incidents/{inc_id}").json()
    noted = resp_c.post(
        f"/api/v1/incidents/{inc_id}/notes",
        headers={"X-CSRF-Token": resp_csrf},
        json={
            "note": "[TEST DRILL] Evacuation perimeter secured",
            "expected_version": cur_inc["version"],
        },
    ).json()
    assert noted["version"] == cur_inc["version"] + 1
    assert (
        officer_c.patch(
            f"/api/v1/incidents/{inc_id}",
            headers={"X-CSRF-Token": officer_csrf},
            json={"severity": "high", "expected_version": cur_inc["version"]},
        ).status_code
        == 409
    )

    # Step 12: Responder completes operation -> resource released automatically.
    a_done = resp_c.post(
        f"/api/v1/assignments/{asgn['id']}/complete",
        headers={"X-CSRF-Token": resp_csrf},
        json={"reason": "[TEST DRILL] Operation complete", "expected_version": a4["version"]},
    ).json()
    assert a_done["status"] == "completed"
    rel_res = officer_c.get(f"/api/v1/resources/{test_boat['id']}").json()
    assert rel_res["availability_status"] == "available"

    # Step 13: Officer resolves & closes incident.
    resolved = officer_c.post(
        f"/api/v1/incidents/{inc_id}/transition",
        headers={"X-CSRF-Token": officer_csrf},
        json={"to_status": "resolved", "expected_version": noted["version"]},
    ).json()
    closed = officer_c.post(
        f"/api/v1/incidents/{inc_id}/transition",
        headers={"X-CSRF-Token": officer_csrf},
        json={"to_status": "closed", "expected_version": resolved["version"]},
    ).json()
    assert closed["status"] == "closed"

    # Step 14: Auditor inspects immutable audit ledger & full incident transition history.
    assert len(closed["history"]) >= 5
    assert manager.session_factory is not None
    with manager.session_factory() as db:
        ev_count = db.scalars(
            select(AuditEvent).where(AuditEvent.entity_id == str(inc_id))
        ).all()
        assert len(ev_count) >= 4
    manager.dispose()
