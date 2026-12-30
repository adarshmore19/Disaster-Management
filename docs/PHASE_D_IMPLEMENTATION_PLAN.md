# SentinelAI Phase D Implementation Plan
## Emergency Operations & Response Coordination

**Status:** Approved for Sequential Single-Agent Execution (Checkpoints 1–8)  
**Target Stack:** FastAPI + SQLAlchemy 2.x + GeoAlchemy2 + PostGIS 3.4 (`EPSG:32644` / `4326`) + Rust PyO3 (retained for computational geospatial kernels only) + Next.js 15 App Router + MapLibre GL JS + `design.md` + `motion/react`

---

## 1. Checkpoint 1 Audit Findings

- **Git & Baseline:** Clean Phase A–C working tree on `main`; Rust (`18/18`), Backend + PostGIS (`57/57`), Frontend Vitest (`18/18`), and `alembic check` (`0005_pred_digital_twin`) all passing.
- **Auth Baseline (`apps/api/app/core/auth.py`):** Currently supports `X-API-Key` / `Bearer` header comparison against `operator_api_key` and `admin_api_key`. Missing persistent user accounts, `scrypt` password hashing, HTTP-only sessions, CSRF protection, rate limiting, and the 6-role operational RBAC matrix.
- **CORS Gap (`apps/api/app/main.py`):** `allow_headers` lists `Authorization`, `Content-Type`, `X-Request-ID`; must add `X-API-Key` and `X-CSRF-Token` for cookie-authenticated cross-origin browser requests (`allow_credentials=True` is already enabled).
- **GIS Foundation:** PostGIS `districts`, `talukas`, `localities` (`1,886`), `river_segments` (`6,160`), `monitoring_stations` (`4`), and Phase C `/digital-twin` provide the spatial layer architecture cleanly extensible to Phase D operational layers (incidents, shelters, resources, road closures).
- **Rust Evaluation:** CRUD workflows, transactional row locks (`SELECT ... FOR UPDATE`), optimistic concurrency, and spatial `ST_AsGeoJSON` queries belong cleanly in Python + PostgreSQL/PostGIS; Rust stays dedicated to D8 HAND & graph/grid compute (`no CRUD rewrite in Rust`).

---

## 2. Database Design (`0006_phase_d_operations_rbac`)

New domain models in [`apps/api/app/models/operations.py`](../apps/api/app/models/operations.py):

1. **`user_accounts` & `user_sessions` (Module A):**
   - `user_accounts`: `id` (UUID), `username`, `email`, `full_name`, `role`, `organization`, `password_hash` (`hashlib.scrypt`), `is_active`, `created_at`, `updated_at`.
   - `user_sessions`: `id` (UUID), `user_id` FK, `token_hash` (SHA-256), `csrf_token_hash` (SHA-256), `expires_at`, `revoked_at`, `created_at`.
2. **`audit_events` (Module I):**
   - `id`, `actor_id`, `actor_role`, `action`, `entity_type`, `entity_id`, `previous_state` (JSONB), `new_state` (JSONB), `reason`, `request_id`, `metadata_json` (JSONB), `created_at`.
   - **DB-level immutability:** PostgreSQL trigger `trg_audit_events_immutable` (`BEFORE UPDATE OR DELETE`) raises exception on mutation attempts.
3. **`incidents` & `incident_history` (Module B):**
   - `Point` (`EPSG:32644`, GiST indexed), `locality_id` FK, `category`, `hazard_type`, `severity`, `status` (`draft | reported | under_review | verified | active | assigned | in_progress | resolved | closed | rejected`), `verification_status`, PII fields (`reporter_name`, `reporter_contact` redacted for unprivileged/public readers), `version` optimistic lock.
4. **`shelters` (Module C):**
   - `Point` (`EPSG:32644`, GiST indexed), `locality_id` FK, `capacity >= 0`, `0 <= current_occupancy <= capacity`, facility flags (`has_medical`, `has_water`, `has_food`, `has_electricity`), `operational_status` (`unverified | operational | limited_capacity | full | temporarily_closed`), `verification_status` (Check constraint preventing marking `unverified` as `operational`), `version`.
