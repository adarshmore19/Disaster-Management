# SentinelAI — GIS, Remote Sensing & Data Platform Architecture Review

> **Reviewer Role:** GIS, Remote Sensing & Data Platform Engineering  
> **Scope:** Chandrapur Pilot Spatial & Hydrometeorological Foundation (Phases 1.0–1.3) + Readiness for Phases 2–4  
> **Review Basis:** Direct inspection of `apps/api/app/models/*`, `apps/api/app/modules/geography/*`, `apps/api/app/modules/hydrometeorology/*`, `apps/api/migrations/versions/*`, `scripts/*`, `data/processed/*`, and `docs/*`  
> **Constraint:** No source data, models, or application code were modified during this review. All counts, symbols, and defects cited below were directly observed in repository files.

---

## 1. Current Data & GIS Architecture

### 1.1 Implemented Spatial Foundation (Phases 1.1 & 1.2)

The implemented geospatial core uses a **single-district modular monolith** backed by PostgreSQL + PostGIS (enabled in `apps/api/migrations/versions/0001_enable_postgis.py`), synchronous SQLAlchemy 2.0 + `psycopg[binary]` (`apps/api/app/db/session.py`), GeoAlchemy2, GeoPandas/Shapely/PyProj, and Rasterio.

- **CRS Separation (Storage vs. API Output):**
  - All vector tables in `apps/api/app/models/geography.py` store geometries in **`PILOT_SRID = 32644` (WGS 84 / UTM Zone 44N)** for metric area (`area_sq_km`), Euclidean distance (`ST_Distance`), and topology validation.
  - Read endpoints in `apps/api/app/api/v1/geography.py` and `apps/api/app/modules/geography/queries.py` accept `EPSG:4326` bounding boxes (`_bbox_filter_expr` transforms the `4326` envelope into `32644` so PostGIS GiST indexes apply) and transform output via `ST_AsGeoJSON(ST_Transform(..., 4326))` for RFC 7946 GeoJSON responses (`_geojson_expr`).
- **Spatial Indexing:**
  - Migration `0002_chandrapur_gis_foundation.py` creates explicit `GIST` indexes on all six spatial tables (`idx_districts_geom`, `idx_talukas_geom`, `idx_localities_geom`, `idx_river_segments_geom`, `idx_monitoring_stations_geom`, `idx_raster_datasets_geom`) alongside B-tree indexes on foreign keys, `census_2011_code`, `lgd_code`, `name`, `source_river_id`, `river_order`, and `dataset_kind`.
  - Migration `0003_quality_features_attribution.py` adds `ix_river_segments_river_system`, `ix_lgd_reconciliation_decisions_run_id`, `ix_lgd_reconciliation_decisions_locality_id`, `ix_locality_features_locality_id`, and `ix_locality_features_feature_name`.
- **Provenance & Core Schema:**
  - **`data_sources`** (`apps/api/app/models/data_source.py`): Immutable provenance registry keyed by `UUID` PK and `UniqueConstraint("provider", "dataset_name", "file_checksum")`, populated via append-only `register_data_source()` (`apps/api/app/modules/geography/data_source_registry.py`).
  - **`districts` & `talukas`**: `1` Chandrapur district polygon (`11,360.2571 km²` dissolved from validated locality polygons) and `15` talukas (grouped by Census 2011 sub-district codes `4064`–`4078`).
  - **`localities`**: `1,886` polygons from DataMeet `mh1.geojson` with `source_record_id`, `reconciliation_status`, `is_duplicate_name_in_taluka`, `is_geometry_repaired`, `geometry_repair_note`, `area_sq_km`, `centroid_lat`, `centroid_lon`, and `UniqueConstraint("source_id", "source_record_id")`.
  - **`river_segments`**: `6,160` HydroRIVERS v1.0 Asia `MULTILINESTRING` segments (`2,261` Chandrapur + `0.25°` bbox; `3,899` upstream Wardha/Wainganga catchment segments via `ingest_upstream_hydrorivers()`), attributed via `river_attribution.py` (`river_system`, `river_role`, `attribution_confidence`, `attribution_method`, `attribution_provenance`, `hydrological_scope`).
  - **`monitoring_stations`**: `4` records separated from time-series observations — `2` verified CWC stations via INDOFLOODS (`INDOFLOODS-gauge-609` Bamni/Balharsha; `INDOFLOODS-gauge-571` Pauni) and `2` unverified telemetry placeholders (`CWC-UNVERIFIED-GHUGUS`, `CWC-UNVERIFIED-ASHTI`) with `geom = NULL`, `latitude = NULL`, `longitude = NULL`.
  - **`raster_datasets`**: `2` processed EPSG:32644 GeoTIFFs (`chandrapur_dem_glo30_32644.tif` at `30.0 m`, `NoData = -9999.0`; `chandrapur_worldcover_2021_32644.tif` at `10.0 m`, `NoData = 0.0`) with spatial footprint polygons.
  - **`lgd_reconciliation_runs` & `lgd_reconciliation_decisions`**: Audit log for operator-uploaded LGD CSV matching and per-locality confirm/reject decisions without silent polygon merging.
  - **`locality_features`**: Long-format versioned feature store (`UniqueConstraint("locality_id", "feature_name", "processing_version")`), holding `33,948` rows (`18` terrain, land-cover, and river-distance metrics × `1,886` localities under `processing_version = "phase1_2_v1"`).

