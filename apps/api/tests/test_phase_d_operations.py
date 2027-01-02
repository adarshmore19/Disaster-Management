"""Comprehensive Phase D backend tests: RBAC, CSRF, concurrency, invariants, and audit."""

from __future__ import annotations

import concurrent.futures
import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from app.core.auth import ActorContext, hash_password, login_rate_limiter
from app.core.config import Settings
from app.db.session import DatabaseManager
from app.main import create_app
from app.models.operations import AuditEvent, UserAccount, UserSession
from tests.conftest import IntegrationTestEnv


def _make_auth_settings(base: Settings) -> Settings:
    return Settings(
        _env_file=None,
        environment="test",
        database_url=base.database_url,
        auth_required=True,
    )


def _seed_users(manager: DatabaseManager) -> dict[str, UserAccount]:
    assert manager.session_factory is not None
    now = datetime.now(UTC)
    specs = [
        ("admin_u", "admin@test.local", "Admin User", "admin"),
        ("officer_u", "officer@test.local", "DDMA Officer", "ddma_officer"),
        ("responder_a", "resp_a@test.local", "Responder Alpha", "field_responder"),
        ("responder_b", "resp_b@test.local", "Responder Beta", "field_responder"),
        ("ngo_u", "ngo@test.local", "NGO Partner", "ngo_coordinator"),
        ("viewer_u", "viewer@test.local", "Read Only Reviewer", "readonly_reviewer"),
    ]
    users: dict[str, UserAccount] = {}
    with manager.session_factory() as db:
        for uname, email, fname, role in specs:
            existing = db.scalar(select(UserAccount).where(UserAccount.username == uname))
            if existing is not None:
                users[uname] = existing
                continue
            u = UserAccount(
                id=uuid.uuid4(),
                username=uname,
                email=email,
                full_name=fname,
                role=role,
                organization="Chandrapur DDMA",
                password_hash=hash_password("SecretPass123!"),
                is_active=True,
                created_at=now,
                updated_at=now,
            )
            db.add(u)
            users[uname] = u
        db.commit()
        for uname in list(users):
            db.expunge(users[uname])
    return users


def _login_client(app: FastAPI, username: str) -> tuple[TestClient, str]:
    client = TestClient(app)
    res = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": "SecretPass123!"},
    )
    assert res.status_code == 200, res.text
    csrf = res.json()["csrf_token"]
    assert csrf
    return client, csrf


@pytest.mark.integration
def test_phase_d_auth_csrf_expiry_rate_limit_and_audit_immutability(
    integration_env: IntegrationTestEnv,
) -> None:
    settings = _make_auth_settings(integration_env.settings)
    manager = DatabaseManager(settings)
    users = _seed_users(manager)
    app = create_app(settings)

    anon = TestClient(app)
    assert anon.get("/api/v1/auth/me").status_code == 401
    assert anon.get("/api/v1/audit").status_code == 401
    assert anon.get("/api/v1/operations/contacts").status_code == 401
    assert anon.get("/api/v1/operations/imports").status_code == 401
    pub_ov = anon.get("/api/v1/operations/overview")
    assert pub_ov.status_code == 200
    assert pub_ov.json()["access_mode"] == "public_readonly"
    assert pub_ov.json()["recent_audit"] == []

    # Rate limit check on repeated bad password attempts.
    for _ in range(login_rate_limiter.max_attempts):
        bad = anon.post(
            "/api/v1/auth/login",
            json={"username": "officer_u", "password": "WrongPassword!"},
        )
        assert bad.status_code == 401
    throttled = anon.post(
        "/api/v1/auth/login",
        json={"username": "officer_u", "password": "WrongPassword!"},
    )
    assert throttled.status_code == 429
    login_rate_limiter.reset("testclient:officer_u")

    # Cookie + CSRF check.
    client, csrf = _login_client(app, "officer_u")
    assert client.get("/api/v1/auth/me").status_code == 200

    # Mutation without X-CSRF-Token must fail with 403.
    no_csrf = client.post(
        "/api/v1/incidents",
        json={
            "title": "CSRF Missing Check",
            "description": "Should be blocked",
            "category": "flooding",
        },
    )
    assert no_csrf.status_code == 403

    # Mutation with matching CSRF succeeds.
    ok_res = client.post(
        "/api/v1/incidents",
        headers={"X-CSRF-Token": csrf},
        json={
            "title": "Wardha Bank Breach",
            "description": "Water rising near Ballarpur bund.",
            "category": "flooding",
            "severity": "high",
            "lon": 79.35,
            "lat": 19.85,
            "reporter_name": "Ramesh Patil",
            "reporter_contact": "+91-9876543210",
        },
    )
    assert ok_res.status_code == 201

    # Expired session rejection.
    assert manager.session_factory is not None
    with manager.session_factory() as db:
        sess = db.scalar(
            select(UserSession)
            .where(UserSession.user_id == users["officer_u"].id)
            .order_by(UserSession.created_at.desc())
        )
        assert sess is not None
        sess.expires_at = datetime.now(UTC) - timedelta(minutes=5)
        db.commit()
    assert client.get("/api/v1/auth/me").status_code == 401

    # Fresh login -> logout revokes session.
    client2, csrf2 = _login_client(app, "admin_u")
    assert client2.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf2}).status_code == 200
    assert client2.get("/api/v1/auth/me").status_code == 401

    # DB immutability trigger forbids UPDATE / DELETE on audit_events.
    with manager.session_factory() as db:
        ev = db.scalar(select(AuditEvent).limit(1))
        assert ev is not None
        with pytest.raises(DBAPIError, match="append-only"):
            db.execute(
                text("UPDATE audit_events SET action = 'tampered' WHERE id = :id"),
                {"id": ev.id},
            )
        db.rollback()
        with pytest.raises(DBAPIError, match="append-only"):
            db.execute(text("DELETE FROM audit_events WHERE id = :id"), {"id": ev.id})
        db.rollback()

    manager.dispose()