5. **`response_resources` & `resource_history` (Module D):**
   - Categories (`ambulance`, `rescue_vehicle`, `boat`, `medical_supplies`, `food_supplies`, `water_supplies`, `rescue_equipment`, `personnel`, `other`), `Point` (`EPSG:32644`) optional, `availability_status` (`available | reserved | assigned | deployed | unavailable | maintenance`), `assigned_incident_id`, `assigned_responder_id`, `version`. Allocation locks rows (`with_for_update()`) and rejects double-assignment with HTTP `409 Conflict`.
6. **`response_assignments`, `assignment_resources`, & `assignment_history` (Module E):**
   - Explicit officer-approved link between `incident_id`, optional `responder_id`, attached `resource_ids`, `priority`, and strict state machine (`pending -> accepted | declined | cancelled -> en_route -> on_scene -> in_progress -> completed`). Never auto-dispatched from ML scores.
7. **`road_closures` & `road_closure_history` (Module F):**
   - `Geometry("GEOMETRY", srid=32644, spatial_index=True)` (supports Point/LineString), `locality_id` FK, `status` (`reported | under_review | verified_closed | partially_closed | reopened | rejected`), `verification_status`, timestamps, evidence references, `version`. Never implies an unclosed road is safe.

---

## 3. RBAC & Security Matrix (Module A)

| Permission | `admin` | `ddma_officer` | `control_room_operator` | `field_responder` | `ngo_coordinator` | `readonly_reviewer` |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| `incidents:view` / `report` | ✓ | ✓ | ✓ | ✓ | ✓ (no PII) | ✓ (no PII) |
| `incidents:verify` / `assign` / `manage` | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ |
| `shelters:create` / `verify` | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ |
| `shelters:update_occupancy` | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| `resources:manage` / `assign` | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ |
| `assignments:create` / `cancel` | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ |
| `assignments:update_progress` | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ |
| `closures:report` / `reopen_verify` | ✓ / ✓ | ✓ / ✓ | ✓ / ✓ | ✓ / ✗ | ✓ / ✗ | ✗ / ✗ |
| `audit:read` | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ |
| `auth:manage_users` | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |

---

## 4. API Surface & Frontend Routes

- **Backend APIs (`/api/v1/`):**
  - `auth` (`/login`, `/logout`, `/me`, `/session`, `/users`)
  - `incidents` (CRUD, `/verify`, `/reject`, `/assign`, `/transition`, `/notes`, `/history`, `/geojson`)
  - `shelters` (CRUD, `/verify`, `/occupancy`, `/geojson`)
  - `resources` (CRUD, `/assign`, `/release`, `/history`, `/geojson`)
  - `assignments` (list, create, `/accept`, `/decline`, `/progress`, `/complete`, `/cancel`, `/history`)
  - `road-closures` (CRUD, `/verify`, `/reject`, `/reopen`, `/history`, `/geojson`)
  - `operations` (`/overview` live aggregated KPIs & recent activity — zero hardcoded counts)
  - `audit` (append-only paginated ledger + filter by actor/action/entity)
- **Frontend Routes (`apps/web/src/app/`, preserving `design.md`):**
  - `/operations` (Command overview + login/session bar), `/incidents`, `/incidents/[id]`, `/shelters`, `/resources`, `/assignments`, `/road-closures`, `/audit`, plus integrated Phase D operational layers on `/map` & `/digital-twin`!
- **Validation Strategy:** Rust `cargo test`, Python `ruff` + `mypy` + `alembic check` + `pytest` (including auth/RBAC 401/403, state transitions, optimistic lock & double-assignment `409` concurrency, DB audit immutability trigger, PII redaction), Vitest component/client suites, and Playwright live multi-step workflow + responsive Light/Dark/reduced-motion audit.

