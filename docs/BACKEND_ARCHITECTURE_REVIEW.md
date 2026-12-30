# Backend Architecture & Platform Review

**Project:** District Flood Action Console (Phase 1 pilot for Chandrapur District, Maharashtra; long-term multi-hazard/multi-region expansion vision historically referred to as *SentinelAI* — see [`INFO.md`](./INFO.md))  
**Scope:** Full architectural, code-quality, database, API, and scalability review of `apps/api/` and its CI/infrastructure configuration.  
**Verification Basis:** Direct inspection of source files, Alembic migrations, `pyproject.toml`, `.github/workflows/backend-ci.yml`, `docker-compose.yml`, project docs, and read-only execution of `ruff`, `mypy`, and `pytest -m "not integration"`.

---

## 1. Executive Summary

The committed backend baseline (Phases 0, 1.1, and 1.2) is a disciplined **FastAPI + synchronous SQLAlchemy 2.0 + PostgreSQL/PostGIS (`EPSG:32644`) modular monolith**. All committed Python files pass `ruff check`, `mypy --strict`, and all 22 unit tests cleanly, backed by a well-isolated PostGIS integration suite in CI.

However, the workspace currently contains **6 uncommitted Phase 1.3 hydrometeorology files** (`app/models/hydrometeorology.py` and `app/modules/hydrometeorology/*`) that **break static checks, cannot be imported at runtime, have no Alembic migration, and are not wired into the API router**:
- `ruff check .` fails with **198 errors** (all 198 in the 6 uncommitted hydrometeorology files).
- `mypy .` (`strict = true`) fails with **53 errors across 6 files** (all 53 in the 6 uncommitted hydrometeorology files).
- Importing the hydrometeorology modules fails immediately on missing `app.db.session.async_session`, missing `get_data_source`, missing `h5py`/`xarray` dependencies, and undefined symbols (`uuid`, `Optional`, `distinct`, `District`, `FloodEvent`, `insert`, `update`).
- `app/models/hydrometeorology.py` defines `UUID` foreign keys pointing at `Integer` primary keys on `localities`, `monitoring_stations`, and `districts`—a DDL-level blocker that PostgreSQL will reject.

Beyond Phase 1.3 quarantine/remediation, the platform needs targeted structural hardening before Phase 1.4+ (Forecasts, Impact Modeling, LLM Report Intake, Prioritization, Assignments, Replay): **server-side authentication/RBAC + audit logging**, **explicit transaction boundaries**, **N+1 and heavy-geometry query fixes**, **standardized sync DB execution**, and **clean consolidation of module boundaries**. It should **remain a modular monolith** on FastAPI + PostgreSQL/PostGIS and explicitly reject premature microservices, distributed queues, or multi-region schema churn during Phase 1.

---

## 2. Current Architecture

### 2.1 Repository Layout & Exact Files

```text
apps/api/
├── alembic.ini
├── pyproject.toml
├── uv.lock
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 0001_enable_postgis.py
│       ├── 0002_chandrapur_gis_foundation.py
│       └── 0003_quality_features_attribution.py
├── scripts/
│   └── seed_integration_db.py
├── tests/
│   ├── conftest.py
│   ├── integration_fixtures.py
│   ├── test_config.py
│   ├── test_db_integration.py
│   ├── test_errors.py
│   ├── test_geography_api_integration.py
│   ├── test_geography_validation_and_reconciliation.py
│   ├── test_health_and_readiness.py
│   └── test_phase1_2_quality_and_features.py
└── app/
    ├── main.py                              # FastAPI factory, CORS, request-ID middleware
    ├── core/
    │   ├── config.py                        # Pydantic BaseSettings + secure prod validators
    │   ├── errors.py                        # Sanitized HTTP/validation/500 ErrorResponse handlers
    │   └── logging.py                       # JSON formatter + request_id_ctx ContextVar
    ├── db/
    │   ├── base.py                          # DeclarativeBase + explicit constraint naming convention
    │   └── session.py                       # Sync DatabaseManager + get_db() dependency
    ├── api/v1/
    │   ├── router.py                        # Mounts system + geography routers under /api/v1
    │   ├── system.py                        # GET /health, GET /ready
    │   └── geography.py                     # 13 GIS/reconciliation endpoints under /geography
    ├── models/
    │   ├── __init__.py                      # Exports Base, DataSource, and geography models
    │   ├── data_source.py                   # DataSource provenance table (UUID PK)
    │   ├── geography.py                     # District, Taluka, Locality, RiverSegment, MonitoringStation,
    │   │                                    # RasterDataset, LgdReconciliationRun/Decision, LocalityFeature
    │   └── hydrometeorology.py              # [UNCOMMITTED] 6 models, not imported in __init__.py
    ├── schemas/
    │   ├── system.py                        # HealthResponse, ReadinessResponse, ErrorResponse
    │   └── geography.py                     # GeoJSON FeatureCollection, PaginationMeta, Detail/LGD schemas
    ├── services/
    │   └── health.py                        # Liveness & PostGIS readiness builders
    └── modules/
        ├── geography/                       # Implemented Phase 1.1 & 1.2 GIS/LGD/feature logic
        │   ├── data_source_registry.py
        │   ├── feature_extraction.py
        │   ├── geometry_utils.py
        │   ├── ingest.py
        │   ├── lgd_service.py
        │   ├── queries.py
        │   ├── raster_utils.py
        │   ├── reconciliation.py
        │   └── river_attribution.py
        ├── hydrometeorology/                # [UNCOMMITTED] Broken Phase 1.3 router + 4 adapters
        │   ├── __init__.py
        │   ├── ingest_gpm_imerg.py
        │   ├── ingest_hydrology.py
        │   ├── ingest_rainfall.py
        │   └── ingest_satellite.py
        ├── districts/__init__.py            # Empty placeholder
        ├── flood_impact/__init__.py         # Empty placeholder
        ├── forecasts/__init__.py            # Empty placeholder
        ├── observations/__init__.py         # Empty placeholder
        ├── priority_assessments/__init__.py # Empty placeholder
        ├── reports/__init__.py              # Empty placeholder
        ├── resources/__init__.py            # Empty placeholder
        └── shelters/__init__.py             # Empty placeholder
```