@pytest.mark.integration
def test_phase_d_end_to_end_workflows_rbac_concurrency_and_invariants(
    integration_env: IntegrationTestEnv,
) -> None:
    settings = _make_auth_settings(integration_env.settings)
    manager = DatabaseManager(settings)
    users = _seed_users(manager)
    app = create_app(settings)

    admin_c, admin_csrf = _login_client(app, "admin_u")
    officer_c, officer_csrf = _login_client(app, "officer_u")
    resp_a_c, resp_a_csrf = _login_client(app, "responder_a")
    resp_b_c, resp_b_csrf = _login_client(app, "responder_b")
    ngo_c, ngo_csrf = _login_client(app, "ngo_u")
    viewer_c, viewer_csrf = _login_client(app, "viewer_u")

    # 1. Admin creates user; non-admin gets 403.
    assert (
        officer_c.post(
            "/api/v1/auth/users",
            headers={"X-CSRF-Token": officer_csrf},
            json={
                "username": "unauth_new",
                "email": "u@test.local",
                "full_name": "Blocked",
                "role": "readonly_reviewer",
                "password": "Password123!",
            },
        ).status_code
        == 403
    )
    extra_tag = uuid.uuid4().hex[:6]
    assert (
        admin_c.post(
            "/api/v1/auth/users",
            headers={"X-CSRF-Token": admin_csrf},
            json={
                "username": f"extra_{extra_tag}",
                "email": f"extra_{extra_tag}@test.local",
                "full_name": "Extra Viewer",
                "role": "readonly_reviewer",
                "password": "Password123!",
            },
        ).status_code
        == 201
    )

    # 2. Create incident with PII -> verify PII redaction for viewer & ngo -> lifecycle & 409 lock.
    inc_res = resp_a_c.post(
        "/api/v1/incidents",
        headers={"X-CSRF-Token": resp_a_csrf},
        json={
            "title": "Bamni Gauge Spillover",
            "description": "Low-lying ward approaching warning mark.",
            "category": "flooding",
            "severity": "critical",
            "lon": 79.31,
            "lat": 19.81,
            "reporter_name": "Citizen One",
            "reporter_contact": "+91-9999900000",
        },
    )
    assert inc_res.status_code == 201
    inc = inc_res.json()
    inc_id = inc["id"]
    assert inc["verification_status"] == "unverified"

    # Viewer cannot mutate (403) and cannot see reporter PII.
    assert (
        viewer_c.post(
            f"/api/v1/incidents/{inc_id}/verify",
            headers={"X-CSRF-Token": viewer_csrf},
            json={"expected_version": inc["version"]},
        ).status_code
        == 403
    )
    viewer_detail = viewer_c.get(f"/api/v1/incidents/{inc_id}").json()
    assert viewer_detail["reporter_name"] is None
    assert viewer_detail["reporter_contact"] is None

    # Field responder cannot verify (403).
    assert (
        resp_a_c.post(
            f"/api/v1/incidents/{inc_id}/verify",
            headers={"X-CSRF-Token": resp_a_csrf},
            json={"expected_version": inc["version"]},
        ).status_code
        == 403
    )

    # Assignment before verification fails (422).
    assert (
        officer_c.post(
            "/api/v1/assignments",
            headers={"X-CSRF-Token": officer_csrf},
            json={"incident_id": inc_id, "responder_id": str(users["responder_a"].id)},
        ).status_code
        == 422
    )

    # Invalid state transition fails (422).
    assert (
        officer_c.post(
            f"/api/v1/incidents/{inc_id}/transition",
            headers={"X-CSRF-Token": officer_csrf},
            json={"to_status": "closed", "expected_version": inc["version"]},
        ).status_code
        == 422
    )

    # Officer verifies incident.
    v_res = officer_c.post(
        f"/api/v1/incidents/{inc_id}/verify",
        headers={"X-CSRF-Token": officer_csrf},
        json={"note": "Confirmed by Wardha field patrol", "expected_version": inc["version"]},
    )
    assert v_res.status_code == 200
    assert v_res.json()["verification_status"] == "verified"

    # Stale version causes 409 Conflict.
    assert (
        officer_c.patch(
            f"/api/v1/incidents/{inc_id}",
            headers={"X-CSRF-Token": officer_csrf},
            json={"severity": "high", "expected_version": 1},
        ).status_code
        == 409
    )

    # 3. Shelter lifecycle & invariants.
    sh_res = officer_c.post(
        "/api/v1/shelters",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "name": "ZP School Relief Camp",
            "address": "Ballarpur Road, Chandrapur",
            "lon": 79.35,
            "lat": 19.86,
            "capacity": 100,
            "current_occupancy": 10,
            "facility_type": "school",
            "has_water": True,
            "has_food": True,
        },
    )
    assert sh_res.status_code == 201
    sh = sh_res.json()
    assert sh["operational_status"] == "unverified"

    # Unverified shelter cannot become operational directly (422).
    assert (
        officer_c.patch(
            f"/api/v1/shelters/{sh['id']}",
            headers={"X-CSRF-Token": officer_csrf},
            json={"operational_status": "operational", "expected_version": sh["version"]},
        ).status_code
        == 422
    )

    # Verify shelter, then occupancy exceeding capacity -> 422, occupancy == capacity -> full.
    sh_ver = officer_c.post(
        f"/api/v1/shelters/{sh['id']}/verify",
        headers={"X-CSRF-Token": officer_csrf},
        json={"operational_status": "operational", "expected_version": sh["version"]},
    ).json()
    assert sh_ver["verification_status"] == "verified"

    assert (
        ngo_c.post(
            f"/api/v1/shelters/{sh['id']}/occupancy",
            headers={"X-CSRF-Token": ngo_csrf},
            json={"current_occupancy": 120, "expected_version": sh_ver["version"]},
        ).status_code
        == 422
    )
    sh_full = ngo_c.post(
        f"/api/v1/shelters/{sh['id']}/occupancy",
        headers={"X-CSRF-Token": ngo_csrf},
        json={"current_occupancy": 100, "expected_version": sh_ver["version"]},
    ).json()
    assert sh_full["operational_status"] == "full"
    assert sh_full["available_capacity"] == 0

    # 4. Resource double-assignment prevention (409) & assignment lifecycle + resource auto-release.
    res_create = officer_c.post(
        "/api/v1/resources",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "name": "NDRF Motor Boat #1",
            "category": "boat",
            "quantity": 1,
            "unit": "vessel",
            "responsible_organization": "SDMA Chandrapur",
            "lon": 79.32,
            "lat": 19.83,
        },
    ).json()
    res_id = res_create["id"]

    asgn = officer_c.post(
        "/api/v1/assignments",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "incident_id": inc_id,
            "responder_id": str(users["responder_a"].id),
            "resource_ids": [res_id],
            "priority": "critical",
            "operational_notes": "Deploy to Bamni ward",
        },
    )
    assert asgn.status_code == 201
    asgn_data = asgn.json()

    # Second concurrent assignment using same resource returns 409 Conflict.
    dup_asgn = officer_c.post(
        "/api/v1/assignments",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "incident_id": inc_id,
            "responder_id": str(users["responder_b"].id),
            "resource_ids": [res_id],
        },
    )
    assert dup_asgn.status_code == 409

    # Wrong responder (B) cannot accept responder A's assignment (403).
    assert (
        resp_b_c.post(
            f"/api/v1/assignments/{asgn_data['id']}/accept",
            headers={"X-CSRF-Token": resp_b_csrf},
            json={"expected_version": asgn_data["version"]},
        ).status_code
        == 403
    )

    # Responder A accepts -> progresses -> completes -> resource automatically returns to available.
    acc = resp_a_c.post(
        f"/api/v1/assignments/{asgn_data['id']}/accept",
        headers={"X-CSRF-Token": resp_a_csrf},
        json={"expected_version": asgn_data["version"]},
    ).json()
    prog = resp_a_c.post(
        f"/api/v1/assignments/{asgn_data['id']}/progress",
        headers={"X-CSRF-Token": resp_a_csrf},
        json={"to_status": "on_scene", "expected_version": acc["version"]},
    ).json()
    comp = resp_a_c.post(
        f"/api/v1/assignments/{asgn_data['id']}/complete",
        headers={"X-CSRF-Token": resp_a_csrf},
        json={"reason": "Residents evacuated to camp", "expected_version": prog["version"]},
    ).json()
    assert comp["status"] == "completed"

    res_after = officer_c.get(f"/api/v1/resources/{res_id}").json()
    assert res_after["availability_status"] == "available"

    # 5. Road closure lifecycle + GeoJSON verification filter.
    rc = resp_a_c.post(
        "/api/v1/road-closures",
        headers={"X-CSRF-Token": resp_a_csrf},
        json={
            "road_identifier": "SH-264 Ballarpur Bridge",
            "reason": "Water over carriageway",
            "lon": 79.355,
            "lat": 19.845,
        },
    ).json()
    # Unverified closure excluded from default verified GeoJSON.
    assert len(viewer_c.get("/api/v1/road-closures/geojson").json()["features"]) == 0
    rc_v = officer_c.post(
        f"/api/v1/road-closures/{rc['id']}/verify",
        headers={"X-CSRF-Token": officer_csrf},
        json={"status": "verified_closed", "expected_version": rc["version"]},
    ).json()
    assert len(viewer_c.get("/api/v1/road-closures/geojson").json()["features"]) == 1
    rc_open = officer_c.post(
        f"/api/v1/road-closures/{rc['id']}/reopen",
        headers={"X-CSRF-Token": officer_csrf},
        json={"note": "Water receded, PWD inspected", "expected_version": rc_v["version"]},
    ).json()
    assert rc_open["status"] == "reopened"

    # 6. Live Overview & Audit Ledger check (Responder has no audit:read -> 403; Officer -> 200).
    ov = viewer_c.get("/api/v1/operations/overview").json()
    assert ov["incidents"]["total"] >= 1
    assert ov["shelters"]["verified"] >= 1
    assert ov["shelters"]["capacity"] >= 100
    assert ov["resources"]["available"] >= 1

    assert resp_a_c.get("/api/v1/audit").status_code == 403
    audit_res = officer_c.get("/api/v1/audit").json()
    assert audit_res["pagination"]["total"] >= 8
    manager.dispose()
    _ = ActorContext(actor_id="unused", role="admin", authenticated=True)


