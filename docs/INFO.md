# INFO.md — Project Memory, Decisions and Change Log

> **Purpose:** This is the compact source of truth for project context. Agents should read this file instead of searching the full conversation history. Update it whenever a decision, scope, data source, architecture choice or implementation status changes.

## 1. Project identity

**Current descriptive name:** District Flood Action Console  
**Final brand/name:** Not selected.  
**Historical name:** The project was once referred to as “SentinelAI”. The user explicitly rejected that name. Do not use it as the current project name.  
**Current phase:** Phase 1 — revised district-level plan.  
**Long-term vision:** Return to the broader India-wide disaster management ecosystem after Phase 1.

## 2. One-paragraph project summary

A web-based decision-support console for one district control room. It consumes existing flood forecasts and supporting local/geospatial data, estimates which villages or wards may be affected by riverine flooding, converts operator-entered reports into structured information using AI, ranks attention areas using a transparent rubric, and lets officers verify, override, assign and track response work. It is a human-supervised prototype, not an official warning or emergency dispatch authority.

## 3. Current approved direction

The user explicitly chose to follow the revised plan first and work on the original broader plan afterward.

### Phase 1 — do now
- One district.
- Riverine flood only.
- One web operations console.
- Use existing forecasts rather than build a forecast model.
- Candidate forecast sources: CWC and Google Flood Hub, subject to access, coverage and licensing checks.
- Estimate local impact, starting at village level.
- Use historical flood extents for labels/evaluation where reliable.
- GIS operations map, not a digital twin.
- Simulated or operator-entered reports until an authorized responder agrees to monitor the workflow.
- LLM report extraction with officer confirmation.
- Transparent priority rubric and human decision.
- Simple resource list, manual assignment and status.
- Shelter list and verified road closures only; no route-safety claims.
- Offline form with later sync if feasible.
- Historical event replay and model evaluation.
- No public warnings from our models; authorized agencies retain that role.

### Phase 2 — long-term vision, not current implementation
The original broad disaster management ecosystem remains the long-term goal:
- India-wide, multi-region coverage.
- Multi-hazard capability, potentially floods, cyclones, landslides and other hazards.
- Citizen mobile app.
- Government command centre.
- NGO coordination experience.
- Broader rescue and resource coordination.
- Family safety features.
- Advanced digital twin/simulation.
- Smart evacuation planning.
- Offline-first emergency communications.
- AI-assisted damage assessment and recovery.

Do not build Phase 2 features during Phase 1 unless the user explicitly changes scope.

## 4. Why the scope changed

Original ambition was an India-wide platform for citizens, government and NGOs that predicts disasters and supports response/recovery. The revised plan narrows the prototype to a concrete operational gap:

**Existing forecasts do not automatically become a prioritized local action list.**

The revised product asks which villages or wards need attention, in what order and why. This makes the first release more feasible and gives it a measurable research question.

## 5. Functional scope

| Capability | Phase 1 status |
|---|---|
| Existing flood forecast ingestion | Planned; provider access not confirmed |
| Rainfall and river-level data | Planned; sources not confirmed |
| Terrain, elevation and river-distance features | Planned; data availability to validate |
| Historical flood extents | Required for evaluation; label quality unknown |
| Village-level flood impact model | Core research task; not yet built/validated |
| Rules baseline | Must build |
| Logistic-regression baseline | Must build if data supports it |
| LightGBM/XGBoost | Candidate model |
| GIS operations map | Planned |
| Operator-entered/simulated report intake | Planned |
| LLM structured extraction | Must build |
| Translation | Should build |
| Duplicate report grouping | Should build; human-confirmed |
| Situation briefing from verified records | Should build |
| Voice transcription | Later |
| Photo tagging | Later |
| Priority rubric | Human-defined, transparent; officer decides |
| Manual resource list and assignment | Planned |
| Shelter list / verified road closures | Limited scope |
| Offline form and sync | Desired if feasible |
| Historical replay | Core evaluation/demo |
| AI satellite damage assessment | Deferred |
| Public warnings / evacuation orders | Explicitly prohibited for project models |

## 6. Model design

### ML meaning in this project
Models trained on numeric and geospatial data to estimate measurable outcomes.

**Primary task:** Flood impact estimation at village level.

Candidate:
- LightGBM or XGBoost.

Inputs:
- Forecast.
- Rainfall.
- River level.
- Elevation.
- Distance to river.
- Land cover.
- Past flooding.

Output:
- Likelihood that each village may be affected during a defined event/time window.

