# SentinelAI — Phase A Unified Architecture Decisions & Restructuring Plan

> **Document Status:** Approved by Chief Architect / Orchestrator (Checkpoints 3 & 4)  
> **Inputs Synthesized:** [`design.md`](../design.md), [`DESIGN_AUDIT.md`](./DESIGN_AUDIT.md), [`BACKEND_ARCHITECTURE_REVIEW.md`](./BACKEND_ARCHITECTURE_REVIEW.md), [`FRONTEND_ARCHITECTURE_REVIEW.md`](./FRONTEND_ARCHITECTURE_REVIEW.md), [`GIS_DATA_ARCHITECTURE_REVIEW.md`](./GIS_DATA_ARCHITECTURE_REVIEW.md)  
> **Rule:** Preserve working Phase 0–1.2 functionality; remediate demonstrated Phase A / 1.3 gaps cleanly; do not perform a big-bang rewrite or start Phase 1.4+ prematurely.

---

## 1. Checkpoint 3: Unified Design & Architecture Decisions (Conflict Resolution)

| Topic | Tension Observed Across Specs / Reports | Chief Architect Resolution |
|---|---|---|
| **1. Brand Naming (`SentinelAI` vs. `District Flood Action Console`)** | `docs/INFO.md` (25 Dec 2026) rejected `"SentinelAI"`; current Phase A mandate (30 Dec 2026) re-establishes **SentinelAI** as the platform name while Chandrapur remains the active regional console. | Per `docs/AGENT.md` §9 (latest explicit user decision takes precedence), adopt **SentinelAI** as the umbrella platform identity with **`Chandrapur Flood Action Console`** as the active Phase A regional subtitle (`BRAND_CONFIG` in `apps/web/src/lib/brand.ts`). Update `docs/INFO.md` with a dated superseding entry. |
| **2. Phase 1 Scope vs. Long-Term Vision (Digital Twin, Predictions, Routing)** | `design.md` specifies full SentinelAI navigation & GIS layers (Predictions, Digital Twin, Shelters, Routes, Citizen Reports), whereas `docs/INFO.md` / `AGENT.md` prohibit fake predictions, autonomous dispatch, route-safety claims, or labeling the Phase 1 map a Digital Twin. | **Strict Phase Gating:** Active Phase A UI renders only data-backed routes (`/`, `/map`, plus `/hydrometeorology` or integrated Phase 1.3 availability only where backed by live API contracts). Future modules appear solely as clearly marked, non-clickable/gated **Roadmap** items (e.g., `Phase 1.4+` / `Phase 2+`), never as functional mock screens. Never label the Phase 1 map a Digital Twin or claim any route is safe. |
| **3. Primary Theme & Color Discipline** | `apps/web` currently uses light-first warm cream (`#F3EFE6`) with a dark hero card (`#163C4D`), plots verified CWC stations in danger red (`#B91C1C`/`#F87171`), and colors ESA Built-up landcover red. | Adopt `design.md`'s dual-theme system with **Control-Room Dark** (`#0B1014` / `#11181E` / `#172028` / `#38BDF8`) + **Daylight Operational Light** (`#F4F2EC` / `#FAF9F5` / `#0E4C63`), supporting Light / Dark / System with no-flash `THEME_INIT_SCRIPT`. Reserve `--danger-*` strictly for danger/error states; switch verified CWC stations to emerald-teal (`#10B981`/`#047857`) and Built-up landcover to neutral slate (`#64748B`/`#94A3B8`). |
| **4. Typography (`Geist` + `Geist Mono` vs. `Fraunces`)** | `docs/DESIGN.md` used `Fraunces` + `Plus Jakarta Sans` + `IBM Plex Mono`, which slows scannability in dense telemetry tables and requires 3 Google Fonts fetches (`next build` fails offline in sandbox). | Standardize on **`Geist` + `Geist Mono`** (`tabular-nums` mandatory on all numeric metrics, coordinates, timestamps, and WL/DL/HFL levels). Bundle locally via the `geist` package (or `next/font/local` fallback if offline) so `next build` is resilient offline, and update `docs/INFO.md` / `design.md` accordingly. |
| **5. Animation Stack (`Motion` vs. `GSAP`)** | Both `motion/react` (`^15.0.3`, installed) and GSAP were evaluated. | Commit to **`motion/react`** as the sole animation engine under `<MotionConfig reducedMotion="user">` + CSS `@media (prefers-reduced-motion: reduce)`. Do **not** add GSAP, Anime.js, or React Spring. Replace layout-thrashing `width` animations with GPU-composited `scaleX`, remove `mode="wait"` from workbench tabs, and render `EmergencyBanner` (`112`) and `role="alert"` banners with `0ms` delay. |
| **6. Uncommitted Phase 1.3 (`hydrometeorology`) Code & Acceptance Report** | Working tree contains 6 broken Python files (`198` Ruff errors, `53` Mypy errors, `UUID` FKs referencing `Integer` PKs, nonexistent `async_session`, `/ 1821` rainfall bug, no Alembic migration, unmounted router), broken `WeatherChart.tsx` (`recharts` missing, `fetchApi` missing, `.sort` bug), and `docs/HASE_1_3_ACCEPTANCE_REPORT.md` claiming verified record counts (`12,456` IMD, etc.) and passing checks that do not exist. | **Remediate cleanly in Phase A rather than deleting or leaving broken:** Fix `models/hydrometeorology.py` (`Integer` FKs, valid relationships, fixed unique constraints, `SatelliteScene.footprint` Geometry), register in `models/__init__.py`, add Alembic migration `0004_hydrometeorology_foundation.py`, rewrite `modules/hydrometeorology/` to sync `Session` + GeoPandas 1.0 + area-weighted grid intersection, mount safe read-only `/api/v1/hydrometeorology/*` endpoints (with pagination and zero unauthenticated `file_path` endpoints), add unit & integration tests, rebuild `WeatherChart.tsx` cleanly without `recharts` (accessible SVG + design tokens + empty/error/loading states), and rewrite `docs/HASE_1_3_ACCEPTANCE_REPORT.md` to reflect honest verified status (`0` fabricated records). |
| **7. Sync vs. Async Backend Execution** | Phase 1.3 draft attempted `AsyncSession`, whereas `DatabaseManager` and all geospatial libs (`geopandas`, `rasterio`, `shapely`) are synchronous. | Standardize on **synchronous SQLAlchemy 2.0 (`psycopg` v3) + FastAPI `def` handlers** across Phase A / Phase 1. Use `async def` only for thin I/O-bound HTTP proxy/LLM adapters later if needed. |
| **8. Shared API Contracts (`shared-types` ↔ FastAPI ↔ Zod)** | `packages/shared-types` has weak `GeoJsonGeometry.coordinates: unknown` causing `as unknown as` casts, while `api-client.ts` skips runtime validation and lacks `AbortSignal` in `postJson`. | Tighten `GeoJsonGeometry` discriminated unions in `packages/shared-types`, add matching hydrometeorology response interfaces backed 1:1 by Pydantic schemas, add lightweight Zod validation in `apps/web/src/lib/api-schemas.ts`, and wire `AbortSignal` through `fetchWithTimeout` and `postJson`. |
| **9. Spatial CRS (`EPSG:32644` vs. `EPSG:4326`) & Map Payload Strategy** | `models/geography.py` stores `EPSG:32644` while `ARCHITECTURE.md` mentioned `EPSG:4326`; raw locality GeoJSON is ~6.66 MB. | Keep **`EPSG:32644` in Phase 1** for Chandrapur (no destructive migration churn), cap `ST_AsGeoJSON(..., 6)` precision in `queries.py`, split per-source MapLibre `setData` effects, `rAF`-throttle `mousemove`, lazy-load MapLibre via `next/dynamic(..., { ssr: false })`, and document `EPSG:4326` + `utm_srid` + `ST_AsMVT` as Phase 2 multi-district upgrades. |
| **10. Auth/RBAC & Existing Unauthenticated Integration Tests** | Backend lacks JWT/RBAC (`decided_by` is client-supplied), while existing Phase 1.2 UI & PostGIS integration tests call `POST /reconciliation/*` without auth headers. | In Phase A, remove unauthenticated local `file_path` ingestion endpoints immediately (security boundary), keep existing Phase 1.2 LGD endpoints functional for current integration tests while introducing an explicit `app/core/auth.py` (`ActorContext` design contract + optional header attribution hook if appropriate), and schedule full JWT/RBAC enforcement as the opening Phase 1.4/operational-pilot gate once login/session UI is added. |