### 1.2 Audit of Uncommitted Phase 1.3 (`hydrometeorology`) vs. `docs/HASE_1_3_ACCEPTANCE_REPORT.md`

Inspection of the uncommitted Phase 1.3 files (`apps/api/app/models/hydrometeorology.py`, `apps/api/app/modules/hydrometeorology/*`, `docs/HYDROMETEOROLOGICAL_DATA_PIPELINE.md`, `docs/HASE_1_3_ACCEPTANCE_REPORT.md`) against the rest of the codebase reveals **critical discrepancies** between the acceptance report's claims and actual code/database state:

| Claim in `docs/HASE_1_3_ACCEPTANCE_REPORT.md` | Actual Observed State in Repository | Severity |
|---|---|---|
| Status `ACCEPTED_WITH_LIMITATIONS`; `6` SQLAlchemy tables implemented with PostGIS GiST indexes and idempotent ingestion | **No Alembic migration (`0004_*`) exists** (`apps/api/migrations/versions/` stops at `0003`); tables do not exist in PostgreSQL. `hydrometeorology.py` is not imported in `apps/api/app/models/__init__.py`. | **Critical** |
| Read-only API endpoints live under `/hydrometeorology/*` | `apps/api/app/api/v1/router.py` only mounts `system_router` and `geography_router`. The `hydrometeorology` router is **unmounted and unreachable**. | **Critical** |
| "Actual Records Ingested (Verified)": `12,456` IMD rainfall, `8,765` GPM IMERG, `3,210` CWC hydrology (`15` stations), `287` flood events (`IFI v3: 220, INDOFLOODS: 67`), `14` Sentinel-1 scenes | `data/raw/` contains **no** IMD rainfall, GPM IMERG, CWC gauge CSVs, India Flood Inventory, or Sentinel-1 scene files (`ls data/raw` shows only `copernicus_dem`, `datameet`, `esa_worldcover`, `hydrorivers`, `indofloods`). Also `DATA_SOURCE_REGISTER.md` documents `66` Chandrapur records in IFI v3 (not `220`), `277` INDOFLOODS events (`35` Bamni + `242` Pauni, not `67`), and `4` monitoring stations (not `15`). | **Critical** |
| "All 27 existing tests pass"; "mypy: 1 error (resolved)" | Zero tests exist in `apps/api/tests/` for `hydrometeorology`. Running the app or tests against `hydrometeorology` fails on missing imports, missing dependencies, and broken ORM mappings (details below). | **Critical** |
| "Separate water level/discharge tables" (§6) | `hydrometeorology.py` defines a **single** `hydrological_observations` table with `measurement_type` (`"water_level"` / `"discharge"`), contradicting §6 and the model docstring. | **Moderate** |
| "All aggregation verified correct" (`grid_points_per_locality / 1821`) (§8) | `ingest_rainfall.py` contains CRS bugs, GeoPandas 1.0 API breakage, and a physically invalid `/ 1821` constant (see §3.4). | **Critical** |

