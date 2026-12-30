# Phase 1.3 Hydrometeorological Pipeline — Acceptance & Remediation Report

**Phase:** 1.3 Hydrometeorological Data & Historical Flood Event Foundation (Remediated in Phase A)  
**Status:** `TESTED_FOUNDATION_PENDING_EXTERNAL_DATA`  
**Updated:** 2026-12-30  
**Base:** SentinelAI · Chandrapur Flood Action Console (`EPSG:32644` storage / `EPSG:4326` API)

---

## 1. Executive Summary

Phase 1.3 establishes the **schema, Alembic migration, synchronous ingestion adapters, read-only API surface, and UI chart primitive** for rainfall, river gauge observations, historical flood events, and Sentinel-1 scene metadata in Chandrapur District.

During Phase A architecture auditing (`docs/GIS_DATA_ARCHITECTURE_REVIEW.md`, `docs/BACKEND_ARCHITECTURE_REVIEW.md`, `docs/FRONTEND_ARCHITECTURE_REVIEW.md`), an earlier draft of this report was found to contain unverified ingestion counts and references to non-existent components (`DataAvailabilityDashboard.tsx`, `recharts`, `async_session`). Those defects and inaccurate claims have been remediated:

- **No fabricated observations or labels:** `0` rainfall observations, `0` hydrological time-series rows, `0` flood events, and `0` satellite scenes are currently loaded in PostgreSQL (`data/raw/` holds only Phase 1.1–1.2 GIS/DEM/WorldCover/HydroRIVERS/INDOFLOODS metadata). Only the `4` Phase 1.2 `monitoring_stations` rows (`2` verified CWC, `2` unverified placeholders) exist.
- **No ML flood prediction:** No flood impact model is trained or exposed.
- **No district-to-village label conversion:** District-level inventory events remain scoped to `districts.id`.

---

## 2. Database Schema & Migration (`0004_hydromet_foundation`)

Implemented in [`apps/api/app/models/hydrometeorology.py`](../apps/api/app/models/hydrometeorology.py) and migrated via [`apps/api/migrations/versions/0004_hydrometeorology_foundation.py`](../apps/api/migrations/versions/0004_hydrometeorology_foundation.py):

| Table | Key Foreign Keys | Integrity & Indexes |
|---|---|---|
| `data_ingestion_runs` | — | `uq_ingestion_run_name_time (run_name, started_at)` |
| `weather_observations` | `data_source_id` (UUID), `locality_id` (`Integer` -> `localities.id`), `ingestion_run_id` | `uq_weather_observation_source_date_locality` (`postgresql_nulls_not_distinct=True`), `(locality_id, observation_date)` index |
| `hydrological_observations` | `data_source_id` (UUID), `monitoring_station_id` (`Integer` -> `monitoring_stations.id`), `ingestion_run_id` | `uq_hydro_observation_source_station_time_type` (`postgresql_nulls_not_distinct=True`), `(monitoring_station_id, measurement_type, observation_time)` index |
| `flood_events` | `district_id` (`Integer` -> `districts.id`), `ingestion_run_id` | `uq_flood_event_name_source_record` (`postgresql_nulls_not_distinct=True`) |
| `flood_event_evidence` | `flood_event_id` (UUID), `source_id` (UUID), `ingestion_run_id` | `uq_event_evidence_source` (`postgresql_nulls_not_distinct=True`) |
| `satellite_scenes` | `data_source_id` (UUID), `ingestion_run_id` | `footprint Geometry("MULTIPOLYGON", srid=32644)` with GiST index `idx_satellite_scenes_footprint`, `uq_satellite_scene_source_id` |

---

## 3. Synchronous Ingestion Adapters (`apps/api/app/modules/hydrometeorology/`)

| Adapter | File | Capabilities & Safeguards |
|---|---|---|
| IMD / Gridded Rainfall | `ingest_rainfall.py` | Sync SQLAlchemy `Session`; constructs `EPSG:4326` grid polygons, reprojects to `EPSG:32644`, computes **area-weighted precipitation** over `Locality` polygons (`coverage_fraction` bounded `[0, 1]`), idempotent `ON CONFLICT DO NOTHING` |
| GPM IMERG | `ingest_gpm_imerg.py` | Sync `Session`; lazy optional `h5py`/`xarray` imports with explicit `RuntimeError` if absent; 2D `np.meshgrid` alignment; explicit `observation_date` required; reuses area-weighted locality aggregation |
| CWC Gauge & INDOFLOODS | `ingest_hydrology.py` | Sync `Session`; matches `MonitoringStation.station_code`; excludes unverified stations (`verification_status` outside `{"verified_cwc", "verified"}`); separates `water_level` (`m`) vs `discharge` (`cms`); stores `FloodEvent` at district level (`district_id`) only |
| Sentinel-1 Metadata | `ingest_satellite.py` | Sync `Session`; validates & converts GeoJSON/WKT footprints to `EPSG:32644` `MultiPolygon` (`from_shape`); idempotent insert |

---

## 4. Read-Only API Endpoints (`apps/api/app/api/v1/hydrometeorology.py`)

Mounted under `/api/v1/hydrometeorology` (no unauthenticated local `file_path` ingestion endpoints are exposed):

- `GET /api/v1/hydrometeorology/rainfall` — paginated (`items`, `pagination`) with `locality_id`, `start_date`, `end_date` filters
- `GET /api/v1/hydrometeorology/hydrology` — paginated (`items`, `pagination`) with `station_id`, `start_date`, `end_date` filters
- `GET /api/v1/hydrometeorology/flood-events` — paginated (`items`, `pagination`) with `district_id` filter
- `GET /api/v1/hydrometeorology/satellite-scenes` — paginated (`items`, `pagination`) with `start_date`, `end_date` filters
- `GET /api/v1/hydrometeorology/data-availability` — live database counts across rainfall, stations, flood events, and satellite scenes

---

## 5. Frontend Integration (`apps/web`)

- `apps/web/src/features/hydrometeorology/components/WeatherChart.tsx` (re-exported at `apps/web/src/components/Hydrometeorology/WeatherChart.tsx`): dependency-free, token-styled accessible SVG bar chart + tabular view toggle wired to `/api/v1/hydrometeorology/rainfall` via `api-client.ts` + Zod validation, with `AbortController` cleanup, chronological date sorting, loading skeleton, explicit `0 observations` empty state, and retryable error alert.

---

## 6. External Data Dependencies (Pending Acquisition)

| Source | Status | Required Action |
|---|---|---|
| CWC / NWIC historical & live gauge time series (post-2013/2020) | Pending formal approval | Submit CWC Hydrological Data Request & verify `Ghugus`/`Ashti` coordinates |
| NASA GPM IMERG V07 real datasets | Pending NASA Earthdata credentials | Configure authenticated download & optional `xarray`/`h5py` if HDF5/NetCDF ingest is run |
| IMD `0.25°` daily gridded rainfall archives | Public download pending acquisition | Download Chandrapur + upstream Wardha/Wainganga basin years |
| Google Flood Hub API | Waitlist pending | Request access approval |
| Chandrapur DDMA village-level flood lists & Sentinel-1 masks | Pending DDMA request / CDSE download | Acquire verified village inundation records without fabricating labels |