Baselines:
- Transparent rules.
- Logistic regression, where suitable.

Evaluation:
- Hold out entire flood events, not random map cells.
- Report missed villages, false alarms and calibration.
- Report lead time for each replayed event using only data available at that time.
- Compare at the same number of villages flagged.
- If ML does not beat the baseline, use the baseline and report honestly.

Main risk:
- Historical labels. Radar passes may miss flood peaks or struggle in built-up areas. Validate label quality before committing to model complexity.

### AI meaning in this project
Pretrained language/speech models that read and write information, with human review.

| Task | Model | Priority |
|---|---|---|
| Report extraction | LLM extracts location, need, number of people and urgency cues | Must build |
| Voice intake | Speech-to-text | Later |
| Translation | LLM or translation model | Should build |
| Situation summary | LLM drafts shift briefing from verified records, citing record IDs | Should build |
| Photo tagging | Vision model suggests tags; never verification | Later |

AI safeguards:
- Show original text.
- Officer confirms extracted fields.
- Keep audio if voice notes are later introduced.
- Flag low-confidence transcription.
- Original language text remains visible alongside translations.
- Missing information is `unknown`; never guess location or headcount.
- Remove personal details before sending text to an external model service.
- Test extraction on at least 200 synthetic or consented messages; measure each field separately, especially location and urgency.

## 7. Technology direction

Current proposed stack:
- Next.js + TypeScript.
- FastAPI + Python.
- PostgreSQL + PostGIS.
- GeoPandas.
- LightGBM / XGBoost; rules and logistic baseline.
- LLM provider adapter for report extraction.
- MapLibre or Leaflet (not yet selected).

Add a job queue only when needed. Redis/Celery are optional, not a mandatory initial dependency.

Explicitly deferred from Phase 1:
- Flutter.
- Edge infrastructure.
- OR-Tools.
- BLE.
- Microservices.
- Full digital twin.
- Kubernetes unless a future need is demonstrated.

## 8. Operational workflow

1. Load official or Flood Hub forecasts and record their age.
2. Ingest supporting rainfall, river, terrain and historical flood data.
3. Estimate which villages/roads may be affected.
4. Receive operator-entered or simulated reports.
5. AI extracts report details.
6. A visible rubric ranks localities and requests, showing reasons.
7. An officer verifies, overrides or assigns.
8. The system records status.
9. A briefing can be drafted from verified records.

Important limitations:
- Direct real emergencies to 112 until an authorized responder agrees to monitor the platform.
- No public warnings from project models.
- No unsupported route-safety claims.
- No autonomous rescue-priority decisions.

## 9. 90-day delivery plan

| Period | Work | Gate |
|---|---|---|
| Weeks 1–2 | Interview five flood responders, choose district, confirm data access | User contact and usable historical flood data |
| Weeks 3–4 | Map layers, pipeline, baseline | Baseline runs on one past flood |
| Weeks 5–7 | Impact model and held-out event testing | Clear result against baseline |
| Weeks 8–9 | Console, rubric, assignments | Officer/responder completes mock task |
| Weeks 10–11 | Extraction, grouping, summaries | Field-by-field error rates measured |
| Week 12 | Historical replay and drill | Failures logged |
| Week 13 | Fixes and write-up | Limitations documented |

Success targets must be set with users in week 2 before seeing final test results.

## 10. Decision log