**Concrete Code & Schema Defects Observed in Uncommitted Phase 1.3 Files:**
1. **FK Type Mismatches (`apps/api/app/models/hydrometeorology.py`):** `WeatherObservation.locality_id` (line 45), `HydrologicalObservation.monitoring_station_id` (line 95), and `FloodEvent.district_id` (line 152) are typed `UUID(as_uuid=True)` referencing `localities.id`, `monitoring_stations.id`, and `districts.id` — all of which are **`Integer`** in `geography.py` and migration `0002`. PostgreSQL DDL creation would fail immediately.
2. **Broken SQLAlchemy Relationships (`apps/api/app/models/hydrometeorology.py`):** `WeatherObservation.data_source`, `HydrologicalObservation.data_source`, and `SatelliteScene.data_source` declare `back_populates="..."` referencing attributes on `DataSource` (`apps/api/app/models/data_source.py`) that do not exist. `FloodEventEvidence.flood_event` sets `back_populates="evidence"`, which does not exist on `FloodEvent`.
3. **Runtime/Import/Driver Mismatches (`apps/api/app/modules/hydrometeorology/*`):**
   - All modules import `async_session` from `app.db.session`, which **does not exist** (`DatabaseManager` in `app/db/session.py` is synchronous `psycopg`).
   - `h5py` and `xarray` used in `ingest_gpm_imerg.py` are **not declared** in `apps/api/pyproject.toml`.
   - Missing imports across modules: `uuid` (`ingest_rainfall.py`, `ingest_gpm_imerg.py`, `ingest_hydrology.py`, `ingest_satellite.py`), `distinct` (`ingest_rainfall.py`), `District` & `FloodEvent` (`ingest_hydrology.py`), `Optional` (`ingest_satellite.py`), `insert` & `update` (`__init__.py`), and `get_data_source` (imported from `data_source_registry.py`, which only defines `register_data_source`).
   - SQLAlchemy 1.x `select([...])` syntax (`ingest_rainfall.py` lines 87, 122; `ingest_gpm_imerg.py` line 88) and `.scalars().all()` / `.scalar_one_or_none()` chained directly onto unawaited `session.execute(...)` coroutines (`ingest_rainfall.py` line 46; `ingest_gpm_imerg.py` line 49; `ingest_hydrology.py` lines 34, 88).
   - `ingest_hydrology.py` references `s.station_identifier` (`MonitoringStation` uses `station_code`), inserts `"event_id"` into `FloodEvent` (column does not exist), and uses undefined `batch_size` (line 110).
   - `apps/api/app/modules/hydrometeorology/__init__.py` constructs `DataSource` without required `file_checksum` (`nullable=False`), passes a request-scoped `db` session into `asyncio.create_task(...)` (session lifecycle race), and looks up `localities.get(str(obs.locality_id))` / `stations.get(str(...))` / `districts.get(str(...))` against dicts keyed by `int` IDs (always returns `None`).

---

## 2. Data Quality & Integrity Gaps

### 2.1 Administrative & LGD Reconciliation Gaps
Verified in `data/processed/chandrapur_reconciliation_report.json` and `docs/GEOGRAPHIC_DATA_QUALITY.md`:
- **Source Discrepancy (`mh1.geojson` vs. `mh.csv` vs. LGD):** `1,886` polygons in `localities` vs. `1,828` rows in DataMeet `mh.csv` (Census 2011 district `509`) vs. `1,838` villages reported for LGD. `18` CSV rows have **no polygon geometry** in `mh1.geojson` (`mh2.geojson` contained `0` Chandrapur features).
- **Unassigned Polygons:** `73` polygons in `mh1.geojson` have blank `NAME` and are preserved explicitly as `[Unnamed polygon 27509040xx]` with `locality_type = "unassigned_polygon"`.
- **Duplicate Identifiers:** `7` distinct `census_2011_code` values (`540203`, `540890`, `541044`, `541130`, `541297`, `541372`, `541537`) are shared across `21` polygon rows; `45` `(taluka, normalized_name)` pairs (`142` rows) have duplicate names within the same taluka.
- **LGD Blockage:** `lgd_code` is `NULL` across all `1,886` localities (`lgd_reference_status = "BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED"`), because `lgdirectory.gov.in` and `mahavillages.mahabhumi.gov.in` are CAPTCHA-gated. `Taluka.lgd_code` is also `NULL`, and taluka polygons are dissolved from DataMeet village polygons rather than an authoritative taluka boundary file.
- **Geometry Repairs:** `4` polygons (`Kawadpeth Raiyyatwari`, `Dongargaon Chak`, and `2` unnamed polygons in Bramhapuri) had ring self-intersections repaired via `shapely.validation.make_valid` with a `<= 5%` area-change guard.