### 2.2 Runtime Dependencies (`apps/api/pyproject.toml`)

- **Python:** `>=3.12,<3.13`
- **Production dependencies:** `alembic>=1.14.0`, `fastapi>=0.115.0`, `geoalchemy2>=0.15.2`, `geopandas>=1.0.1`, `psycopg[binary]>=3.2.0`, `pydantic>=2.9.0`, `pydantic-settings>=2.6.0`, `rasterio>=1.4.0`, `sqlalchemy>=2.0.35`, `uvicorn[standard]>=0.32.0`.
- **Dev dependency group:** `httpx>=0.27.0`, `mypy>=1.13.0`, `pytest>=8.3.0`, `ruff>=0.8.0`.
- **Transitive packages used directly in `app/modules/geography/*`:** `numpy`, `pandas`, `pyproj`, `shapely` (installed via `geopandas`/`rasterio`, not explicitly declared in `[project].dependencies`).

### 2.3 Execution Model, Endpoints, Error Envelope & Middleware

- **Architecture style:** Single FastAPI modular monolith (`create_app()` in `app/main.py`) with lifespan-managed `DatabaseManager` stored on `app.state.db_manager`.
- **Sync SQLAlchemy + FastAPI `def` endpoints:** `DatabaseManager` creates a synchronous SQLAlchemy `Engine` (`create_engine` with `psycopg` v3, `pool_pre_ping=True`, `pool_size=5`, `max_overflow=10`, `connect_timeout=3`) and `sessionmaker[Session]`. All committed routes in `app/api/v1/system.py` and `app/api/v1/geography.py` are synchronous `def` handlers using `db: Session = Depends(get_db)`, which FastAPI automatically runs in its AnyIO worker threadpool.
- **Middleware:**
  - `CORSMiddleware` configured from validated `Settings.cors_origins` (wildcard `*` rejected when `environment == "production"`).
  - HTTP `request_context_middleware` (`async def`) assigns/propagates `X-Request-ID` via `request_id_ctx` (`ContextVar`), measures `duration_ms`, and logs structured JSON via `app/core/logging.py`.
- **Error envelope (`app/core/errors.py` & `app/schemas/system.py`):**
  - `StarletteHTTPException`, `RequestValidationError` (422), and unhandled `Exception` (500) all return `ErrorResponse`:
    ```json
    {
      "error": {
        "code": "http_404 | validation_error | internal_server_error",
        "message": "...",
        "request_id": "<uuid>",
        "details": [...]
      }
    }
    ```
  - Internal tracebacks and DB credentials are suppressed from client responses.
- **Committed API surface (`/api/v1`):**
  - `GET /api/v1/health` — process liveness, `operational_mode`, `emergency_number` (`"112"`).
  - `GET /api/v1/ready` — executes `SELECT 1` and `SELECT PostGIS_Version()`; returns `200` (`ready`) or `503` (`degraded` / `unavailable`).
  - `GET /api/v1/geography/districts`, `GET /districts/{district_id}`
  - `GET /api/v1/geography/localities`, `GET /localities/{locality_id}`, `GET /localities/{locality_id}/features`
  - `GET /api/v1/geography/rivers`
  - `GET /api/v1/geography/stations`
  - `GET /api/v1/geography/data-sources`
  - `GET /api/v1/geography/rasters`
  - `GET /api/v1/geography/reconciliation/summary`, `GET /reconciliation/decisions`, `POST /reconciliation/lgd-csv`, `POST /reconciliation/decisions/{decision_id}`, `GET /reconciliation/report`

### 2.4 Database, Migrations & CI Setup

- **Database:** PostgreSQL 16 + PostGIS 3.4 (`postgis/postgis:16-3.4` in `docker-compose.yml` and CI).
- **Migrations:** 3 linear Alembic revisions (`0001_enable_postgis` → `0002_chandrapur_gis_foundation` → `0003_quality_features_attr`). `migrations/env.py` reads `DATABASE_URL` from `Settings`, sets `target_metadata = Base.metadata` with `NAMING_CONVENTION`, and excludes PostGIS system tables (`spatial_ref_sys`, `topology`, `layer`).
- **Tests & CI (`.github/workflows/backend-ci.yml`):**
  - Job 1 (`lint-typecheck-unit`): `ruff check .`, `mypy .`, `pytest -m "not integration" -v`.
  - Job 2 (`postgis-integration`): spins up `postgis:16-3.4`, runs `alembic upgrade head`, seeds deterministic synthetic EPSG:32644 fixtures (`scripts/seed_integration_db.py`), and runs `pytest -m integration -v` (5 integration tests across `test_db_integration.py` and `test_geography_api_integration.py`).
  - Locally, `tests/conftest.py` protects non-synthetic dev databases by auto-provisioning a sibling `<db>_test` database if `districts` already contains real data.

---

## 3. Weaknesses & Critical Defects

### 3.1 Observed Verification Snapshot (Read-Only Run)

| Check | Result on Current Working Tree | Scope Breakdown |
|---|---|---|
| `uv run --directory apps/api ruff check .` | **FAILED (198 errors)** | All 198 errors are in the 6 uncommitted Phase 1.3 files (`__init__.py`: 67, `models/hydrometeorology.py`: 47, `ingest_hydrology.py`: 27, `ingest_rainfall.py`: 25, `ingest_gpm_imerg.py`: 18, `ingest_satellite.py`: 14). **0 errors** in committed files. |
| `uv run --directory apps/api mypy .` | **FAILED (53 errors in 6 files)** | All 53 errors are in the 6 uncommitted Phase 1.3 files (`ingest_rainfall.py`: 14, `ingest_hydrology.py`: 11, `__init__.py`: 10, `ingest_gpm_imerg.py`: 8, `models/hydrometeorology.py`: 5, `ingest_satellite.py`: 5). **0 errors** across the other 56 checked files. |
| `uv run --directory apps/api pytest -m "not integration" -v` | **22 passed, 5 deselected (3 warnings)** | Integration tests (`-m integration`) were not run here because no live PostGIS instance was targeted; unit tests do not import the uncommitted `hydrometeorology` package. |