@pytest.mark.integration
def test_concurrent_resource_assignment_prevents_double_allocation(
    integration_env: IntegrationTestEnv,
) -> None:
    """Two simultaneous threads attaching the same resource must produce one 201 and one 409."""
    settings = _make_auth_settings(integration_env.settings)
    manager = DatabaseManager(settings)
    users = _seed_users(manager)
    app = create_app(settings)

    officer_c, officer_csrf = _login_client(app, "officer_u")
    admin_c, admin_csrf = _login_client(app, "admin_u")

    inc = officer_c.post(
        "/api/v1/incidents",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "title": "Concurrent Race Incident",
            "description": "Simultaneous resource contention check",
            "category": "flooding",
            "severity": "critical",
        },
    ).json()
    verified_inc = officer_c.post(
        f"/api/v1/incidents/{inc['id']}/verify",
        headers={"X-CSRF-Token": officer_csrf},
        json={"expected_version": inc["version"]},
    ).json()
    resource = officer_c.post(
        "/api/v1/resources",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "name": "Shared Boat Alpha",
            "category": "boat",
            "quantity": 1,
            "unit": "vessel",
            "responsible_organization": "DDMA Chandrapur",
        },
    ).json()

    barrier = threading.Barrier(2)

    def _race_assign(client: TestClient, csrf: str, responder_id: str) -> int:
        barrier.wait(timeout=5.0)
        resp = client.post(
            "/api/v1/assignments",
            headers={"X-CSRF-Token": csrf},
            json={
                "incident_id": verified_inc["id"],
                "responder_id": responder_id,
                "resource_ids": [resource["id"]],
                "priority": "critical",
            },
        )
        return int(resp.status_code)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_race_assign, officer_c, officer_csrf, str(users["responder_a"].id))
        f2 = pool.submit(_race_assign, admin_c, admin_csrf, str(users["responder_b"].id))
        statuses = sorted([f1.result(timeout=15), f2.result(timeout=15)])

    assert statuses == [201, 409]
    manager.dispose()