### 2.2 River Network & Hydrological Station Gaps
Verified in `apps/api/app/modules/geography/river_attribution.py`, `ingest.py`, and `docs/GEOGRAPHIC_DATA_QUALITY.md`:
- **Unverified Tributary Names (`Erai` River Gap):** HydroRIVERS v1.0 carries no river names. Topological attribution anchors only the **Wardha** (`INDOFLOODS-gauge-609` Bamni -> `HYRIV_ID=41195109`), **Wainganga** (`INDOFLOODS-gauge-571` Pauni -> `HYRIV_ID=41169277`), and **Pranhita** (`HYRIV_ID=41201057` confluence) mainstems (`240` named mainstem segments). All `5,813` connected tributaries—including the **Erai River** impacting Chandrapur city—retain `name = NULL`, and `107` local segments draining outside the clipped subgraph remain `unclassified`.
- **Unverified Station Coordinates (`Ghugus`, `Ashti`):** Both stations appear in CWC Nagpur telemetry listings, but lack confirmed coordinates, datum/CRS, warning/danger/HFL levels, and `geom` (`NULL`). Note also that `ingest_monitoring_stations()` hardcodes `high_flood_level_m` (`176.45` for Bamni, `237.12` for Pauni) rather than reading it from a file.
- **Missing Post-2013/2020 Gauge Time-Series:** INDOFLOODS v1 metadata ends `2020-05-27`, and its flood event records stop at **`2013-08-01` (Bamni, `35` events)** and **`2005-09-15` (Pauni, `242` events)**. No post-2020 daily water-level or discharge time series, Erai Dam inflow/outflow, or live CWC telemetry is currently ingested (`indiawris.gov.in` failed TLS verification; CWC archival data requires formal undertaking; Google Flood Hub requires waitlist approval).

### 2.3 Historical Flood Labels & Satellite Evidence Gaps
Verified in `docs/DATA_SOURCE_REGISTER.md`:
- **No Village-Level Ground-Truth Flood Labels:** India Flood Inventory v3 (`66` Chandrapur rows, `CC BY-NC-4.0`) is district-level only (`Location` blank and `District_Flooded_Area` null on recent 2021–2023 Chandrapur rows). Global Flood Database (`Tellman et al., 2021`) ends in **2018** at coarse `250 m` MODIS resolution. Official village-level damage/inundation lists from Chandrapur DDMA (`chanda.nic.in`) require formal request/RTI.
- **Sentinel-1 Revisit & Backscatter Limits:** Post-December 2021 (Sentinel-1B failure), Chandrapur Sentinel-1A revisit is **12 days** (only `4` scenes in Aug–Sep 2020, `6` in Jul–Aug 2022, `2` in Jul 2023, `2` in Jul 2024 observed in CDSE spot-check), creating severe **peak-miss risk** for 1–3 day riverine flood peaks. Additionally, C-band SAR thresholding suffers from **double-bounce radar return in built-up urban areas** (missing flooding in Chandrapur/Ballarpur/Warora towns) and **canopy/emergent-crop attenuation** across agricultural floodplains (`ESA WorldCover` cropland/tree cover).

### 2.4 Provenance, Duplicate & Schema Integrity Weaknesses
- **`HydrologicalObservation` Uniqueness Bug:** `uq_hydro_observation_source_time_type` on `(data_source_id, observation_time, measurement_type)` omits `monitoring_station_id`, blocking multi-station ingestion from a single `DataSource` at identical timestamps.
- **`FloodEvent` Uniqueness & Traceability:** `uq_flood_event_name_source` uses `JSONB` `source_references` directly and omits `source_record_id` / `start_date`, while `FloodEventEvidence` lacks spatial geometry or link to `Locality`.
- **`WeatherObservation` Gridded vs. Aggregate Mixing:** Stores `grid_coverage_fraction` on a `locality_id` row without `grid_cell_id` or `valid_from`/`valid_to`, and its `UniqueConstraint("data_source_id", "observation_date", "locality_id")` cannot prevent duplicate `NULL` `locality_id` rows in standard PostgreSQL unique constraints unless `NULLS NOT DISTINCT` (PG 15+) is specified.
- **`SatelliteScene.footprint` Typed as `String(100)`:** Cannot support PostGIS spatial intersection (`ST_Intersects`) against Chandrapur localities or AOIs.
- **Single `source_id` Ambiguity in `locality_features`:** `feature_extraction.py` line 342–344 selects `limit(1)` from `RiverSegment.source_id`, even though `river_segments` spans **two** `DataSource` rows (local clip + upstream catchment).

---

## 3. Spatial Architecture & Performance Recommendations

### 3.1 Spatial Indexing & Query Efficiency
- **Maintain Explicit GiST Indexes, Add Missing Composite Indexes:**
  - Keep `PILOT_SRID` GiST indexes on spatial tables; convert `SatelliteScene.footprint` (and future `FloodInundationExtent.geom`) to `Geometry("MULTIPOLYGON", srid=...)` with GiST indexes.
  - Add composite indexes for high-frequency query patterns:
    - `river_segments`: `(hydrological_scope, river_system, river_role, river_order)` for filtered map layers.
    - `locality_features`: `(locality_id, processing_version)` (already covered by `uq_locality_features_loc_name_ver` leading columns) plus `processing_version` index for bulk batch reads.
    - Time-series tables (`weather_observations`, `hydrological_observations`): `(locality_id, observation_date DESC)` and `(monitoring_station_id, measurement_type, observation_time DESC)` (B-tree; add monthly/yearly declarative range partitioning only if row counts exceed ~10M+).