---

## 2. Checkpoint 4: Restructuring Proposal (Classified)

### 2.1 Critical Fixes (Required Immediately in Checkpoint 5)
1. **Unbreak Backend Lint, Typing, Schema & Migrations (Phase 1.3 Remediation):**
   - Fix `apps/api/app/models/hydrometeorology.py` (`Integer` FKs to `localities.id`, `monitoring_stations.id`, `districts.id`; fix `back_populates`; include `monitoring_station_id` in `HydrologicalObservation` unique constraint; `Geometry("MULTIPOLYGON", srid=32644)` for `SatelliteScene.footprint`; proper Python 3.12 type hints).
   - Import hydrometeorology models in `apps/api/app/models/__init__.py` and add Alembic migration `0004_hydrometeorology_foundation.py` with GiST and composite indexes.
   - Rewrite `apps/api/app/modules/hydrometeorology/*` on synchronous `Session` + `register_data_source` + GeoPandas 1.0 area-weighted grid-cell rainfall intersection (removing `/ 1821`, `op="within"`, `async_session`, and undeclared `h5py`/`xarray` top-level imports).
   - Move read-only `/api/v1/hydrometeorology/*` routes into `apps/api/app/api/v1/hydrometeorology.py` with Pydantic schemas in `apps/api/app/schemas/hydrometeorology.py` and bounded pagination; eliminate unauthenticated `file_path: str` ingestion endpoints.
