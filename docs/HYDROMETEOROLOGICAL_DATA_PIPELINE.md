# HYDROMETEOROLOGICAL DATA PIPELINE — Phase 1.3

> **Status:** Foundation implemented & migrated (`0004_hydromet_foundation`); external datasets (`IMD`, `GPM IMERG`, `CWC`, `DDMA`) pending acquisition.  
> **Dependencies:** Reuses `DataSource`, `District`, `Locality`, `MonitoringStation` (`Integer` PKs) and synchronous SQLAlchemy `Session`. No Redis/Celery or microservices.

## 1. Data Architecture

Provenance-aware storage is defined in `apps/api/app/models/hydrometeorology.py` and migrated in `apps/api/migrations/versions/0004_hydrometeorology_foundation.py`:

### 1.1 Rainfall Observations (`weather_observations`)
- Sources: IMD `0.25°` daily gridded rainfall, NASA GPM IMERG (`0.1°`)
- Fields: `data_source_id`, `observation_date` (UTC), `locality_id` (`Integer` FK -> `localities.id`), `raw_value_mm`, `value_mm`, `source_dataset`, `grid_coverage_fraction` (`[0, 1]`), `quality_flag`, `validation_status`, `processing_version`, `ingestion_run_id`
- Aggregation: Area-weighted polygon intersection (`EPSG:4326` grid polygons projected to `EPSG:32644` and intersected with `Locality` polygons)

### 1.2 Hydrological Observations (`hydrological_observations`)
- Sources: CWC/NWIC gauges, INDOFLOODS historical records
- Fields: `data_source_id`, `monitoring_station_id` (`Integer` FK -> `monitoring_stations.id`), `observation_time` (UTC), `measurement_type` (`"water_level"` or `"discharge"`), `raw_value`, `value`, `unit`, `normalized_unit`, `verification_status`, `quality_flag`, `processing_version`, `ingestion_run_id`
- Safeguard: Unverified stations (`Ghugus`, `Ashti`) are excluded during gauge CSV ingestion until coordinates/metadata are verified.

### 1.3 Historical Flood Events (`flood_events` & `flood_event_evidence`)
- Sources: India Flood Inventory v3, INDOFLOODS, Chandrapur DDMA records
- Fields: `event_name`, `event_type`, `start_date`, `end_date`, `district_id` (`Integer` FK -> `districts.id`), `source_record_id`, `source_references` (`JSONB`), `evidence_confidence`, `verification_status`, plus granular `flood_event_evidence` links
- Safeguard: District-level inventory events are never silently downscaled to village-level flood labels.

### 1.4 Sentinel-1 Evidence (`satellite_scenes`)
- Source: ESA Copernicus Data Space Ecosystem (CDSE)
- Fields: `data_source_id`, `scene_id`, `acquisition_date` (UTC), `orbit`, `footprint` (`Geometry("MULTIPOLYGON", srid=32644)` with GiST index), `polarization`, `product_type`, `processing_status`, `flood_extent_available`, `processing_version`, `ingestion_run_id`

## 2. Synchronous Ingestion Adapters (`apps/api/app/modules/hydrometeorology/`)

- `ingest_rainfall.py`: `ingest_imd_rainfall(...)`, `aggregate_gridded_rainfall_to_localities(...)`
- `ingest_gpm_imerg.py`: `ingest_gpm_imerg(...)` (lazy optional `h5py`/`xarray` imports)
- `ingest_hydrology.py`: `ingest_cwc_gauge_data(...)`, `ingest_indofloods_events(...)`
- `ingest_satellite.py`: `ingest_sentinel1_metadata(...)`, `normalize_sentinel1_scenes(...)`

Every adapter uses synchronous `Session`, registers immutable provenance via `register_data_source()`, and records runs in `data_ingestion_runs`.

## 3. Read-Only API Endpoints (`apps/api/app/api/v1/hydrometeorology.py`)

Mounted under `/api/v1/hydrometeorology`:
- `GET /api/v1/hydrometeorology/rainfall`
- `GET /api/v1/hydrometeorology/hydrology`
- `GET /api/v1/hydrometeorology/flood-events`
- `GET /api/v1/hydrometeorology/satellite-scenes`
- `GET /api/v1/hydrometeorology/data-availability`

## 4. Implementation Status Checklist

- [x] Hydrometeorology models & Alembic migration `0004_hydromet_foundation`
- [x] Synchronous area-weighted rainfall, GPM, CWC/INDOFLOODS, and Sentinel-1 adapters
- [x] Read-only paginated `/api/v1/hydrometeorology/*` API endpoints + Pydantic schemas
- [x] Accessible token-styled `WeatherChart` component + unit tests
- [ ] Real IMD / GPM / CWC / DDMA dataset acquisition & PostGIS ingestion (blocked on external data access)
- [ ] Full station hydrograph & event timeline workspace route (`/hydrometeorology`)

**Strict rule:** Never fabricate observations. Missing external data remains explicitly `0` / unobserved until verified files are ingested.