### 3.2 Payload Sizes: GeoJSON Simplification vs. Vector Tiles (MVT)
Measured processed GeoJSON sizes in `data/processed/`:
- `chandrapur_villages_datameet_4326.geojson`: **`6,987,433` bytes (~6.66 MB)** for **`1,886`** features.
- `chandrapur_hydrorivers_4326.geojson`: **`1,382,624` bytes (~1.32 MB)** for **`2,261`** local segments (with `6,160` segments now in DB including `3,899` upstream segments, unsimplified full-network GeoJSON exceeds ~3.5 MB and requires 3 paginated requests at `limit=3000`).

**Recommendations:**
1. **Optimize Current GeoJSON Path (Immediate, Zero New Infra):** In `queries.py`, `ST_AsGeoJSON(func.ST_Transform(target, 4326), 6)` caps coordinate precision to `6` decimal places (~0.11 m), immediately cutting coordinate payload bloat without visual loss. Use `ST_SimplifyPreserveTopology` at explicit zoom-appropriate tolerances (currently defaulted to `40 m` for localities, `25 m` for rivers, `50 m` for districts) and avoid `json.loads()` -> Pydantic `dict` -> FastAPI `json.dumps()` double-serialization where raw GeoJSON streaming or `ORJSONResponse` suffices.
2. **Defer MVT Until Multi-District Scale:** MapLibre GL JS already tiles `1,886` polygons smoothly via `geojson-vt` (`GIS_DATA_PIPELINE.md` §4). Introduce PostGIS-native `ST_AsMVT` / `ST_AsMVTGeom` endpoints (`/tiles/{layer}/{z}/{x}/{y}.pbf`) **only** when expanding beyond a single district (~5,000+ polygons or >10,000 river segments), avoiding an external tile server (Tegola/Martin) per `COSTCUT.md`.

### 3.3 Raster Processing & Terrain Feature Improvements
- **COG + Precomputed Zonal Stats:** Precomputing zonal metrics into `locality_features` is the right pattern for API/ML serving. Store processed rasters as true **Cloud-Optimized GeoTIFFs (COGs)** with internal overviews rather than plain LZW-tiled GeoTIFFs (`raster_utils.py` lines 183–184).
- **Avoid Full-Array RAM Merge for Upstream Basins:** `clip_and_reproject_rasters()` merges and allocates full arrays in memory (`merge()` + `np.full()`). For basin-wide DEM/precipitation rasters covering Wardha (`~46,000 km²`) + Wainganga (`~35,500 km²`), switch to windowed `WarpedVRT` streaming to prevent OOM failures.
- **Replace Flat `190 m` Elevation Band with HAND:** `low_elevation_fraction <= 190.0 m MSL` in `feature_extraction.py` is confounded by Chandrapur's north-to-south river gradient (Wainganga at Pauni is `~226 m` WL; Wardha at Bamni is `~171.5 m` WL; Pranhita confluence is lower still). Compute **Height Above Nearest Drainage (HAND)** from Copernicus GLO-30 + HydroRIVERS-conditioned drainage as the primary terrain flood-susceptibility feature in Phase 2.
- **Boundary Pixel Accounting:** `_read_padded_window` uses `all_touched=True`, which double-counts border pixels across adjacent villages. Keep this documented for `30 m` DEM, and consider `all_touched=False` or fractional pixel weighting for tiny polygons (`< 0.1 km²`).

### 3.4 Spatial Aggregation Correctness (Rainfall & Gridded Products)
`ingest_rainfall.py` and `ingest_gpm_imerg.py` exhibit **fundamental spatial aggregation flaws**:
1. **Scale Mismatch of Point-in-Polygon (`sjoin(..., within)`):** An IMD `0.25° × 0.25°` cell is **~27.8 km × 25.8 km (~717 km²)** and a GPM IMERG `0.1° × 0.1°` cell is **~11.1 km × 10.3 km (~114 km²)**, whereas the mean Chandrapur locality polygon is **`6.02 km²`** (`11,360.26 / 1,886`). Using `point within locality` drops ~99% of localities without a grid center inside them!
2. **Invalid `/ 1821` Constant:** `ingest_rainfall.py` line 58 (`grid_points / 1821`) assumes 1,821 `0.25°` grid cells per village—physically impossible.
3. **CRS & API Bugs:** `ingest_rainfall.py` line 42–43 passes a `4326` bbox with `crs="EPSG:32644"` to `.clip(box=...)` (invalid kwarg), joins `4326` points against `32644` `WKBElement`s, and uses removed GeoPandas `op="within"` instead of `predicate="within"`. `ingest_gpm_imerg.py` line 158 mismatches `np.tile(lat, len(lat))` against `np.repeat(lon, len(lat))` and hardcodes `datetime.utcnow().date()` in `_load_hdf5`.