| Date / period | Decision or change | Status |
|---|---|---|
| Earlier project discussions | Broad AI-powered disaster management platform; flood-first, India-wide, multiple user groups | Superseded as Phase 1 scope; retained as long-term vision |
| Earlier project discussions | Citizen app, government dashboard, NGO portal; broad prediction, rescue, evacuation, family safety, resource and damage-assessment capabilities | Long-term vision, not Phase 1 |
| Earlier discussions | Project was called “SentinelAI” | Rejected name; never use as current name |
| 25 Dec 2026 | Revised plan proposed a one-district riverine Flood Action Console | Current Phase 1 plan |
| 25 Dec 2026 | Consume existing forecasts rather than build a forecast model; estimate local impact | Current direction |
| 25 Dec 2026 | Replace “digital twin” with GIS operations map | Current direction |
| 25 Dec 2026 | Simulated/operator-entered reports until a responder partner agrees to monitor | Current safety boundary |
| 25 Dec 2026 | Remove family safety, BLE, separate NGO portal, AI satellite damage assessment and unsupported route-safety claims from Phase 1 | Current scope boundary |
| 25 Dec 2026 | Human officer decides; no public warnings from project models; log every officer override | Current safety requirement |
| 25 Dec 2026 | User approved following revised plan first, then returning to the original broader plan | Explicit user decision |
| 25 Dec 2026 | Phase 0 foundation implemented (`apps/api`, `apps/web`, `packages/shared-types`, `docker-compose.yml`, Alembic PostGIS migration `0001_enable_postgis`, CI workflows) | `IMPLEMENTED` |
| 25 Dec 2026 | Phase 0.1 database integration gate closed: `flood-console-postgis` (`PostgreSQL 16.4`, `PostGIS 3.4`) healthy; `alembic upgrade head` -> `0001_enable_postgis`; full `pytest` (`12 passed`) & live browser `/ready` verification passed | `TESTED` |
| 25 Dec 2026 | Phase 1.0 pilot selection confirmed: **Chandrapur District, Maharashtra** (Godavari basin; Wardha, Wainganga, Erai rivers; village/locality granularity; riverine flood impact & decision support). Data availability audit recorded in `docs/DATA_SOURCE_REGISTER.md` | `APPROVED` (audit complete) |
| 25 Dec 2026 | Phase 1.1 Chandrapur geography & GIS foundation implemented (`0002_chandrapur_gis_foundation`, `1` district, `15` talukas, `1,886` localities in `EPSG:32644`, `2,261` HydroRIVERS segments, `4` station metadata records, clipped Copernicus DEM 30m & ESA WorldCover 10m rasters, `/api/v1/geography/*` endpoints, and MapLibre GL JS `/map` UI) | `TESTED` |

## 11. Current unknowns / blockers

Do not invent answers to these:
1. ~~Which district?~~ **Resolved (25 Dec 2026):** Chandrapur District, Maharashtra (`Census 2011 code: 509`; `LGD code: 473`; `15` talukas; `~1,791–1,838` villages).
2. ~~Which river basin and flood type details?~~ **Resolved (25 Dec 2026):** Godavari basin — Wardha, Wainganga, and Erai rivers (riverine flooding only).
3. Which five responders or operational users can be interviewed (including Chandrapur DDMA / revenue / SDRF contacts)?
4. Which historical flood events have reliable **village-level** labels? *(Note: `IFI v3` confirms 66 district-level Chandrapur records through 2023, and Sentinel-1 GRD covers Aug 2020, Jul–Aug 2022, Jul 2023, and Jul 2024, but village-level inundation polygons or official DDMA village lists must still be derived/verified.)*
5. Can CWC (live/archival Bamni, Ghugus, Pauni, Ashti, Erai) and/or Google Flood Hub API data be accessed for Chandrapur via formal request / waitlist approval?
6. What are the licence terms, delays, spatial coverage and refresh cadence? *(Partially resolved in `docs/DATA_SOURCE_REGISTER.md`; note `SHRUG` and `IFI v3` carry `CC BY-NC-*` non-commercial restrictions while DataMeet `ODbL`, Copernicus DEM `CC BY 4.0`, ESA WorldCover `CC BY 4.0`, and INDOFLOODS `CC BY 4.0` are permissive.)*
7. Are village-level historical flood labels available and trustworthy? *(Open critical blocker — Sentinel-1 12-day revisit post-Dec 2021 may miss short flood peaks; official DDMA village lists require formal request.)*
8. What forecast horizon should the model target?
9. What success thresholds will users accept?
10. ~~Which map library and deployment environment will be selected?~~ **Map library resolved (25 Dec 2026):** **MapLibre GL JS** (`maplibre-gl`, BSD-3-Clause) selected over Leaflet for WebGL handling of 1,886+ Chandrapur polygons and expression-based overlays; deployment environment remains local Docker Compose for dev (`production` target open).
11. Is offline sync required for the prototype or only a stretch goal?

## 12. Data register template

For each dataset, record:
- Provider / owner:
- Dataset:
- Licence / permitted use:
- Access method:
- Geographic coverage:
- Temporal coverage:
- Update cadence / publication delay:
- Coordinate reference system:
- Units:
- Quality limitations:
- Access status (`unknown`, `requested`, `available`, `restricted`, `unavailable`):
- Last verified:
- Notes:

## 13. Change log maintenance protocol

Whenever scope, architecture, data source, model, safety rule or implementation status changes:
1. Add a dated entry to the decision log.
2. Update the relevant scope/status table.
3. Update README and architecture/system design if affected.
4. Keep superseded decisions for history; mark them superseded rather than deleting context.
5. Distinguish proposed, approved, implemented, tested and deployed states.

