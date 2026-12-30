# SentinelAI Phase D.1 Operational Readiness Audit

**Audit Date:** 2026-12-30  
**Scope:** Single-agent verification of authentication, RBAC, PostgreSQL/PostGIS schema & concurrency safety, GIS operational overlays, observability, frontend usability, and real Chandrapur operational data readiness across the existing Phase A–D codebase (`HEAD 05a4b63` + uncommitted Phase A–D working tree).

---

## 1. Existing Implementation & Verified Functionality

Directly verified in source files:

1. **Authentication & Session Layer (`apps/api/app/core/auth.py`, `apps/api/app/modules/operations/auth_service.py`, `apps/api/app/api/v1/auth.py`):**
   - Passwords hashed with `hashlib.scrypt` (`N=16384`, `r=8`, `p=1`, random 16-byte salt) and verified via `hmac.compare_digest`.
   - Session & CSRF tokens generated via `secrets.token_urlsafe`, stored only as SHA-256 hex digests in `user_sessions`, delivered via `HttpOnly`, `SameSite=Lax` cookie (`sentinelai_session`) + double-submit `X-CSRF-Token` validation on state-changing HTTP methods (`POST`, `PUT`, `PATCH`, `DELETE`).
   - Server-side `expires_at` (`72h` TTL) and `revoked_at` enforcement; `/auth/logout` and user deactivation revoke active DB sessions.
   - Six-role `ROLE_PERMISSIONS` matrix enforced on backend via `require_permission(...)` across Phase D routers.
2. **Database Integrity & Concurrency (`apps/api/app/models/operations.py`, `apps/api/migrations/versions/0006_phase_d_operations_rbac.py`):**
   - 13 Phase D ORM tables with PostgreSQL UUID PKs, foreign keys, composite status indexes, GiST spatial indexes on `EPSG:32644` geometries (`incidents.geom`, `shelters.geom`, `response_resources.geom`, `road_closures.geom`), and `CheckConstraint` guards (`capacity >= 0`, `0 <= current_occupancy <= capacity`, unverified shelters blocked from `operational` status, positive `version >= 1`).
   - Database trigger `trg_audit_events_immutable` (`BEFORE UPDATE OR DELETE ON audit_events`) verified blocking SQL/ORM updates and deletes on `audit_events`.
   - Resource allocation (`resources_service.py`) locks requested rows in deterministic UUID order using `.with_for_update()`, returning `HTTP 409 Conflict` under concurrent contention (`test_concurrent_resource_assignment_prevents_double_allocation`).
3. **GIS & Digital Twin Integration (`apps/web/src/features/digital-twin/DigitalTwinMapCanvas.tsx`, `DigitalTwinConsoleView.tsx`):**
   - PostGIS stores geometries in `EPSG:32644` and projects via `ST_Transform(..., 4326)` / `pyproj` for GeoJSON output.
   - Phase D operational layers (`ops_incidents`, `ops_shelters`, `ops_resources`, `ops_closures`) render on MapLibre with explicit `verified` vs `unverified` markers, toggle checkboxes, and clickable links to entity detail routes.

---

## 2. Verified Security, Concurrency, Usability & Data Gaps Requiring Remediation