### 3.2 Critical Defects in Uncommitted Phase 1.3 (`hydrometeorology`)

1. **Non-existent `async_session` & Sync/Async Architecture Mismatch:**
   - Every file in `app/modules/hydrometeorology/` imports `from app.db.session import async_session` and types sessions as `AsyncSession`. `app/db/session.py` only provides synchronous `DatabaseManager` and `get_db() -> Generator[Session, None, None]` over `psycopg`. No `AsyncEngine`, `async_session`, or `asyncpg` driver exists. Importing any hydrometeorology module raises `ImportError`.
2. **PostgreSQL Foreign Key Type Mismatch (DDL Blocker):**
   - In `app/models/geography.py`, `District.id`, `Taluka.id`, `Locality.id`, and `MonitoringStation.id` are `Integer` primary keys.
   - In `app/models/hydrometeorology.py`, `WeatherObservation.locality_id` (L45–49), `HydrologicalObservation.monitoring_station_id` (L95–99), and `FloodEvent.district_id` (L152–156) declare `UUID(as_uuid=True)` foreign keys referencing those `Integer` columns. PostgreSQL will reject table creation with an incompatible-type FK error.
3. **Broken SQLAlchemy Mappers & Missing Migration / Model Registration:**
   - `app/models/__init__.py` does not import `app/models/hydrometeorology.py`, so `Base.metadata` and Alembic are unaware of all 6 tables (`weather_observations`, `hydrological_observations`, `flood_events`, `flood_event_evidence`, `satellite_scenes`, `data_ingestion_runs`). No migration `0004_*` exists.
   - `WeatherObservation.data_source`, `HydrologicalObservation.data_source`, and `SatelliteScene.data_source` declare `back_populates="..."` targeting relationships that do not exist on `app/models/data_source.py`. `FloodEventEvidence.flood_event` declares `back_populates="evidence"` with no `evidence` relationship on `FloodEvent`. SQLAlchemy mapper initialization fails.
   - `Mapped[Optional[Float]]`, `Mapped[Boolean]`, and `Mapped[JSONB]` pass SQLAlchemy type classes as Python type annotations instead of `float | None`, `bool`, and `dict[str, Any]`.
4. **Flawed Uniqueness Constraints:**
   - `HydrologicalObservation` (`uq_hydro_observation_source_time_type`) constrains `(data_source_id, observation_time, measurement_type)`, omitting `monitoring_station_id`. Two CWC stations under one `DataSource` at the same timestamp will fail with a unique violation.
   - `WeatherObservation` (`uq_weather_observation_source_date_locality`) includes nullable `locality_id` without `postgresql_nulls_not_distinct=True`.
   - `FloodEvent` (`uq_flood_event_name_source`) includes mutable `JSONB` `source_references` in a B-tree unique constraint.
5. **Broken Ingestion Logic, Missing Dependencies & Security Risks:**
   - **Router unwired & runtime `NameError`s:** `app/modules/hydrometeorology/__init__.py` is never mounted in `app/api/v1/router.py`, mixes router definitions into `app/modules/`, and references undefined `ingest_imd_rainfall`, `ingest_cwc_gauge_data`, `insert`, `update`. All four `ingest_*.py` files omit `import uuid` (`F821`); `ingest_hydrology.py` also omits `distinct`, `District`, `FloodEvent`, `batch_size`; `ingest_rainfall.py` and `ingest_gpm_imerg.py` import nonexistent `get_data_source` from `data_source_registry.py`.
   - **Missing packages:** `ingest_gpm_imerg.py` imports `h5py` and `xarray`, neither of which is in `pyproject.toml` or installed in `.venv`.
   - **Wrong column/attribute names:** `ingest_hydrology.py` accesses `MonitoringStation.station_identifier` (model has `station_code`) and inserts `"event_id"` into `FloodEvent` (no such column); `__init__.py` L97 reads `HydrologicalObservation.validation_status` (model has `verification_status`) and constructs `DataSource` without required `file_checksum` (`NOT NULL`).
   - **Dangling background task with closed request session:** `__init__.py` L250 and L303 pass request-scoped `db` into `asyncio.create_task(...)` (without holding a reference, `RUF006`) after returning the HTTP response; the session closes when the request ends, causing race/closed-session errors.
   - **Unauthenticated arbitrary filesystem path probing:** `POST /ingest/rainfall` and `POST /ingest/hydrology` accept raw `file_path: str` with no auth check and return `404` if missing, exposing a local file-existence oracle and arbitrary file read surface.
   - **GeoPandas/CRS bugs & event-loop blocking:** `ingest_rainfall.py` passes EPSG:4326 degree coordinates `[78.54, 19.20, 80.25, 20.99]` to `gdf.clip(box=..., crs="EPSG:32644")` (`box`/`crs` are invalid kwargs for `GeoDataFrame.clip`), uses `gpd.sjoin(..., op="within")` (`op` removed in GeoPandas 1.0 in favor of `predicate`), passes raw `GeoAlchemy2` `WKBElement`s directly into `gpd.GeoDataFrame` instead of `to_shape(...)`, hardcodes `/ 1821`, and runs blocking `pandas`/`h5py`/`xarray`/`geopandas` calls inside `async def`. `ingest_gpm_imerg.py` L158 tiles `lat` by `len(lat)` instead of `len(lon)` in `_load_netcdf` and leaks open NetCDF datasets.
   - **Unbounded reads & broken key lookups:** `GET /rainfall`, `/hydrology`, `/flood-events`, `/satellite-scenes` have no pagination (`limit`/`offset`) and load every `Locality`/`MonitoringStation`/`District` row (including MultiPolygon WKB geometries) just to build `{id: name}` dicts, then look them up using `str(obs.locality_id)` (which always misses non-string keys and returns `None`).