Recommended status vocabulary:
- `PROPOSED`
- `APPROVED`
- `IN_PROGRESS`
- `IMPLEMENTED`
- `TESTED`
- `DEPLOYED`
- `DEFERRED`
- `REJECTED`
- `BLOCKED`

## 14. Source-of-truth rule

This file summarizes project decisions from conversations and the revised plan document dated 25 December 2026. It is not proof that software, data integrations, models or partnerships already exist.

If a future user decision conflicts with this file, the latest explicit user decision wins. Update this file immediately and retain the old decision in the change log as superseded.

---

## 15. Phase 0 Implementation Log (25 Dec 2026)

### Status Summary
- **Phase 0 Foundation:** `IMPLEMENTED` (unit-tested and built locally; live PostgreSQL/PostGIS runtime test `BLOCKED` until Docker daemon is available).
- **Phase 1–6 Domain Capabilities:** `NOT_STARTED` (only module boundary packages exist under `apps/api/app/modules/`).

### Confirmed Technical Choices
- Backend: Python `3.12.14` managed via `uv`, FastAPI (`create_app()`), `pydantic-settings`, SQLAlchemy 2.x, GeoAlchemy2, Alembic, `psycopg[binary]`, Ruff, mypy (`strict = true`), pytest.
- Frontend: Next.js `15.5.31` (App Router), React `19.3.1`, TypeScript `5.9.3` (`strict: true`), Tailwind CSS `3.4.19`, Zod `3.25.76`, ESLint `9.39.5`, Vitest `3.2.7` + Testing Library, managed via `pnpm` workspace.
- Infrastructure: Modular monolith without Redis, Celery, Kubernetes, or S3/MinIO; GitHub Actions CI workflows for backend and frontend.

### Provisional Defaults Recorded
- Monorepo layout: `apps/api`, `apps/web`, `packages/shared-types`, `infrastructure/docker`, `data/{raw,processed}`, `docs/INDEX.md`, `scripts/`.
- Core 6 Markdown documents preserved in repository root (instead of moving) to keep all relative links and agent read order intact.
- PostgreSQL + PostGIS Docker image pinned provisionally to `postgis/postgis:16-3.4` in `docker-compose.yml`.
- Default operational mode set to `simulation` with persistent **112** notice in both `/api/v1/health` and UI banner.
- Default `CORS_ORIGINS=["http://localhost:3000"]`; `DEBUG=false` enforced in production.

### Key Files Created
- Root: `.gitignore`, `.env.example`, `docker-compose.yml`, `pnpm-workspace.yaml`, `docs/INDEX.md`, `scripts/smoke_check.py`, `.github/workflows/{backend-ci.yml,frontend-ci.yml}`, `infrastructure/docker/init-postgis.sql`.
- Shared contracts: `packages/shared-types/{package.json,src/index.ts}`.
- Backend (`apps/api/`): `.python-version`, `pyproject.toml`, `uv.lock`, `alembic.ini`, `migrations/env.py`, `migrations/versions/0001_enable_postgis.py`, `app/{main.py,core/*,db/*,schemas/*,services/*,api/v1/*,models/*,modules/*}`, `tests/{conftest.py,test_config.py,test_errors.py,test_health_and_readiness.py,test_db_integration.py}`.
- Frontend (`apps/web/`): `package.json`, `next.config.ts`, `tsconfig.json`, `tailwind.config.ts`, `postcss.config.mjs`, `eslint.config.mjs`, `vitest.config.ts`, `src/{app/*,components/*,lib/*,types/*,__tests__/*}`.

### Verification Executed (25 Dec 2026)
- `POSTGRES_PASSWORD=validate_only docker compose config`: passed.
- `uv run --directory apps/api ruff check .`: passed.
- `uv run --directory apps/api mypy app`: passed (`28 source files`).
- `uv run --directory apps/api pytest -m "not integration" -v`: `11 passed, 1 deselected` (DB integration test deselected).
- `uv run --directory apps/api alembic heads`: passed (`0001_enable_postgis (head)`).
- `pnpm --filter flood-action-console-web lint`: passed (`eslint .`, 0 errors/warnings).
- `pnpm --filter flood-action-console-web typecheck`: passed (`tsc --noEmit`).
- `pnpm --filter flood-action-console-web test`: passed (`2 files, 5 tests`).
- `pnpm --filter flood-action-console-web build`: passed (`next build` on Node `v26.15.0`).
- `uv run --directory apps/api python ../../scripts/smoke_check.py`: passed (`health=ok ready=unavailable web=200`).
- `uv run --directory apps/api pytest -m integration -v` and `alembic upgrade head`: **BLOCKED** (local Docker daemon not running; `/var/run/docker.sock` missing).