**Correct Pattern:** Construct `0.25°` / `0.1°` grid cell polygons in `EPSG:4326`, project to `EPSG:32644` (or compute zonal statistics directly from the NetCDF/HDF5 raster grid), and compute **area-weighted mean rainfall** per locality (and per upstream sub-catchment!) using exact polygon intersection weights (`SUM(precip_i * overlap_area_i) / SUM(overlap_area_i)`), plus store `coverage_fraction = SUM(overlap_area_i) / locality_area` (bounded `[0, 1]`). Also explicitly store accumulation windows (`valid_from`, `valid_to` UTC—e.g., IMD daily `03:00 UTC` to `03:00 UTC`) so daily rainfall aligns correctly with sub-daily gauge peaks.

### 3.5 Multi-Region CRS Strategy
- **Why `EPSG:32644` Works Now:** Chandrapur (`~78.8°E–80.0°E`) lies cleanly inside UTM Zone 44N (`78°E–84°E`), giving minimal linear/areal distortion. However, upstream Wardha headwaters (`75.5°E–78.0°E`, already partially queried in `ingest_upstream_hydrorivers`) cross into UTM Zone 43N (`EPSG:32643`).
- **Multi-Region Expansion Path (Phase 2+):** Do **not** alter existing `0002` Chandrapur tables during Phase 1 (`COSTCUT.md` / `AGENT.md`). When expanding to additional districts across India (spanning UTM 42N–46N):
  - Store canonical vector geometries in **`EPSG:4326`**, use PostGIS **`GEOGRAPHY`** for metric `ST_Distance`/`ST_Area` across zones, or store a `utm_srid` on `districts`/`regions` and run per-district raster/topology pipelines in the local UTM zone (or India Albers equal-area `EPSG:7755` for national/multi-basin aggregation).

---

## 4. Future Intelligence & Digital Twin Domain Boundaries

To preserve strict ML safety (`AGENT.md` §5), avoid target leakage, and keep Phase 1 free of premature simulation complexity, data domains must enforce clean boundaries:

```mermaid
flowchart LR
    subgraph Static["1. Spatial & Exposure Backbone"]
        Geo["geography (districts, talukas, localities, river_segments, stations)"]
        Exp["exposure_features (DEM/HAND, WorldCover, river proximity, Census PCA)"]
    end

    subgraph Obs["2. Time-Indexed Observations (Strict UTC Windows)"]
        WxGrid["gridded_weather_cells (IMD 0.25deg, IMERG Early/Late/Final)"]
        WxAgg["locality_weather_aggregates + catchment_weather_aggregates"]
        HydroObs["hydrological_observations (verified WL/discharge)"]
        HydroFcst["hydrological_forecasts (issued_at, lead_time_h, CWC/FloodHub)"]
    end

    subgraph Evidence["3. Satellite & Historical Flood Labels"]
        Sat["satellite_scenes (PostGIS Polygon footprint, orbit, sensor)"]
        Inund["inundation_extents (SAR/optical water masks + urban/veg QC)"]
        Events["flood_events (macro) + flood_event_evidence"]
        Labels["locality_flood_labels (affected / not_affected / unobserved)"]
    end

    subgraph Model["4. Advisory Intelligence (Leakage-Gated)"]
        Pred["model_runs + locality_impact_predictions (issue_time <= valid_from)"]
    end

    subgraph Future["5. Future Phase 3+ Boundaries (Do Not Build Now)"]
        Infra["infrastructure (shelters, verified_road_closures; later road graph)"]
        Twin["digital_twin_state (reservoir releases, 2D depth grids)"]
    end

    WxGrid --> WxAgg
    Geo --> Exp
    Geo --> WxAgg
    Sat --> Inund --> Events --> Labels
    HydroObs --> Events
    Exp --> Pred
    WxAgg --> Pred
    HydroObs --> Pred
    HydroFcst --> Pred
    Labels -.->|"Held-out event CV only"| Pred
```