6. **Documentation Drift:**
   - [`HASE_1_3_ACCEPTANCE_REPORT.md`](./HASE_1_3_ACCEPTANCE_REPORT.md) reports "ACCEPTED_WITH_LIMITATIONS", "All 27 existing tests pass", "mypy: 1 error (resolved)", and lists verified ingested counts (`12,456` IMD, `8,765` GPM, `3,210` CWC, `287` events, `14` Sentinel-1) despite the code above never having been migrated, wired, lint-clean, or type-clean.

### 3.3 Weaknesses in Committed Code (`apps/api/`)

1. **Packaging Dependency Misplacement (`apps/api/pyproject.toml`):**
   - `httpx` is declared only under `[dependency-groups] dev`, yet `app/modules/geography/ingest.py` L15 imports `httpx` at module top level. A production build (`uv sync --no-dev`) fails if `ingest.py` is imported.
   - `numpy`, `pandas`, `pyproj`, and `shapely` are imported directly in `app/modules/geography/*` without direct version bounds in `[project].dependencies`.
2. **Service-Owned `session.commit()` Anti-Pattern:**
   - `lgd_service.py` (`run_lgd_reconciliation`, `record_manual_decision`), `feature_extraction.py`, `river_attribution.py`, and `ingest.py` commit directly inside module functions rather than `flush()`ing and letting a single application/request boundary commit or roll back. This prevents composing two module operations atomically.
3. **N+1 Queries & Heavy Geometry Over-Fetching:**
   - `list_rasters()` (`app/modules/geography/queries.py` L565–591) executes `session.get(DataSource, item.source_id)` inside a Python loop (`N+1` queries) instead of a `JOIN` or `joinedload`.
   - `build_reconciliation_summary()` and `export_reconciliation_csv()` (`lgd_service.py` L232, L294) execute `select(Locality)` loading full MultiPolygon `geom` columns for all ~1,886 Chandrapur localities into Python memory merely to count flags or export CSV text columns.
   - `list_locality_features()` loads all historical versions for a locality and deduplicates in Python instead of filtering by `processing_version` or `DISTINCT ON` in SQL.
   - `list_localities()` (`limit <= 2000`) and `list_rivers()` (`limit <= 3000`) permit large single-page GeoJSON dumps, and `queries.py` performs `json.loads(row.geojson)` per row only for FastAPI/Pydantic to re-serialize the dict back to JSON.
4. **Inconsistent API Envelopes & Status Aliases:**
   - `/geography/districts`, `/localities`, `/rivers`, `/stations` return `GeoJsonFeatureCollectionResponse` (`type`, `features`, `pagination`, `metadata`); `/reconciliation/decisions` returns `{items, pagination}`; while `/data-sources`, `/rasters`, and `/localities/{id}/features` return bare JSON arrays (`list[...]`) with no envelope or pagination.
   - `app/core/errors.py` uses `status.HTTP_422_UNPROCESSABLE_CONTENT`, whereas `lgd_service.py` uses `status.HTTP_422_UNPROCESSABLE_ENTITY`.
5. **Missing Authentication, RBAC & Audit Trail:**
   - Write endpoints (`POST /reconciliation/lgd-csv`, `POST /reconciliation/decisions/{decision_id}`) trust self-reported `created_by` and `decided_by` strings in request bodies with zero authentication, role enforcement, or centralized `audit_events` recording.
6. **Observability, CI & Deprecation Gaps:**
   - **Request ID logging bug (`app/main.py` L66–78):** `request_id_ctx.reset(token)` executes inside `finally:` *before* `logger.info("HTTP request completed", ...)`, so `JsonFormatter` reads `request_id_ctx.get() == None` and drops `request_id` from every access log record.
   - **Shapely deprecation warnings:** `shapely.ops.transform` (deprecated in Shapely 2.x in favor of `shapely.transform`) appears in `geometry_utils.py:132`, `ingest.py:21,1006`, and `raster_utils.py:20,78,84,158` (observed directly in `pytest` output).
   - **CI schema-drift gap:** `.github/workflows/backend-ci.yml` runs `alembic upgrade head` but never runs `alembic check` to catch model/migration drift (such as `hydrometeorology.py` lacking a migration).
   - **Redundant empty placeholders:** `app/modules/districts/` and `app/modules/observations/` duplicate `geography` and `hydrometeorology` responsibilities, inviting drift.

---

## 4. Domain Boundaries (Phase 1 Console → Multi-Hazard / Multi-Region Vision)

### 4.1 Is a Modular Monolith Sufficient?