2. **Backend Packaging & Middleware Fixes:**
   - Move `httpx` from `[dependency-groups] dev` to `[project].dependencies` in `apps/api/pyproject.toml` (and declare `numpy`, `pandas`, `pyproj`, `shapely`).
   - Fix `request_id_ctx.reset(token)` ordering in `apps/api/app/main.py` so `request_id` is included in `"HTTP request completed"` structured logs.
3. **Unbreak Frontend Typecheck & Race Conditions:**
   - Rebuild `WeatherChart.tsx` cleanly (no missing `recharts`, `fetchApi`, or `WeatherObservation`; token-aligned accessible SVG chart; `AbortController`; empty/loading/error states; fixed chronological sorting) aligned with the real `/api/v1/hydrometeorology/rainfall` endpoint.
   - Fix `fetchWithTimeout` up-front `externalSignal?.aborted` guard and add `AbortSignal` support to `postJson` in `apps/web/src/lib/api-client.ts`.
   - Fix `handleSelectLocality` race condition with `AbortController`, switch initial `GeographyWorkspace` load from `Promise.all` to `Promise.allSettled`, and fix `useTheme()` wasted `useState` hook in `ThemeProvider.tsx`.
4. **Fix Critical Accessibility & Emergency-Color Defects:**
   - Restore keyboard focus rings on `BasinConfluenceGraphic.tsx` interactive `<g>` nodes (remove bare `focus:outline-none`).
   - Remove `aria-live="polite"` from `mousemove` hover coordinates in `ChandrapurMapCanvas.tsx`.
   - Change verified CWC stations from danger red to emerald-teal (`--ok-*` / `#10B981`) and ESA Built-up landcover from red to neutral slate (`#64748B`/`#94A3B8`).
5. **Correct Misleading Documentation:**
   - Rewrite `docs/HASE_1_3_ACCEPTANCE_REPORT.md` and update `docs/INFO.md` / `docs/INDEX.md` to reflect verified state with zero fabricated counts.

### 2.2 High-Value Refactors (Execute in Checkpoint 5)
1. **Apply SentinelAI Design System (`design.md`):**
   - Update `apps/web/src/app/globals.css`, `apps/web/tailwind.config.ts`, and `apps/web/src/app/layout.tsx` to implement Control-Room Dark + Daylight Operational Light tokens, semantic `--ok-*`/`--warn-*`/`--danger-*`/`--info-*`/`--neutral-*` Tailwind bindings, `Geist` + `Geist Mono`, and centralized `BRAND_CONFIG`.
   - Add Skip-to-Content link, `360px`-safe responsive telemetry grids (`SystemStatusPanel.tsx`), `>= 36px` (`44px` mobile) touch targets, `ArrowLeft`/`ArrowRight`/`Home`/`End` roving tabindex on workbench tabs, and remove dead `.control-press` class.
   - Replace layout-thrashing `width` animations with GPU-composited `scaleX`, and remove `mode="wait"` on workbench tabs.
2. **Decompose `GeographyWorkspace.tsx` (1,138 Lines) into Feature Modules:**
   - Refactor into `apps/web/src/features/geography/` (`LayerControlDeck`, `LocalityDossier`, `LocalityDirectory`, `ProvenanceWorkbench`, `LgdReconciliationPanel`, `StationsPanel`, `DataSourcesPanel`) and hooks (`useGeographyLayers`, `useLocalityDetail`, `useMapSearchParams`), plus `features/overview/` and `features/hydrometeorology/`.
   - Add explicit `"Showing 60 of N"` directory indicator, quick filters (`Unnamed`, `Unreconciled`, `Duplicate`), map `flyTo` pan-to-selected-locality, `ScaleControl`, "Reset District View", and station click selection.
3. **Optimize MapLibre, RSC Boundaries & API Client:**
   - Lazy-load `ChandrapurMapCanvas` via `next/dynamic(..., { ssr: false })`, split per-source `setData` effects, `rAF`-throttle `mousemove`, and tighten `GeoJsonGeometry` types in `packages/shared-types`.
   - Add Zod runtime validation (`lib/api-schemas.ts`), route error/loading boundaries (`app/error.tsx`, `app/map/loading.tsx`, `app/map/error.tsx`), and restore `app/page.tsx` as a Server Component composing client islands.