| ID | Severity | Component / File | Finding | Remediation Action |
| --- | :---: | --- | --- | --- |
| **AUD-S1** | **High** | `apps/api/app/modules/operations/overview_service.py:197` | `build_operations_overview` returned `recent_audit` events to any role with `operations:view` (including `field_responder` and `ngo_coordinator`, who are explicitly denied `GET /api/v1/audit`). | Gate `recent_audit` behind `actor_has_permission(actor.role, "audit:read")`; add integration test confirming `recent_audit == []` for responders/NGOs. |
| **AUD-S2** | **High** | `apps/api/app/api/v1/auth.py:136` | `GET /api/v1/auth/users` accepted `incidents:view`, exposing full staff email roster and active status to `readonly_reviewer`, `ngo_coordinator`, and `field_responder`. | Restrict full staff user listing to `assignments:create` or `auth:manage_users` and add an authenticated self-service roster / assignee view without leaking email addresses to unauthorized roles. |
| **AUD-S3** | **Medium** | `apps/api/app/api/v1/auth.py`, `auth_service.py` | Missing password rotation endpoints (`/auth/change-password` and admin `/auth/users/{id}/reset-password`) and login did not revoke any pre-existing stale session cookie in the incoming request. Also document/restrict production use of `scripts/bootstrap_ops_users.py`. | Add self-service password change (verifies current password, revokes other sessions, logs `auth.password_changed`) and admin reset endpoint (revokes all user sessions); revoke stale prior cookie during `/auth/login`; reject `scripts/bootstrap_ops_users.py` if unsafe default password is used outside local dev/test. |
| **AUD-S4** | **Medium** | `apps/api/app/core/auth.py:240`, `auth_service.py:55` | `LoginRateLimiter` keyed strictly by `ip:username` allows credential stuffing across multiple distinct usernames from a single source IP. | Add secondary per-IP sliding window limit alongside per-`ip:username` limit, emit structured warning logs + `auth.rate_limited` audit event on HTTP `429`, and document single-process memory boundary. |
| **AUD-C1** | **High** | `apps/api/app/modules/operations/incidents_service.py` | `update_incident`, `verify_incident`, `reject_incident`, `assign_incident_officer`, `transition_incident_status`, and `add_incident_note` used `db.get(Incident, ...)` without `SELECT ... FOR UPDATE`, creating a race window between read of `version` and commit; `add_incident_note` did not bump `version`. | Switch all incident write paths to `select(Incident).where(Incident.id == incident_id).with_for_update()` and increment `inc.version` + check `expected_version` consistently. |
| **AUD-V1** | **Medium** | `apps/api/app/schemas/operations.py`, `common.py` | Paired half-coordinates (`lon` without `lat` or vice versa), invalid non-point/non-valid GeoJSON geometries (`is_valid == False`), and unsafe `javascript:`/`data:` schemes in `evidence_references` were not explicitly rejected. | Enforce validator checks on paired coordinates, Shapely `is_valid` on geometries, safe `evidence_references` scheme sanitization, and verify test fixtures/XSS strings stay literal/escaped. |
| **AUD-O1** | **Medium** | `apps/api/app/core/auth.py`, `core/errors.py`, `resources_service.py` | Missing structured `logger.warning(...)` log events on auth failures, RBAC `403` denials, assignment/concurrency `409` failures, and import failures; readiness endpoint checks DB/PostGIS connectivity cleanly (`system.py`). | Emit structured JSON warning logs (with `request_id`, event category, safe entity/actor metadata — strictly zero passwords, tokens, API secrets, or citizen contacts). |
| **AUD-D1** | **Critical** | Operational Data Readiness | Zero validated CSV/GeoJSON ingestion pipeline exists for the 9 Chandrapur categories (shelters, ambulances, rescue boats, fire/rescue vehicles, medical facilities, rescue personnel, supplies, road closures, official control-room contacts). | Build migration `0007_phase_d1_imports_contacts`, backend CSV/GeoJSON validator + preview + explicit publish workflow (`/api/v1/operations/imports/*`, `/api/v1/operations/contacts`), `/imports` admin/officer UI console, and `docs/CHANDRAPUR_OPERATIONAL_DATA_REQUIREMENTS.md`. |
| **AUD-U1** | **Medium** | `apps/web/src/features/operations/*` | `IncidentsWorkspaceView`, `IncidentDetailView`, and `AssignmentsView` used native `window.prompt` / `window.confirm` popups, weakening keyboard focus restoration and screen-reader clarity; `OperationsOverviewView` lacked explicit stale/missing/unverified/synthetic isolation distinction. | Replace native dialogs with accessible inline confirmation/reason controls matching `design.md` (`ShelterOccupancyControl` pattern); add explicit Data Quality & Verification / Missing-Data panel to `/operations`. |

---

## 3. Data Availability Baseline (Chandrapur Pilot)

Verified against live PostGIS (`localhost:5432`, revision `0006_phase_d_ops_rbac`):
- **Geographic & Terrain Foundation Ready:** `1` district, `15` talukas, `1,886` localities (many marked `unreconciled_no_lgd` awaiting CAPTCHA-gated LGD CSV), `6,160` river segments, `4` station metadata records, `9,430` Rust D8 HAND & WorldCover feature rows.
- **Operational Tables Clean & Empty (Zero Fabricated Rows):** `incidents` = `0`, `shelters` = `0`, `response_resources` = `0`, `road_closures` = `0`, `response_assignments` = `0`, `user_accounts` = `6` local RBAC staff profiles.

---

## 4. Remediation Execution Priority

1. **Priority 1 (Database & Schema):** Migration `0007` adding `operational_import_batches` (staged preview payload, validation report JSON, duplicate summary, checksum, approval state) and `control_room_contacts` (explicitly marked real/missing provenance, emergency directory).
2. **Priority 2 (Security, Auth & Concurrency Hardening):** Fix `AUD-S1`, `AUD-S2`, `AUD-S3`, `AUD-S4`, `AUD-C1`, `AUD-V1`, and `AUD-O1`.
3. **Priority 3 (Operational Data Import Pipeline & Documentation):** Implement CSV/GeoJSON validation, Chandrapur bounding-box + CRS checks, duplicate detection, preview/approval endpoints, and publish `docs/CHANDRAPUR_OPERATIONAL_DATA_REQUIREMENTS.md`.
4. **Priority 4 (UI Accessibility Polish & Ops Data-Quality Indicators):** Replace remaining `window.prompt`/`window.confirm` calls, surface real/verified/unverified/missing/test-isolated status on `/operations`, and expose an Operational Data Import & Contacts Console (`/imports`) cleanly wired into `ConsoleShell`.
5. **Priority 5 (Synthetic 14-Step Disaster-Response Drill, Security Suite & Playwright E2E):** Implement deterministic clearly labelled synthetic drill (`is_test_data` / `[TEST DRILL]` isolation + cleanup), failure/security/XSS/CSRF/concurrency tests, Playwright E2E drill, and final verification reports.