@pytest.mark.integration
def test_public_read_only_operations_redaction_and_citizen_report(
    integration_env: IntegrationTestEnv,
) -> None:
    """Verify unauthenticated public Operations read-only access, PII redaction & citizen report."""
    from app.core.auth import public_report_rate_limiter

    public_report_rate_limiter._attempts.clear()
    public_report_rate_limiter._ip_attempts.clear()
    settings = _make_auth_settings(integration_env.settings)
    manager = DatabaseManager(settings)
    users = _seed_users(manager)
    app = create_app(settings)

    officer_c, officer_csrf = _login_client(app, "officer_u")
    # Seed draft incident (must stay hidden publicly) + reported incident with PII.
    draft_inc = officer_c.post(
        "/api/v1/incidents",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "title": "Internal Draft Sensor Check",
            "description": "Draft report not for public release",
            "category": "flooding",
            "status": "draft",
            "reporter_name": "Secret Draft Officer",
        },
    )
    assert draft_inc.status_code == 201

    rep_inc = officer_c.post(
        "/api/v1/incidents",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "title": "Public Flood Waterlogging Alert",
            "description": "Knee-deep water near Ballarpur riverfront.",
            "category": "waterlogging",
            "severity": "high",
            "lon": 79.35,
            "lat": 19.85,
            "reporter_name": "Private Citizen Name",
            "reporter_contact": "+91-9999988888",
        },
    ).json()
    ver_inc = officer_c.post(
        f"/api/v1/incidents/{rep_inc['id']}/verify",
        headers={"X-CSRF-Token": officer_csrf},
        json={"expected_version": rep_inc["version"]},
    ).json()

    # Create unverified + verified shelters and resource + assignment + closure.
    unver_sh = officer_c.post(
        "/api/v1/shelters",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "name": "Unverified Internal Shelter Draft",
            "address": "Private Lot",
            "capacity": 40,
            "current_occupancy": 0,
            "accessibility_notes": "Internal gate code 4421",
        },
    )
    assert unver_sh.status_code == 201

    ver_sh = officer_c.post(
        "/api/v1/shelters",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "name": "Public Civic School Shelter",
            "address": "Civil Lines Ward",
            "lon": 79.30,
            "lat": 19.96,
            "capacity": 120,
            "current_occupancy": 20,
            "accessibility_notes": "Sensitive side corridor key",
        },
    ).json()
    officer_c.post(
        f"/api/v1/shelters/{ver_sh['id']}/verify",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "verification_status": "verified",
            "operational_status": "operational",
            "expected_version": ver_sh["version"],
        },
    )

    res_obj = officer_c.post(
        "/api/v1/resources",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "name": "NDRF Rescue Boat Team",
            "category": "boat",
            "quantity": 2,
            "unit": "boats",
            "current_location_text": "Confidential Armory Yard B",
            "lon": 79.31,
            "lat": 19.94,
            "responsible_organization": "SDMA / NDRF",
        },
    ).json()
    asgn = officer_c.post(
        "/api/v1/assignments",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "incident_id": ver_inc["id"],
            "responder_id": str(users["responder_a"].id),
            "resource_ids": [res_obj["id"]],
            "priority": "high",
            "operational_notes": "Confidential radio channel Alpha-7",
        },
    )
    assert asgn.status_code == 201

    rc_unver = officer_c.post(
        "/api/v1/road-closures",
        headers={"X-CSRF-Token": officer_csrf},
        json={
            "road_identifier": "Unverified Backroad Spur",
            "reason": "Unverified citizen rumor",
            "status": "reported",
        },
    )
    assert rc_unver.status_code == 201

    anon = TestClient(app)

    # 1. Public Overview succeeds with India scope and zero audit leak.
    ov = anon.get("/api/v1/operations/overview")
    assert ov.status_code == 200
    ov_json = ov.json()
    assert ov_json["access_mode"] == "public_readonly"
    assert ov_json["geographic_scope"]["country"] == "India"
    assert ov_json["recent_audit"] == []
    assert ov_json["shelters"]["unverified"] == 0

    # 2. Public incidents hide drafts and strip PII.
    inc_list = anon.get("/api/v1/incidents")
    assert inc_list.status_code == 200
    titles = [it["title"] for it in inc_list.json()["items"]]
    assert "Internal Draft Sensor Check" not in titles
    pub_row = next(it for it in inc_list.json()["items"] if it["id"] == ver_inc["id"])
    assert pub_row["reporter_name"] is None
    assert pub_row["reporter_contact"] is None

    # 3. Public shelters hide unverified shelters & private accessibility/verifier notes.
    sh_list = anon.get("/api/v1/shelters")
    assert sh_list.status_code == 200
    sh_names = [s["name"] for s in sh_list.json()["items"]]
    assert "Unverified Internal Shelter Draft" not in sh_names
    assert "Public Civic School Shelter" in sh_names
    pub_sh = next(s for s in sh_list.json()["items"] if s["id"] == ver_sh["id"])
    assert pub_sh["verified_by"] is None
    assert pub_sh["accessibility_notes"] is None

    # 4. Public resources redact stockpile geojson and responder ID.
    res_list = anon.get("/api/v1/resources")
    assert res_list.status_code == 200
    pub_res = next(r for r in res_list.json()["items"] if r["id"] == res_obj["id"])
    assert pub_res["geometry"] is None
    assert pub_res["assigned_responder_id"] is None
    assert "Confidential Armory" not in (pub_res["current_location_text"] or "")
    res_geo = anon.get("/api/v1/resources/geojson")
    assert res_geo.status_code == 200
    assert res_geo.json()["features"] == []
    assert res_geo.json()["metadata"]["restricted_locations_redacted"] is True

    # 5. Public assignments hide responder identity & private operational notes.
    asgn_list = anon.get("/api/v1/assignments")
    assert asgn_list.status_code == 200
    pub_asgn = asgn_list.json()["items"][0]
    assert pub_asgn["responder_id"] is None
    assert pub_asgn["responder_name"] is None
    assert pub_asgn["operational_notes"] is None

    # 6. Public road closures exclude unverified reports.
    rc_list = anon.get("/api/v1/road-closures")
    assert rc_list.status_code == 200
    assert all(c["verification_status"] == "verified" for c in rc_list.json()["items"])

    # 7. Public citizen submission always creates unverified/reported + mutations remain protected.
    pub_submit = anon.post(
        "/api/v1/incidents/public-report",
        json={
            "title": "Public Citizen Flood Sighting",
            "description": "Approach road submerged near Wardha culvert.",
            "category": "flooding",
            "hazard_type": "riverine_flood",
            "severity": "moderate",
            "lon": 79.33,
            "lat": 19.89,
        },
    )
    assert pub_submit.status_code == 201
    created = pub_submit.json()
    assert created["status"] == "reported"
    assert created["verification_status"] == "unverified"
    assert created["source"] == "citizen_public_portal"

    # Official incident creation, verify, assignment remain auth-protected.
    unauth_inc = anon.post(
        "/api/v1/incidents",
        json={"title": "Blocked", "description": "Must fail", "category": "flooding"},
    )
    assert unauth_inc.status_code == 401
    unauth_verify = anon.post(
        f"/api/v1/incidents/{ver_inc['id']}/verify",
        json={"expected_version": 1},
    )
    assert unauth_verify.status_code == 401
    assert anon.get("/api/v1/audit").status_code == 401

    # Public report rate limiter triggers after window cap (6 requests -> 7th returns 429).
    for i in range(5):
        r = anon.post(
            "/api/v1/incidents/public-report",
            json={
                "title": f"Rate limit probe #{i}",
                "description": "Repeated public report test payload.",
                "category": "other_emergency",
            },
        )
        assert r.status_code == 201
    blocked = anon.post(
        "/api/v1/incidents/public-report",
        json={
            "title": "Rate limit overflow check",
            "description": "Should exceed per-IP sliding limit.",
            "category": "other_emergency",
        },
    )
    assert blocked.status_code == 429
    public_report_rate_limiter._attempts.clear()
    public_report_rate_limiter._ip_attempts.clear()
    manager.dispose()