**Yes.** A single deployable FastAPI modular monolith backed by PostgreSQL + PostGIS is the optimal architecture for Phase 1 and for early multi-district expansion:
- **Transactional integrity across domains:** Impact estimation, report confirmation, priority scoring, task assignment, and audit logging require ACID joins and atomic commits against shared `localities`, `flood_events`, and `data_sources`. Splitting these into microservices introduces distributed transactions, eventual-consistency bugs, and network latency during disaster response.
- **Scale profile:** Even 10×–50× Chandrapur's scale (~20,000–100,000 localities, millions of daily/hourly gauge and rainfall rows) fits comfortably inside a single well-indexed PostgreSQL/PostGIS instance with read-heavy connection pooling and an optional single out-of-process worker for heavy batch jobs.
- **Rule for module boundaries:** Enforce strict Python package boundaries (`app/modules/<domain>/` with explicit service/query functions and schemas; no cross-module ORM mutation without calling the owning module's service; routers live in `app/api/v1/` and delegate to modules).

### 4.2 Module Boundary Map & Phased Placement

> **Naming alignment:** Per [`INFO.md`](./INFO.md) §1, the Phase 1 platform is **District Flood Action Console**; the broader multi-hazard/multi-region vision was historically named *SentinelAI*. The boundaries below keep Phase 1 disciplined while avoiding dead-ends for Phase 2+.

| Domain | Target Module (`app/modules/`) | Core Responsibilities | Owns Tables / Entities | Cross-Module Dependencies & Prohibited Coupling | Phase Placement |
|---|---|---|---|---|---|
| **Users & Permissions (+ Audit)** | `auth` + `audit` *(new)* | Identity verification, RBAC enforcement (`officer`, `admin`, `responder`, `ngo`, `reviewer`), district scoping, immutable `audit_events` | `users`, `roles` / memberships, `audit_events` | Every write module calls `audit.record_event(...)` inside the same DB transaction; never trust client-supplied `actor`/`decided_by`. | **Phase A (Immediate)** |
| **Geography** *(absorbs `districts`)* | `geography` | Admin boundaries (`districts`, `talukas`, `localities`), LGD reconciliation, river DAG (`river_segments`), terrain/landcover rasters & `locality_features` | `districts`, `talukas`, `localities`, `river_segments`, `monitoring_stations` (metadata), `raster_datasets`, `locality_features`, `lgd_*` | **Delete empty `app/modules/districts/`.** Serves read-only spatial lookups & feature vectors; never imports impact/reports/routing. | **Implemented (1.1–1.2); Phase A cleanup** |
| **Data Ingestion & Provenance** | `data_ingestion` *(shared core)* | Immutable `DataSource` registry, `DataIngestionRun` lifecycle, checksum deduplication, file/payload validation | `data_sources`, `data_ingestion_runs` | Domain modules own their parser/adapter logic and pass validated records through shared provenance helpers; no direct filesystem path APIs. | **Phase A (extract from `geography` & `hydrometeorology`)** |
| **Weather Intelligence** *(consolidates `observations`)* | `hydrometeorology` (subpackage `weather`) | Gridded/point rainfall observations (IMD, GPM IMERG), areal aggregation to localities, quality/coverage flags | `weather_observations` | **Delete empty `app/modules/observations/`.** Depends on `geography` (`Locality` IDs/geoms) and `data_ingestion`; never fabricates missing data. | **Phase A fix (1.3 remediation)** |
| **Hydrological Intelligence** | `hydrometeorology` (subpackage `hydrology`) + `forecasts` | Gauge water-level & discharge time series (CWC/INDOFLOODS), verified forecast snapshots (`issued_at`, `valid_from/to`, staleness) | `hydrological_observations`, `forecasts` | Consumes `MonitoringStation` metadata from `geography`; exposes freshness/staleness flags; never issues public warnings. | **Phase A fix (1.3) + Phase 1.4 (`forecasts`)** |
| **Disaster Events** | `events` *(or `hydrometeorology.events` → `events`)* | Historical & active event registry (`flood_events`, `flood_event_evidence`, `flood_extents`), Sentinel-1 scene catalog (`satellite_scenes`) | `flood_events`, `flood_event_evidence`, `flood_extents`, `satellite_scenes` | Preserves district-level vs locality-level label provenance; never silently downscales district events to village labels. | **Phase A fix (1.3) + Phase 1.4 (`flood_extents`)** |
| **Flood Prediction** | `flood_impact` | Point-in-time feature assembly (leakage-safe), rules/logistic/GBDT model runs, village impact estimates, historical event replay & calibration | `model_runs`, `impact_estimates`, `replay_runs` | Reads `geography`, `hydrometeorology`, `forecasts`, `events`; advisory only—cannot mutate priorities or trigger alerts. | **Phase 1.4+** |
| **Infrastructure & Shelters** | `shelters` (Phase 1) → `infrastructure` (Phase 2) | Verified shelter locations/capacities and verified road-closure geometries/statuses (Phase 1); critical facilities & bridges (Phase 2) | `shelters`, `road_closures` | Must not compute or assert "safe routes." Reads `geography` (`district_id`/`locality_id`). | **Phase 1.4+ (`shelters`, closures); Phase 2+ (`infrastructure`)** |
| **Emergency Incidents** | `reports` | Operator/simulated report intake, PII scrubbing, LLM structured extraction + side-by-side officer confirmation, DBSCAN duplicate suggestions | `reports`, `report_extractions`, `report_groups` | Manual entry must succeed when LLM adapter is down; original text immutable; merges require officer confirmation. | **Phase 1.4+** |
| **Resource Management** | `priority_assessments` + `resources` | Versioned priority rubric scoring, ranked worklists, officer overrides, manual resource inventory & task assignments/status history | `priority_rubrics`, `priority_assessments`, `resources`, `assignments` | Reads `flood_impact` and `reports` as inputs; final ranking/assignment is strictly human-decided and audited via `audit`. | **Phase 1.4+** |
| **Citizen Reporting** | `citizen_intake` *(future)* | Public report intake, anti-abuse throttling, PII isolation, verification triage queue before entering `reports` | `citizen_submissions` | **Not in Phase 1** (direct real emergencies to `112`). Must isolate unverified public PII from control-room core until triaged. | **Phase 2+** |
| **Notifications** | `notifications` *(future)* | Shift digests, responder task dispatches, multi-channel delivery (SMS/webhook/push) with delivery receipts | `notification_outbox` | **Strictly prohibited for model-driven public warnings/evacuation orders.** Phase 1 uses only UI staleness badges. | **Phase 2+** |
| **Routing** | `routing` *(future)* | Road-network graph ingestion, closure-constrained responder dispatch routing (distinct from public "safe route" claims) | `road_network_edges` | **Prohibited in Phase 1** (per `AGENT.md` / `COSTCUT.md`: no OR-Tools, no route-safety claims). | **Phase 2+** |
| **Digital Twin** | *None (projection pattern)* | Unified read-only operational state view (live telemetry + impact + incidents + infrastructure) — *not* a physics-coupled live simulation engine | Materialized views / read APIs across domains | **Prohibited in Phase 1** (per `ARCHITECTURE.md` §3.7: "Do not label the map a digital twin"). | **Phase 3+** |

---

## 5. Backend Quality & API Design Recommendations

### 5.1 API Versioning & Response Envelopes

- **Versioning:** Keep URI prefix `/api/v1`. Within `v1`, permit only additive optional fields. Introduce `/api/v2` only on breaking schema changes, with `Deprecation` and `Sunset` headers on `v1` routes.
- **Standardized Envelopes:** Eliminate bare top-level JSON lists on all new endpoints and harmonize existing ones:
  - **Spatial collections:** Keep `GeoJsonFeatureCollectionResponse` (`type: "FeatureCollection"`, `features`, `pagination`, `metadata`).
  - **Tabular collections:** Standardize on `PaginatedResponse[T]` (`items: list[T]`, `pagination: PaginationMeta`, `metadata: dict[str, Any]`) — matching `LgdDecisionListResponse`. Plan a non-breaking `v1` or `v2` alignment for `/data-sources`, `/rasters`, and `/localities/{id}/features`.
  - **Single resources:** Typed Pydantic detail schema with embedded `source` / provenance metadata and explicit `freshness` (`retrieved_at`, `issued_at`, `is_stale`).
  - **Async/long-running actions:** Return `202 Accepted` with `{job_id / run_id, status, status_url}` rather than holding HTTP connections or running unawaited tasks.
- **Error Responses:** Keep `ErrorResponse` (`code`, `message`, `request_id`, `details`). Standardize on `status.HTTP_422_UNPROCESSABLE_CONTENT` (or a single helper `raise_api_error(...)`) and map domain conflicts (`409 Conflict` for duplicate/locked state transitions, `403 Forbidden` for RBAC failures, `503 Service Unavailable` when external LLM/forecast providers fail without degrading manual flows).

### 5.2 Authentication, RBAC & Audit Roadmap

- **Phase A Prerequisite:** Do not expose write endpoints (including LGD reconciliation confirmation, hydrometeorology ingestion, reports, or assignments) to a multi-user pilot without backend auth.
- **Token / Session Boundary:** Accept Bearer JWT (OIDC/IdP-issued or signed session token) via a FastAPI dependency `get_current_actor()` returning `ActorContext(user_id, role, district_ids)`.
- **Role Enforcement:** Enforce `require_role(...)` and district-scope checks server-side in FastAPI dependencies matching [`SYSTEMDESIGN.md`](./SYSTEMDESIGN.md) §2 (`control_room_officer`, `administrator`, `responder_assignee`, `ngo_assignee`, `read_only_reviewer`).
- **Actor Identity & Audit:** Derive `created_by` / `decided_by` / `assigned_by` from `ActorContext.user_id` (not request body fields) and write an `AuditEvent(actor_id, action, entity_type, entity_id, before_json, after_json, reason, request_id, created_at)` inside the same DB transaction as every mutation.

### 5.3 Filtering, Sorting, Pagination, Spatial & Time-Range Conventions

- **Pagination:**
  - Use bounded `limit`/`offset` (cap `limit <= 200` for heavy polygons, `<= 100` for standard resources) on reference/worklist endpoints.
  - Use **keyset (cursor) pagination** (`cursor` on `(observation_time, id)`) for `weather_observations` and `hydrological_observations`, where `OFFSET` degrades linearly at scale.
- **Sorting:** Accept `sort_by` and `sort_dir: Literal["asc", "desc"]` validated against an explicit per-endpoint column allowlist (never dynamic `getattr` from user input).
- **Spatial Queries:**
  - Query parameters always accept `EPSG:4326` (`bbox=minx,miny,maxx,maxy`), validated via `parse_bbox()`, plus optional `simplify_m` (quantized/topology-preserved) and `include_geom: bool = True` so list/table screens can fetch attributes without MultiPolygon payloads.
  - In `queries.py`, avoid `json.loads(row.geojson)` followed by Pydantic re-serialization on high-volume endpoints when returning raw PostGIS GeoJSON strings or `Response` streaming, or cache serialized `FeatureCollection` pages for static layers.
- **Time-Range Queries:**
  - Require timezone-aware ISO-8601 timestamps (normalized to UTC); enforce half-open intervals `[start_at, end_at)` (`>= start_at` and `< end_at`) with a maximum window guard (e.g., reject unbounded multi-year raw queries without pagination).

### 5.4 Sync vs Async DB, Transaction Boundaries, Pooling & Caching

- **Sync vs Async Decision:** **Standardize on synchronous SQLAlchemy (`psycopg` v3) + FastAPI `def` endpoints for Phase 1.**
  - *Why:* `geopandas`, `rasterio`, `shapely`, `pyproj`, `LightGBM`/`XGBoost`, and `pandas` are all CPU-bound/blocking C-extension libraries. Calling them inside `async def` blocks the event loop, while `def` endpoints automatically execute on FastAPI's threadpool without dual sync/async engine pools or `asyncpg` + GeoAlchemy2 quirks.
  - *When to introduce async or workers:* Use `async def` + `httpx.AsyncClient` *only* for I/O-bound outbound LLM/external HTTP gateway calls if concurrency demands it, and move long-running ingestion/ML/replay (>2s) to a **DB-backed job table + single worker process** before considering Redis/Celery.
- **Transaction Boundaries:**
  - Remove `session.commit()` from `app/modules/*` service functions (`lgd_service.py`, `feature_extraction.py`, `river_attribution.py`, `ingest.py`). Services should accept `session: Session`, perform `session.flush()`, and let the API dependency / CLI runner own `commit()` / `rollback()` (`Unit of Work`).
- **Connection Pooling:**
  - Keep `pool_size=5, max_overflow=10` per Uvicorn worker (watch `workers * (pool_size + max_overflow) < postgres max_connections`), add `pool_recycle=1800` and PostgreSQL `statement_timeout` (e.g., `15000ms` for interactive API sessions), and use `NullPool` in CLI/batch ingestion scripts.
- **Caching:**
  - Do **not** deploy Redis in Phase 1. Use HTTP `ETag` / `Cache-Control` headers (keyed by latest `DataSource` / `LgdReconciliationRun` checksum or timestamp) for static district/locality/river GeoJSON, and `functools.lru_cache` only for immutable config/metadata. If polygon rendering later outgrows GeoJSON, serve PostGIS `ST_AsMVT` vector tiles directly from FastAPI.

### 5.5 Security, Observability & Data Provenance

- **Security:** Remove arbitrary `file_path: str` ingestion endpoints; accept multipart uploads (size/MIME-checked) or allowlisted server artifact keys; scrub PII before outbound LLM calls; validate all LLM JSON outputs via strict Pydantic schemas (`unknown`/`null` fallback).
- **Observability:**
  - Fix `app/main.py` L66–78 so `logger.info("HTTP request completed", ...)` runs *before* `request_id_ctx.reset(token)` (in `try` or before `reset` in `finally`).
  - Include `actor_id` and `error_code` in structured JSON logs; log slow SQL queries (>500ms) via SQLAlchemy `before_cursor_execute`/`after_cursor_execute` hooks.
  - Extend `/api/v1/ready` to optionally report migration head alignment (`alembic_version`) in non-blocking diagnostics without leaking DSNs.
- **Data Provenance:** Every ingested observation, forecast, feature, model run, and impact estimate must carry `data_source_id` (or `source_id`), `ingestion_run_id`, `processing_version`, and `verification_status` (`raw | verified | partial_coverage | unverified | rejected`).

---

## 6. Database Architecture Recommendations

### 6.1 Spatial Storage (`EPSG:32644` vs `EPSG:4326`) & Multi-Region Readiness

- **Current Tension:** [`ARCHITECTURE.md`](./ARCHITECTURE.md) §3.4 specifies `EPSG:4326` storage with `EPSG:32644` preprocessing, whereas `models/geography.py` and `0002` store `Geometry(..., srid=32644)` directly.
- **Recommendation:**
  1. **Keep `EPSG:32644` in Phase 1** for Chandrapur (no destructive migration churn while Chandrapur lies squarely in UTM Zone 44N, where meter-accurate `ST_Distance`, `ST_SimplifyPreserveTopology`, and area calculations are fast and exact).
  2. **Plan for Phase 2 multi-region India (UTM Zones 42N–47N):** India spans `EPSG:32642`–`32647`; a single `srid=32644` column distorts Gujarat (`32642`) or Assam (`32646`). When onboarding a second UTM zone, migrate geometry columns to canonical `Geometry(..., srid=4326)` (with `Geography` casts or per-district `utm_srid` metadata on `districts`/`regions` for metric projections in SQL/GeoPandas).
  3. **Multi-Region Scoping Now (Zero Churn):** All spatial/operational tables (`talukas`, `localities`, `flood_events`, `forecasts`, `reports`, `assignments`) should carry `district_id` (`Integer` FK → `districts.id`). When regions expand beyond districts, add a `regions` parent table and `region_id` FK on `districts`—avoiding premature multi-tenant row-level security in Phase 1.

### 6.2 Constraints, Indexes & PostGIS Integrity

- **Fix FK Type Alignment:** Keep `Integer` PKs (`districts.id`, `talukas.id`, `localities.id`, `monitoring_stations.id`) or explicitly standardize new domain tables (`weather_observations`, `hydrological_observations`, `flood_events`) to reference `Integer` FKs for those GIS entities while using `UUID` PKs for immutable provenance/run/event records (`data_sources`, `data_ingestion_runs`, `flood_events`, `model_runs`).
- **Spatial Indexes & Checks:**
  - Use a partial GiST index on nullable geometry columns (`CREATE INDEX idx_monitoring_stations_geom ON monitoring_stations USING gist (geom) WHERE geom IS NOT NULL`).
  - Add `CHECK (ST_IsValid(geom))` on polygon/line tables and domain `CHECK` constraints (e.g., `area_sq_km >= 0`, `grid_coverage_fraction BETWEEN 0 AND 1`, `measurement_type IN ('water_level', 'discharge')`).
- **PostgreSQL 16 `NULLS NOT DISTINCT`:** On unique constraints with nullable FKs (such as `WeatherObservation(data_source_id, observation_date, locality_id)` when district/grid-level rows have `locality_id IS NULL`), use `UniqueConstraint(..., postgresql_nulls_not_distinct=True)` so repeated ingestion remains idempotent.

### 6.3 Time-Series Observations, Event Records & Data Lineage

- **Time-Series Observations (`weather_observations`, `hydrological_observations`):**
  - Keep **water level** (`m`) and **discharge** (`m³/s` / `cms`) distinguished by `measurement_type` (or separate value columns/units) with composite uniqueness `(data_source_id, monitoring_station_id, observation_time, measurement_type)`.
  - Index `(locality_id, observation_date DESC)` and `(monitoring_station_id, measurement_type, observation_time DESC)`. Use PostgreSQL **BRIN** indexes on append-mostly `observation_time` once tables exceed ~1M rows, and native PG 16 range partitioning by year/month only when tables cross >10M rows—do not add TimescaleDB in Phase 1.
- **Event-Specific & Forecast Records (`flood_events`, `flood_event_evidence`, `flood_extents`, `forecasts`):**
  - Keep district-level historical event records (`flood_events`) strictly separate from locality-level historical inundation labels (`flood_extents` / `event_locality_labels`) so district reports are never silently downscaled to villages.
  - Give `forecasts` and `observations` explicit temporal-availability columns (`issued_at`, `valid_from`, `valid_to`, `available_at` / `retrieved_at`) so Phase 1.4 ML training and replay can filter `available_at <= forecast.issued_at` without target leakage.
- **Data Lineage (`data_sources`, `data_ingestion_runs`):**
  - Promote `DataIngestionRun` alongside `DataSource` in `app/models/data_source.py` (with `data_source_id` FK, `run_type`, `input_checksum`, `started_at`, `completed_at`, `status`, `records_read`, `records_inserted`, `summary_json`, `error_detail`), so all ingestion pipelines (GIS, hydrometeorology, forecasts, historical extents) share one replayable audit ledger.

---

## 7. Scalability Strategy & Implementation Priorities

### 7.1 Prioritized Roadmap

| Priority Tier | Action Item | Concrete Target Files / Area | Rationale |
|---|---|---|---|
| **P0 — Critical Fixes** *(Immediate, before committing Phase 1.3)* | 1. Quarantine or rewrite uncommitted Phase 1.3 `hydrometeorology` models & modules: fix `Integer` FKs (`locality_id`, `monitoring_station_id`, `district_id`), relationships, unique constraints, sync `Session`, GeoPandas 1.0 APIs (`predicate="within"`, `to_shape`), missing imports, and add Alembic migration `0004_*` + `models/__init__.py` export. | `app/models/hydrometeorology.py`, `app/models/__init__.py`, `app/models/data_source.py`, `app/modules/hydrometeorology/*`, `migrations/versions/0004_*` | Restores `ruff` = 0, `mypy` = 0, valid DDL, and runnable ingestion/API endpoints. |
| **P0 — Critical Fixes** | 2. Fix `request_id_ctx.reset(token)` running before `logger.info(...)` in HTTP middleware. | `app/main.py` | Ensures every access log contains `request_id` for incident debugging. |
| **P0 — Critical Fixes** | 3. Move `httpx` from `[dependency-groups] dev` to `[project].dependencies` (and declare `numpy`, `pandas`, `pyproj`, `shapely`; remove or optionally group `h5py`/`xarray` if needed). | `apps/api/pyproject.toml` | Prevents `ModuleNotFoundError` in production `--no-dev` containers. |
| **P0 — Critical Fixes** | 4. Remove unauthenticated `file_path: str` ingestion endpoints or restrict to admin + server-managed storage keys. | `app/modules/hydrometeorology/__init__.py` → `app/api/v1/hydrometeorology.py` | Closes local file-existence oracle / arbitrary file-read risk. |
| **P1 — High-Value Refactors** *(Phase A, before Phase 1.4)* | 5. Introduce `auth` (`ActorContext`, RBAC dependencies) and `audit_events` table; replace client-supplied `created_by`/`decided_by` on write routes. | `app/modules/auth/`, `app/modules/audit/`, `app/api/v1/geography.py` | Satisfies `SYSTEMDESIGN.md` §2 & §4 auditability before operational use. |
| **P1 — High-Value Refactors** | 6. Move `session.commit()` out of `app/modules/*` into request/CLI Unit-of-Work boundaries; keep `flush()` inside services. | `lgd_service.py`, `feature_extraction.py`, `river_attribution.py`, `ingest.py` | Enables atomic multi-module transactions (e.g., mutation + `audit_events`). |
| **P1 — High-Value Refactors** | 7. Fix `N+1` query in `list_rasters()`, eliminate full-geometry fetches in `build_reconciliation_summary()` & `export_reconciliation_csv()`, and push `list_locality_features()` version dedup to SQL. | `app/modules/geography/queries.py`, `lgd_service.py` | Cuts DB round trips and avoids shipping megabytes of MultiPolygon WKB on non-map endpoints. |
| **P1 — High-Value Refactors** | 8. Remove redundant empty placeholder packages (`districts`, `observations`), move `hydrometeorology` router into `app/api/v1/hydrometeorology.py`, and add `alembic check` to CI. | `app/modules/`, `app/api/v1/`, `.github/workflows/backend-ci.yml` | Keeps one canonical module structure and blocks model/migration drift in CI. |
| **P1 — High-Value Refactors** | 9. Replace deprecated `shapely.ops.transform` with `shapely.transform` and standardize 422 constant usage. | `geometry_utils.py`, `ingest.py`, `raster_utils.py`, `lgd_service.py` | Clears pytest deprecation warnings and keeps Shapely 2.x compatibility. |
| **P2 — Future Preparation** *(Phase 1.4 → Phase 2)* | 10. Add keyset pagination (`(observation_time, id)`) on time-series endpoints, `include_geom` / `ETag` caching on static GeoJSON layers, and a PostgreSQL `background_jobs` table + lightweight worker if ingestion/ML runs exceed ~2s. | `app/modules/hydrometeorology/`, `geography/queries.py`, `flood_impact/` | Scales cleanly to multi-year observations and model replay without Redis/Celery overhead. |
| **P2 — Future Preparation** | 11. When onboarding a 2nd district outside UTM 44N (`EPSG:32644`), migrate persisted geometry columns to `EPSG:4326` + per-district `utm_srid` and add `regions` parent scoping. | `migrations/`, `app/models/geography.py` | Enables pan-India multi-region expansion without distorting non-44N geometries. |

### 7.2 Unnecessary Complexity to Explicitly Avoid

Do **not** introduce any of the following during Phase 1 or early Phase 1.4+:
- **Microservices or separate APIs per domain** (adds network hops, distributed transactions, and deployment overhead with zero bottleneck evidence).
- **Kafka, RabbitMQ, or Celery + Redis** before a concrete >2s job requirement outgrows a simple PostgreSQL-backed job table or synchronous CLI/batch execution.
- **Kubernetes / service meshes** (a single container/process + managed PostgreSQL/PostGIS is sufficient).
- **TimescaleDB / separate time-series database** before PostgreSQL 16 composite B-tree + BRIN indexes and native partitioning are measured as insufficient.
- **GraphQL, CQRS/event sourcing, or heavy repository-pattern wrappers** over SQLAlchemy 2.0 `select(...)`.
- **Full Digital Twin physics engine, OR-Tools route optimization, citizen mobile APIs, or automated public warning dispatch** (explicitly out of Phase 1 scope per [`AGENT.md`](./AGENT.md) and [`COSTCUT.md`](./COSTCUT.md)).