### Known Blockers & Next Milestone
- Local Docker daemon must be started (or a PostgreSQL + PostGIS instance provisioned) to run `alembic upgrade head` and `pytest -m integration`.
- Domain blockers listed in Section 11 (pilot district, river basin, responder contacts, forecast source licensing, historical flood labels) remain unresolved.
- **Next milestone:** Phase 1 — data register, geography boundaries, and GIS foundation (plus verifying live PostGIS connection once Docker is running).

---

## 16. Phase 0.1 Database Validation & Integration Gate (25 Dec 2026)

- **Docker & Container Status:** Host Docker daemon (`29.10.2` / Compose `5.8.1`) verified active (`flood-console-postgis` running & `healthy` on host port `5432` with persistent volume `flood_console_postgres_data`; note sandboxed commands cannot access host `/var/run/docker.sock` or host loopback `127.0.0.1:5432` without host execution).
- **Local Environment:** `.env` created locally from `.env.example` (ignored by Git).
- **PostgreSQL & PostGIS Versions:** `PostgreSQL 16.4 (Debian 16.4-1.pgdg110+2)` and `PostGIS 3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`.
- **Migration Result:** `uv run --directory apps/api alembic upgrade head` succeeded (`0001_enable_postgis` active in `alembic_version`).
- **Backend Verification:** `ruff check .` passed; `mypy app` passed (`28 source files`); full `pytest -v` passed (`12 passed`, including `test_live_postgres_postgis_readiness_and_migrations`).
- **Frontend & Full-Stack Runtime Verification:** Live `uvicorn` (`127.0.0.1:8000`) + `next start` (`127.0.0.1:3000`) verified via HTTP (`/api/v1/health` `200`, `/api/v1/ready` `200` with `status="ready"` and PostGIS `3.4`, CORS header `http://localhost:3000`) and via Playwright Chromium navigation to `http://localhost:3000/` (dashboard rendered `Operational` backend and `ready` PostgreSQL + PostGIS status; only console entry was a `404` for `/favicon.ico`).
- **Remaining Blockers:** Domain/data blockers in Section 11 (#3 responder contacts, #4/#7 village-level historical labels, #5 live/archival CWC & Google Flood Hub access, #8–11) remain open prior to Phase 1 data ingestion.

---

## 17. Phase 1.0 Chandrapur Pilot & Data Availability Audit (25 Dec 2026)

- **Confirmed Pilot Scope:** State `Maharashtra`, District `Chandrapur` (Census 2011 code `509`, LGD code `473`, `15` talukas, `1,828` rows in DataMeet `mh.csv`), Basin `Godavari`, Rivers `Wardha`, `Wainganga`, and `Erai`, Granularity `Village/locality`, Objective `Historical flood impact estimation and decision support`.
- **Data Register:** Created [`DATA_SOURCE_REGISTER.md`](DATA_SOURCE_REGISTER.md) with verified HTTP checks, access methods, licenses, and strict status tags.
- **Verified Immediately Accessible Datasets (`VERIFIED_ACCESS` / `API_AVAILABLE`):**
  - Village boundaries: DataMeet `indian_village_boundaries` (`mh.csv` = `1,828` Chandrapur rows, `mh1.geojson`, `mh2.geojson`, `ODbL`).
  - Terrain & land cover: Copernicus DEM GLO-30 (`N19_00_E079_00`, `N20_00_E079_00` on AWS S3, `CC BY 4.0`) and ESA WorldCover (`10 m` on AWS S3, `CC BY 4.0`).
  - Historical flood metadata & stations: `INDOFLOODS` (`10.5281/zenodo.14584654`, `CC BY 4.0` — includes **Bamni/Balharsha** on Wardha with `35` events up to `2013-08-01` and **Pauni** on Wainganga with `242` events up to `2005-09-15`; **Ghugus** and **Ashti** absent); `India Flood Inventory v3` (`10.5281/zenodo.4742142`, `CC BY-NC-4.0` — `66` district-level Chandrapur records through `2023-09-09`, no village polygons); Copernicus Data Space OData API (`SENTINEL-1` GRD scenes verified for Aug–Sep 2020 [`4`], Jul–Aug 2022 [`6`], Jul 2023 [`2`], Jul 2024 [`2`]).
- **Key Feasibility & Gap Conclusions:**
  1. **Boundaries, DEM, Land Cover, Rainfall:** Feasible immediately (`DataMeet` / `LGD` / `Copernicus GLO-30` / `ESA WorldCover` / `IMD 0.25°`).
  2. **Biggest Gap #1 — Village-level flood labels:** No ready-made, verified village-level historical flood extent dataset for recent Chandrapur floods (2020–2024) is directly downloadable; labels must be derived/cross-checked from Sentinel-1 SAR scenes + Bhuvan flood layers + official DDMA Chandrapur village lists (via `chanda.nic.in` / formal DDMA request).
  3. **Biggest Gap #2 — Post-2013/2020 sub-daily river levels & forecasts:** `INDOFLOODS` flood events end in `2005` (Pauni) and `2013` (Bamni); `India-WRIS` failed standard TLS verification (`CERTIFICATE_VERIFY_FAILED`); `CWC FFS` has no documented public historical API; `Google Flood Hub` requires waitlist approval. Formal CWC/NWIC access and Flood Hub waitlist submission are required for 2020–2024 river levels and forecasts.
  4. **Whole-event holdout feasibility:** Conditionally feasible across >=3 distinct events (e.g., Aug 2020, Jul–Aug 2022, Jul 2023 / Jul 2024) **only after** village-level flood labels and corresponding river-level/dam-release records are acquired and validated.


---

## 18. Phase 1.1 Geography & GIS Foundation Log (25 Dec 2026)

- **Status:** `TESTED` (Alembic migration `0002_chandrapur_gis_foundation`, PostGIS import, API integration tests, MapLibre `/map` UI tests, and live Playwright browser verification passed).
- **Map Library Decision:** Selected `maplibre-gl` (`6.23.1`, BSD-3-Clause) with local worker bundling (`public/maplibre-gl-worker.mjs`) and offline-resilient neutral vector canvas + optional OSM tile toggle.
- **Imported PostGIS Counts (`EPSG:32644` storage with GiST spatial indexes):**
  - `data_sources`: `5` immutable source records with SHA-256 checksums.
  - `districts`: `1` (`Chandrapur`, `11,360.2571 km²`).
  - `talukas`: `15` (Census 2011 sub-districts `4064`–`4078`).
  - `localities`: `1,886` (`4` repaired via `shapely.make_valid` for ring self-intersection; `0` rejected; `73` unnamed polygons typed `unassigned_polygon`; `18` `mh.csv` rows missing geometry in `mh1.geojson`).
  - `river_segments`: `2,261` HydroRIVERS v1.0 segments (`name = NULL`, uninvented).
  - `monitoring_stations`: `4` (`Bamni (balharsha)` & `Pauni` verified CWC; `Ghugus` & `Ashti` `unverified_location` with `NULL` coords).
  - `raster_datasets`: `2` clipped `EPSG:32644` GeoTIFF derivatives (`chandrapur_dem_glo30_32644.tif` 30m, `chandrapur_worldcover_2021_32644.tif` 10m).
- **LGD Reconciliation Blocker:** Official `lgdirectory.gov.in` and `mahavillages.mahabhumi.gov.in` bulk downloads are CAPTCHA-gated; localities remain `unreconciled_no_lgd` (`lgd_code = NULL`) until an operator exports `data/raw/lgd_chandrapur_villages.csv`.
- **Full Pipeline Documentation:** Recorded in [`GIS_DATA_PIPELINE.md`](GIS_DATA_PIPELINE.md).
- **Verification Executed:** `ruff check .` (passed), `mypy app` (`38` source files, passed), `pytest -v` (`20 passed`), `pnpm lint` / `typecheck` / `test` (`7 passed`) / `next build` (passed), and live Playwright verification of `http://localhost:3000/map` (`0` console errors, `Villages (1886)`, `HydroRIVERS (2261)`, and live village inspector click verified).

---

## 19. Phase 1.2 Geographic Data Quality, River Attribution & Hydrological Features Log (25 Dec 2026)

- **Status:** `TESTED` (Alembic migration `0003_quality_features_attr`, river attribution, upstream catchment import, station quality updates, `locality_features` extraction, unit + live PostGIS integration tests, frontend Vitest + Next.js build, and live API/CORS/web server smoke check all passed).
- **Administrative Reconciliation Workflow:** Implemented UTF-8 LGD CSV schema validation (`parse_lgd_csv`), explicit `exact`/`probable`/`ambiguous`/`unmatched` matching rules (`reconcile_villages`), DB run & decision tracking (`lgd_reconciliation_runs`, `lgd_reconciliation_decisions`), manual confirm/reject endpoints preserving original geometry without silent merging, and downloadable JSON/CSV reconciliation reports (`/api/v1/geography/reconciliation/report`). Current live DB snapshot: `BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED` (`1,886` locality polygons, `73` unnamed polygons, `21` rows across `7` duplicate Census codes, `142` rows across `45` duplicate name/taluka groups, `0` LGD codes confirmed). Console labels updated to **"Locality polygons"** while unreconciled.
- **River Attribution & Upstream Catchments:** Imported `3,899` HydroRIVERS upstream catchment segments (`hydrological_scope = "upstream_catchment"`) reaching Bamni (`41195109`) and Pauni (`41169277`), bringing `river_segments` to **`6,160` rows**. Executed topology-grounded DAG attribution (`river_attribution.py`): `240` verified mainstem segments (`Wardha`, `Wainganga`, `Pranhita`), `5,813` HydroRIVERS-connected tributaries (basin attributed, `name = NULL`), and `107` disconnected segments kept strictly `unclassified`.
- **Monitoring Station Quality:** Updated `monitoring_stations` with `admin_district`, `source_crs`, `historical_data_availability`, and `last_verified_at`; `Ghugus` and `Ashti` retain `NULL` coordinates (`unverified_location`) and remain omitted from map markers.
- **Terrain, Proximity & Land-Cover Features:** Extracted and persisted **`33,948` feature rows** (`18` features across `1,886` localities under `processing_version = "phase1_2_v1"`) into `locality_features` with full provenance:
  - DEM (`chandrapur_dem_glo30_32644.tif`, `30 m`, `NoData = -9999.0`): NoData-masked slope (`0.2166°–14.1959°`, mean `1.6882°`), elevation stats (`83.73–584.08 m`, locality mean `149.42–500.57 m`), physical band `<= 190 m MSL` (`low_elevation_fraction`), and pixel coverage (`1,791` full `>= 0.99`, `95` partial `>= 0.9482`, `0` missing).
  - PostGIS river distance (`EPSG:32644`): `dist_nearest_classified_river_m` (`0–2,983.6 m`) and `dist_nearest_mainstem_river_m` (`0–65,328.8 m`), explicitly noted as not a flood-risk metric.
  - ESA WorldCover 2021 (`10 m`, `NoData = 0`): class fractions across all `1,886` localities (`1,878` full `>= 0.99`, `8` partial `>= 0.9829`, `0` missing), summing to `0.999998–1.000002` (mean `1.000000`).
- **Verification Executed (25 Dec 2026):**
  - `uv run --directory apps/api alembic upgrade head` (`0003_quality_features_attr`): passed.
  - `uv run --directory apps/api ruff check .` & `uv run --directory apps/api mypy app` (`41` source files): passed.
  - `uv run --directory apps/api pytest -v`: **`27 passed`** (`22` unit + `5` live PostGIS integration tests).
  - `pnpm --dir apps/web lint` (`0` errors), `typecheck`, `test -- --run` (`7 passed` across `3` files), `build` (Next.js `15.5.31`): all passed.
  - Live runtime verification (`uvicorn` + `next start`): `/api/v1/health` `200`, `/api/v1/ready` `200` (PostGIS `3.4`), `/api/v1/geography/reconciliation/summary` `200`, CORS `http://localhost:3000`, `WEB /` `200`, `WEB /map` `200`, `/maplibre-gl-worker.mjs` `200`.
- **Full Technical Report:** Created [`GEOGRAPHIC_DATA_QUALITY.md`](GEOGRAPHIC_DATA_QUALITY.md).
- **Remaining Blockers & Next Milestone:** Official LGD village CSV remains pending manual CAPTCHA export; `Erai` river naming & `Ghugus`/`Ashti` coordinates remain unverified; village-level historical flood labels and post-2013/2020 hydro-met/rainfall datasets remain open for **Phase 1.3 / Phase 2**.

---

## 20. DESIGN.md UI Redesign — Visual Direction B ("Duty Officer Control Desk") (25 Dec 2026)

- **Status:** `TESTED` (Implemented per approved [`DESIGN.md`](DESIGN.md) proposal and user choices; static checks, unit tests, production build, and live Playwright responsive/theme/cursor audit passed).
- **Approved Design Decisions:**
  - **Direction:** Visual Direction B (*Duty Officer Control Desk*) — Day Watch warm mineral alabaster (`#F4F1EA` / `#FAF8F3` / `#1D4D8B` cobalt) & Night Watch matte basalt charcoal (`#14171A` / `#1B2024` / `#60A5FA` blue).
  - **Themes & Persistence:** `System` default + `Light` / `Dark` segmented control persisted in `localStorage` (`flood-console-theme`) with pre-hydration bootstrap script in `layout.tsx` and dynamic MapLibre paint synchronization.
  - **Cursor Behavior:** Context-aware cursor — native OS pointer across UI controls, `crosshair` precision reticle inside active MapLibre canvas (switching to `pointer` on locality polygon hover and `grabbing` during drag), paired with live `EPSG:4326` hovered coordinate/locality telemetry readout.
  - **Navigation & Density:** Replaced fixed 3/9 sidebar with a compact top operational masthead + horizontal nav bar (`max-w-[1600px]`), responsive mobile menu, compact operational density, updated Phase 1.2 Chandrapur overview copy on `/`, and full-width 65/35 `/map` workspace.
  - **Typography & Icons:** `IBM Plex Sans` + `IBM Plex Mono` (`tabular-nums`) loaded via `next/font/google` with inline `1.6px` stroke monochrome SVGs (`Icons.tsx`); zero extra npm dependencies added.
- **Verification Executed:**
  - `pnpm --dir apps/web lint` (`eslint .`, `0` errors), `pnpm --dir apps/web typecheck` (`tsc --noEmit`), `pnpm --dir apps/web test -- --run` (`4` files, `8` tests passed including `theme.test.tsx`).
  - `pnpm --dir apps/web build` (`Next.js 15.5.31`, passed; required host network for `next/font/google`).
  - Live Playwright verification across `360px`, `390px`, `768px`, `1024px`, and `1440px` viewports on `/` and `/map` (Day Watch & Night Watch modes, `.maplibregl-canvas` `cursor: crosshair`, live PostGIS locality selection `Chandsurla`, `scrollWidth === innerWidth` across all 5 breakpoints, `0` console errors).

---

## 21. CI PostGIS Integration Seeding & Isolation Fix (25 Dec 2026)

- **Status:** `TESTED` (Root cause resolved in CI workflow, synthetic fixtures, `conftest.py`, `mypy .` typing, and isolated integration tests).
- **Root Cause:** `.github/workflows/backend-ci.yml` booted a clean empty `flood_console_test` PostGIS DB and ran `alembic upgrade head`, then executed `pytest -m integration -v` without seeding any GIS records (`data/raw/*` & `data/processed/*` are gitignored), while `test_geography_api_integration.py` previously asserted Chandrapur dev DB state (`Chandrapur`, `1,886` localities).
- **Fix Implemented:**
  - Created deterministic synthetic SRID `32644` PostGIS fixture seeder ([`../apps/api/tests/integration_fixtures.py`](../apps/api/tests/integration_fixtures.py)) and CLI runner ([`../apps/api/scripts/seed_integration_db.py`](../apps/api/scripts/seed_integration_db.py)) seeding `1` synthetic district, `2` talukas, `120` grid locality polygons (`6` unnamed), `110` attributed/unclassified river segments (`15` Wardha mainstem), `4` stations (`2` verified, `2` `NULL` coords), `2` raster metadata rows, `1,560` `locality_features` rows, and `1` pending reconciliation run + `120` decisions without downloading large rasters.
  - Added [`../apps/api/tests/conftest.py`](../apps/api/tests/conftest.py) `integration_env` fixture so CI runs directly against configured `flood_console_test`, while local dev runs auto-isolate onto sibling `flood_console_test` without modifying real Chandrapur data in `flood_console`.
  - Updated [`../apps/api/tests/__init__.py`](../apps/api/tests/__init__.py) and test type hints so strict `uv run --directory apps/api mypy .` checks all `56` files cleanly.
  - Updated [`../.github/workflows/backend-ci.yml`](../.github/workflows/backend-ci.yml) with `seed_integration_db.py` and `mypy .`.
  - Documented full CI setup & clean-database verification in [`CI_INTEGRATION_TESTING.md`](CI_INTEGRATION_TESTING.md).

---

## 22. Documentation Consolidation into `docs/` (25 Dec 2026)

- **Decision:** Consolidated `AGENT.md`, `ARCHITECTURE.md`, `COSTCUT.md`, `DESIGN.md`, `INFO.md`, and `SYSTEMDESIGN.md` from the repository root into `docs/`, retaining only [`../README.md`](../README.md) in the root directory. Updated cross-links across `README.md`, `docs/INDEX.md`, `docs/AGENT.md`, and `docs/INFO.md`.
