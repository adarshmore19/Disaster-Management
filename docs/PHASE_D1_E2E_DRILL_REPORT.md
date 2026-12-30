# SentinelAI Phase D.1 End-to-End Chandrapur Flood Drill Report

**Date:** 2026-12-30  
**Scope:** Automated backend 14-step disaster-response integration drill (`apps/api/tests/test_phase_d1_readiness.py`) + live Playwright browser E2E workflow against fresh Next.js (`127.0.0.1:3010`) and FastAPI (`127.0.0.1:8010`, `AUTH_REQUIRED=true`) servers backed by live PostGIS `127.0.0.1:5432` (Alembic revision `0007_phase_d1_imports_contacts`).  
**Fixture Isolation Policy:** All drill incidents, shelters, resources, import batches, and closures were explicitly labelled as synthetic drill fixtures (`is_test_data=true` or `[E2E DRILL]` / `[TEST DRILL]`) and purged cleanly from the live operational tables after browser verification without mutating append-only `audit_events`.

---

## 1. Backend 14-Step Integration Drill & Failure Matrix (`test_phase_d1_readiness.py`)

Executed in `pytest` (`test_d1_end_to_end_14_step_chandrapur_flood_drill_and_isolation`):

1. **Step 1 — Citizen Report Submission:** `field_responder` creates synthetic `is_test_data=true` flooding incident near Bamni gauge (`79.352, 19.849`). Starts `verification_status="unverified"`, `status="reported"`.
2. **Step 2 — Isolation Check:** `GET /api/v1/operations/overview` keeps `incidents.total` unchanged while incrementing `data_quality.excluded_test_incidents` by `1`.
3. **Failure Check — Unverified Assignment Blocked:** Dispatching responder against `unverified` incident returns `HTTP 422`.
4. **Failure Check — Unauthorized Verification Blocked:** `readonly_reviewer` calling `/verify` returns `HTTP 403`.
5. **Step 3 — Control-Room Triage:** `control_room_operator` transitions incident `reported -> under_review` with optimistic `expected_version`.
6. **Step 4 — Officer Verification:** `ddma_officer` verifies incident (`verification_status="verified"`, `status="verified"`).
7. **Failure Check — Synthetic/Real Mixing Blocked:** Attaching a non-test resource (`is_test_data=false`) to a `is_test_data=true` incident returns `HTTP 422`.
8. **Steps 5–6 — Authorized Dispatch + Concurrency Guard:** Officer dispatches `field_responder` + test rescue boat (`201`); duplicate concurrent allocation of the same boat returns `HTTP 409 Conflict`.
9. **Step 7 — Invalid Assignment Transition Blocked:** Jumping directly from `pending -> on_scene` before accepting returns `HTTP 422`.
10. **Step 8 — Responder Progress Lifecycle:** Responder progresses `accept -> en_route -> on_scene -> in_progress`.
11. **Steps 9–10 — Road Closure & Role Guard:** Responder reports Bamni Culvert closure (`reported`); `readonly_reviewer` verify attempt returns `HTTP 403`; `ddma_officer` verifies closure (`verified_closed`).
12. **Step 11 — Incident Field Note & Optimistic Locking:** Responder appends log note (increments `version`); stale `PATCH /incidents/{id}` with old `expected_version` returns `HTTP 409`.
13. **Step 12 — Assignment Completion & Automatic Resource Release:** Responder completes operation; resource automatically returns to `availability_status="available"`.
14. **Steps 13–14 — Resolution & Audit Verification:** Officer transitions `resolved -> closed`; `history` holds `>= 5` transition rows and append-only `audit_events` holds `>= 4` immutable events (`BEFORE UPDATE OR DELETE` trigger active).

---

## 2. Two-Stage CSV / GeoJSON Import Drill (`test_d1_csv_geojson_import_preview_validation_duplicates_and_approval`)

- Staged 4-row shelter CSV (`EPSG:4326`) containing `1` valid row, `1` intra-file duplicate, `1` swapped `(lat, lon)` coordinate row `(19.85, 79.35)` flagged `"outside Chandrapur bounds"`, and `1` negative capacity `-5`. Verified `valid_rows == 2`, `invalid_rows == 2`, `duplicate_rows == 1`.
- Confirmed staged rows do **not** appear in `/api/v1/shelters` prior to officer approval; `readonly_reviewer` approval returns `HTTP 403`; `ddma_officer` approval publishes rows and a duplicate approve returns `HTTP 409`.
- Confirmed production `GET /api/v1/shelters` excludes `is_test_data=true` unless `include_test_data=true` is passed.
- Verified `EPSG:32644` GeoJSON `FeatureCollection` road closure (`326000, 2195000 -> 326800, 2195500`) transforms cleanly to `EPSG:4326` on API output, and undated `control_room_contacts` without phone remain `verification_status="unverified"` with `phone_number=None`.

---

## 3. Live Playwright Browser E2E Verification (`http://localhost:3010` -> `http://localhost:8010`)

Verified across 13 automated steps (`tag=myaewck2`, `dialogTriggered=false`, `pageErrors=[]`, `badResponses=[]` — zero HTTP 5xx responses):

1. `/operations` anonymous load + `ddma_officer` cookie/CSRF sign-in in Control-Room Dark mode.
2. Operational Light / Dark theme switching checked visually via screenshots (`d1-operations-dark.png`, `d1-operations-light.png`).
3. `/imports`: staged invalid/swapped-coordinate CSV -> validation banner `"outside Chandrapur bounds"` displayed -> approved `1` valid row -> verified shelter visible on `/shelters` (`UNVERIFIED` because `last_verified_at` was omitted; `VERIFIED SHELTERS` KPI remained `0 / 0`, proving no silent auto-verification).
4. `/incidents` & `/incidents/[id]`: inline **Reject** form (`Confirm Reject`) and **Verify Incident** completed with **zero** `window.prompt` or `window.confirm` browser dialogs (`dialogTriggered=false`).
5. `/resources` & `/assignments`: created rescue boat, selected officer-verified incident + responder roster (`field_responder` from `/auth/responders`, omitting user emails) + boat, dispatched assignment.
6. `/road-closures` & `/audit`: reported & verified road closure (`verified_closed`), verified append-only entries in `/audit`.
7. `/digital-twin`: confirmed WebGL MapLibre canvas (`width > 0, height > 0`), 7/12 core evidence layers + Phase D operational toggles (`Incidents`, `Shelters`, `Resources`, `Road Closures`).
8. **Responder RBAC & Session Security:** Signed in as `field_responder`; confirmed `/api/v1/operations/overview` returned `recent_audit == []` and `"No audit events recorded yet."` card text; navigating directly to `/audit` rendered permission-restricted state; accepted assignment.
9. **Responsive `390x844` + Reduced Motion + Logout:** Initial `390x844` capture detected horizontal overflow from un-wrapped header badge & CSS grid cards without `min-w-0`; patched `ConsoleShell.tsx` and `OperationsOverviewView.tsx`, rebuilt `:3010`, and re-verified `scrollWidth === 390` (`overflow: false`) on both `/operations` and `/digital-twin` under `reducedMotion: "reduce"`. Sign-out invalidated session immediately (`GET /api/v1/auth/me -> HTTP 401`).
10. Post-drill cleanup removed temporary `[E2E DRILL ...]`, `Valid Staging ...`, and `[TEST ...]` rows from live PostGIS operational tables (`Cleaned incidents=10 resources=4 shelters=5 closures=3 batches=7 contacts=0`).