4. **Backend Query & Hygiene Refactors:**
   - Fix `N+1` query in `list_rasters()` via `joinedload(RasterDataset.source)`.
   - Avoid loading MultiPolygon `geom` columns in `build_reconciliation_summary()` and `export_reconciliation_csv()` (select only needed scalar columns / SQL aggregations).
   - Push `list_locality_features()` latest-version filtering into SQL and cap `ST_AsGeoJSON(..., 6)` precision in `queries.py`.
   - Replace deprecated `shapely.ops.transform` with `shapely.transform`, standardize `HTTP_422_UNPROCESSABLE_CONTENT`, delete redundant empty `app/modules/districts/` and `app/modules/observations/` directories, and add `alembic check` to `.github/workflows/backend-ci.yml`.
5. **Expand Automated Tests:**
   - Backend: unit tests for `hydrometeorology` models, area-weighted rainfall aggregation, and `/api/v1/hydrometeorology/*` endpoints (plus PostGIS integration verification).
   - Frontend: Vitest coverage for `WeatherChart`, `api-client` error/timeout/Zod validation, LGD CSV upload & decision actions, directory search/count, and `AbortController` cancellation.

### 2.3 Future Architectural Preparation (Documented Interfaces — Do Not Implement Prematurely)
1. **Authentication, RBAC & Audit Ledger (`Phase 1.4` Gate):** Introduce `ActorContext`, JWT/session verification, server-side role enforcement, and transactional `audit_events` table before live multi-user pilot deployment.
2. **Unit-of-Work Transaction Refactor (`Phase 1.4`):** Move `session.commit()` out of `app/modules/geography/*` into request/CLI boundaries so multi-module writes + `audit_events` commit atomically.
3. **Forecasts, Labels & Leakage-Safe ML Tables (`Phase 1.4`):** Separate `gridded_weather_cells`, `hydrological_forecasts` (`issued_at`, `lead_time_hours`), `inundation_extents`, and `locality_flood_labels` (`affected | not_affected | unobserved`); compute HAND terrain features and upstream basin rainfall aggregation.
4. **Multi-Region CRS & Vector Tile Scaling (`Phase 2+`):** Add `regions` table + per-district `utm_srid` + canonical `EPSG:4326` migration when expanding beyond UTM 44N; add PostGIS `ST_AsMVT` tile endpoints when locality/river counts exceed GeoJSON budgets; adopt TanStack Query when live polling/optimistic overrides arrive.

### 2.4 Unnecessary Complexity to Explicitly Avoid
- **Backend:** No microservices, Kafka, RabbitMQ, Celery/Redis, TimescaleDB, Kubernetes, GraphQL, Martin/TiTiler tile servers, or OR-Tools routing in Phase A / Phase 1.
- **Frontend:** No GSAP, Anime.js, React Spring, Redux, Zustand, TanStack Query (in Phase A), `recharts` (avoid extra bundle weight for a single rainfall chart), or speculative empty feature directories.
- **Domain/Safety:** No fabricated flood labels, no unverified station coordinates (`Ghugus`/`Ashti`) or river names (`Erai`), no route-safety claims, no autonomous evacuation orders, and no labeling the Phase 1 GIS map a Digital Twin.

---

## 3. Checkpoint 5 Execution & File-Ownership Matrix

To prevent concurrent modification conflicts during Checkpoint 5, edits are strictly partitioned across non-overlapping file sets:

| Stream / Owner | Exclusive File Ownership |
|---|---|
| **Backend Stream** | `apps/api/pyproject.toml`, `apps/api/app/main.py`, `apps/api/app/api/v1/{router.py,hydrometeorology.py}`, `apps/api/app/models/{__init__.py,hydrometeorology.py}`, `apps/api/app/schemas/hydrometeorology.py`, `apps/api/app/modules/geography/{queries.py,lgd_service.py,geometry_utils.py,ingest.py,raster_utils.py}`, `apps/api/app/modules/hydrometeorology/*`, `apps/api/migrations/versions/0004_hydrometeorology_foundation.py`, `apps/api/tests/*`, `.github/workflows/backend-ci.yml`, remove empty `apps/api/app/modules/{districts,observations}/` |
| **Contracts & Frontend Stream** | `packages/shared-types/src/index.ts`, `apps/web/package.json`, `apps/web/tailwind.config.ts`, `apps/web/src/app/*`, `apps/web/src/lib/*`, `apps/web/src/types/*`, `apps/web/src/components/*`, `apps/web/src/features/*`, `apps/web/src/__tests__/*` |
| **Chief Architect Integration & Docs** | `docs/HASE_1_3_ACCEPTANCE_REPORT.md`, `docs/HYDROMETEOROLOGICAL_DATA_PIPELINE.md`, `docs/INFO.md`, `docs/INDEX.md`, `README.md`, `docs/PHASE_A_COMPLETION_REPORT.md` |