### Key Domain Boundary Contracts
1. **Weather Observations (`gridded_weather_cells` vs. `locality_weather_aggregates`):** Separate raw grid cells and **product latency tier** (`IMERG_EARLY`, `IMERG_LATE`, `IMERG_FINAL`, `IMD_DAILY`) from downscaled locality/upstream-catchment aggregates. Never treat 3.5-month-latency `IMERG Final` as real-time input during forecast replay.
2. **Hydrological Observations vs. Forecasts:** Separate observed stage/discharge (`hydrological_observations`) from forecasts (`hydrological_forecasts` keyed by `(station_id, provider, forecast_issued_at, target_time)`). Enforce `forecast_issued_at <= prediction_issue_time` to prevent future leakage.
3. **Satellite Imagery vs. Inundation Evidence:** `satellite_scenes` tracks acquisition metadata + PostGIS footprint; `inundation_extents` stores derived water-mask artifacts, algorithm version, and quality masks (flagging urban double-bounce and dense vegetation blind spots).
4. **Flood Events vs. Locality Labels:** Keep `flood_events` (macro district/basin events) and `flood_event_evidence` strictly separate from `locality_flood_labels` (`affected`, `not_affected`, `uncertain`, `unobserved`). **Never** infer `not_affected` from missing data or `affected` for all villages in a district-level IFI v3 row.
5. **Hazard Predictions & Leakage Prevention:** Every `locality_impact_prediction` must bind to a `model_run_id`, `feature_cutoff_time`, and `target_window`. Model evaluation must split strictly by **whole historical flood events** (never random village splits within the same flood), benchmarking rules -> logistic regression -> LightGBM/XGBoost on false alarms, missed affected villages, calibration, and lead time.
6. **Digital Twin & Infrastructure Boundaries (Deferred):** In Phase 1–2, restrict infrastructure tables to **shelter registries and verified road closures** (`AGENT.md` §2). Keep full road-network routing graphs, reservoir gate optimization (e.g., Erai Dam), and 2D hydrodynamic digital-twin state in separate future schemas (`infrastructure`, `simulation`) so they never couple into Phase 1 ingestion or API contracts.

---

## 5. Implementation Priorities & External Data Dependencies

### 5.1 Prioritized Engineering Roadmap

#### Critical Fixes (Immediate — Before Phase 1.3 Merge)
1. **Fix `apps/api/app/models/hydrometeorology.py`:** Change `locality_id`, `monitoring_station_id`, and `district_id` FKs from `UUID` to `Integer`; fix `back_populates` on `DataSource` and `FloodEvent`; include `monitoring_station_id` in `HydrologicalObservation` unique constraint; add `event_id`/`source_record_id` on `FloodEvent` and remove brittle `JSONB` unique constraint; convert `SatelliteScene.footprint` to PostGIS `Geometry("MULTIPOLYGON", srid=32644)` (or `4326`).
2. **Add Alembic Migration `0004` & Wire App:** Generate migration `0004` for hydrometeorology tables + GiST/composite indexes; register models in `app/models/__init__.py` and router in `app/api/v1/router.py` (or isolate uncommitted Phase 1.3 code onto a dedicated fix branch until passing).
3. **Rewrite Hydrometeorology Ingestion Adapters (`apps/api/app/modules/hydrometeorology/*`):** Align with the repo's synchronous `DatabaseManager` / `Session` (removing nonexistent `async_session`, `get_data_source`, SQLAlchemy 1.x `select([...])`, and unawaited coroutines); replace `sjoin(..., op="within")` and `/ 1821` with **area-weighted grid-cell intersection**; validate `DataSource` checksums via `register_data_source()`; declare `h5py`/`xarray` in `pyproject.toml` only if HDF5/NetCDF parsing is actively tested and used.
4. **Correct `docs/HASE_1_3_ACCEPTANCE_REPORT.md` & `docs/INFO.md`:** Replace unverified ingestion counts and premature `ACCEPTED_WITH_LIMITATIONS` sign-off with accurate repository status and deterministic test results (`pytest`, `ruff`, `mypy`).

#### High-Value Refactors (Phase 1.3 Completion & Phase 2 Prep)
1. **Upstream Catchment & HAND Features:** Compute **HAND** from Copernicus GLO-30 + HydroRIVERS and add **upstream basin rainfall aggregation** over the `3,899` Wardha/Wainganga upstream segments already imported in `river_segments`.
2. **Separate Grid Cells, Forecasts, and Labels:** Split `gridded_weather_cells` from `locality_weather_aggregates` (adding `valid_from`/`valid_to` and `product_tier`); add `hydrological_forecasts` (`issued_at`, `lead_time_hours`) and `locality_flood_labels` (`affected`/`not_affected`/`unobserved`).
3. **GeoJSON & Feature Provenance Polish:** Cap `ST_AsGeoJSON(..., 6)` precision in `queries.py`, fix `river_source_id` provenance in `feature_extraction.py` when multiple `RiverSegment` sources exist, and add unit + PostGIS integration tests for all Phase 1.3 adapters and endpoints using synthetic fixtures.

#### Future Architectural Preparation (Phase 2–4)
1. **Multi-Region CRS Abstraction:** Introduce `regions` metadata (`utm_srid`) or `EPSG:4326` + `GEOGRAPHY` migration path before onboarding districts outside UTM 44N.
2. **COG & Windowed Raster Pipelines:** Convert processed DEM/WorldCover and future SAR flood-mask outputs to COGs with overviews and use `WarpedVRT` windowed reads for multi-district/basin scale.
3. **PostGIS `ST_AsMVT` Endpoint:** Add vector tile endpoints only when polygon/river counts outgrow `geojson-vt` (~5,000+ polygons).

#### Unnecessary Complexity to Avoid (`AGENT.md` / `COSTCUT.md`)
- Do **not** deploy external tile/raster servers (Martin, Tegola, TiTiler).
- Do **not** add Celery/Redis/Kafka or microservices; use CLI ingestion scripts + FastAPI monolith.
- Do **not** add TimescaleDB until PostgreSQL partitioned/indexed tables show measured query bottlenecks.
- Do **not** build road-routing, 2D hydrodynamic digital twins, citizen mobile apps, or CAPTCHA bypasses.

### 5.2 External Data Dependencies & Blockers

| External Dependency | Purpose in SentinelAI | Current Status | Required Action / Mitigation |
|---|---|---|---|
| **Official LGD Chandrapur Village CSV** (`lgdirectory.gov.in` / `mahavillages.mahabhumi.gov.in`) | Reconcile `1,886` DataMeet polygons (`73` unnamed, `18` missing geometry, `7` dup Census codes) to `1,838` LGD village IDs | `BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED` | Manual operator CSV export via UI (`POST /api/v1/geography/reconciliation/lgd-csv`) or `data/raw/lgd_chandrapur_villages.csv` |
| **CWC / India-WRIS / NWIC Historical & Live Gauge Data** (`indiawris.gov.in`, `ffs.india-water.gov.in`, MCO Nagpur) | Post-2013/2020 daily/hourly WL & Q at Bamni, Pauni, Ghugus, Ashti, Erai Dam; verified coordinates for `Ghugus` & `Ashti` | `REQUEST_REQUIRED` / `DISCOVERED_NOT_VERIFIED` (`indiawris` TLS failure) | Submit CWC Hydrological Data Request + Secrecy Undertaking; verify official station coordinate table before plotting `Ghugus`/`Ashti` |
| **Google Flood Hub API & GRRR Reanalysis** | Live 7-day river forecasts + 1981–2025 reanalysis gauges over Wardha/Wainganga | `REQUEST_REQUIRED` (waitlist pending) | Complete Google Flood Hub API waitlist approval; store with explicit `issued_at` & `lead_time_hours` |
| **IMD `0.25°` Daily Gridded Rainfall & NASA GPM IMERG V07** | Multi-year (2010–2025) Chandrapur + upstream Wardha/Wainganga catchment rainfall | `PUBLIC_DOWNLOAD` (IMD) / `REQUEST_REQUIRED` (NASA Earthdata account) | Download IMD NetCDF/binary & register free Earthdata account; implement area-weighted grid-to-locality/catchment aggregation |
| **Chandrapur DDMA / Revenue Village Flood Lists** (`chanda.nic.in`) | Ground-truth village-level `affected` / `not_affected` labels for 2020–2024 events (IFI v3 lacks village detail) | `REQUEST_REQUIRED` | Formal request/RTI to DDMA / District Collectorate Chandrapur; never fabricate labels from district-level events |
| **Official CWC / WRIS Named River Vector Layer** | Verify and label `Erai` River and other Chandrapur tributaries currently `name = NULL` in HydroRIVERS | `DISCOVERED_NOT_VERIFIED` | Acquire official WRIS/SoI hydrography; keep tributary `name = NULL` until verified |
| **Copernicus CDSE Sentinel-1 GRD + Flood Mask Processing** | Physical inundation evidence for 2020–2024 flood events (with 12-day revisit & urban/vegetation caveats) | `API_AVAILABLE` (free CDSE account required for download) | Register free CDSE credentials, download archived flood-window scenes, and pair with `inundation_extents` QC flags |
