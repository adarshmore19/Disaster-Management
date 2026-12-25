# Chandrapur GIS Data Pipeline (Phase 1.1)

> **Pilot District:** Chandrapur, Maharashtra (`Census 2011: 509`, `LGD: 473`)  
> **Storage CRS:** `EPSG:32644` (WGS 84 / UTM Zone 44N)  
> **API Output CRS:** `EPSG:4326` (RFC 7946 GeoJSON)  
> **Date:** 25 December 2026

## 1. Datasets Acquired & Checksums

All raw artifacts are stored under `data/raw/` (excluded from Git via `.gitignore`), and processed derivatives are stored under `data/processed/`. Every dataset is registered in PostgreSQL `data_sources` (append-only by `(provider, dataset_name, file_checksum)`).

| Dataset | Local Path | License | Source CRS -> Target CRS | SHA-256 Checksum |
|---|---|---|---|---|
| DataMeet `mh.csv` | `data/raw/datameet/mh.csv` | ODbL | Tabular (`CEN_2001` / `2011`) | `sha256:908b1ab6a8c3de29da444dd4e72e8e727555ccbbc4166c5d392407053ff772cb` |
| DataMeet `mh1.geojson` | `data/raw/datameet/mh1.geojson` | ODbL | `EPSG:4326` -> `EPSG:32644` | `sha256:e06e3ec723ff1b4f123718912143afcea72cb4fcdae65c44029e35c3657d8a99` |
| Chandrapur Village Extract | `data/processed/chandrapur_villages_datameet_4326.geojson` | ODbL | `EPSG:4326` -> `EPSG:32644` | `sha256:236554ccbf7056d4bda013a36d61e7be22031fdb22db4aea3224d178f8a32b79` |
| HydroRIVERS v1.0 Asia | `data/raw/hydrorivers/HydroRIVERS_v10_as_shp.zip` | HydroSHEDS License | `EPSG:4326` -> `EPSG:32644` | `sha256:29780b0a75f90024f22e7e2029e5e3045f7325cda0528db65c5cc4c864b98525` |
| INDOFLOODS v1 Station Metadata | `data/raw/indofloods/metadata_indofloods.csv` | CC BY 4.0 | `EPSG:4326` -> `EPSG:32644` | `sha256:cbc03f588b164bafcf5482649ffc7379fac875050d8a113a0da010e8827b1a73` |
| Copernicus DEM GLO-30 (`N19_00_E078_00`) | `data/raw/copernicus_dem/Copernicus_DSM_COG_10_N19_00_E078_00_DEM.tif` | CC BY 4.0 | `EPSG:4326` | `sha256:ff47f4526cbf2a11c01c1ab325c0663d038404d57e9ff7913eb36c60e7f8d0f7` |
| Copernicus DEM GLO-30 (`N19_00_E079_00`) | `data/raw/copernicus_dem/Copernicus_DSM_COG_10_N19_00_E079_00_DEM.tif` | CC BY 4.0 | `EPSG:4326` | `sha256:2d3ca29fc18a8c00da5f9a0db6ed60338152cf4e877fd24fb354910fc7816160` |
| Copernicus DEM GLO-30 (`N20_00_E078_00`) | `data/raw/copernicus_dem/Copernicus_DSM_COG_10_N20_00_E078_00_DEM.tif` | CC BY 4.0 | `EPSG:4326` | `sha256:de99c908462469f2ce46ff9c0a66dfa07ee098ebe4c8c3e3fe14dcd82e8764f5` |
| Copernicus DEM GLO-30 (`N20_00_E079_00`) | `data/raw/copernicus_dem/Copernicus_DSM_COG_10_N20_00_E079_00_DEM.tif` | CC BY 4.0 | `EPSG:4326` | `sha256:29db2e4f070afc0fa3665012990bade925cda19922813ba00c7b875a238873a3` |
| Clipped Chandrapur DEM (30m) | `data/processed/chandrapur_dem_glo30_32644.tif` | CC BY 4.0 | `EPSG:4326` -> `EPSG:32644` | `sha256:1116a3decd20854fccb5f6508cb11e317d710d6331e140568a4146517256ce4a` |
| ESA WorldCover 2021 v200 (`N18E078`) | `data/raw/esa_worldcover/ESA_WorldCover_10m_2021_v200_N18E078_Map.tif` | CC BY 4.0 | `EPSG:4326` | `sha256:d5dc4b35680328aa1c1c5a31aba651b8c6010befdb6629ccf1b162de71effff3` |
| Clipped Chandrapur Land Cover (10m) | `data/processed/chandrapur_worldcover_2021_32644.tif` | CC BY 4.0 | `EPSG:4326` -> `EPSG:32644` | `sha256:7afa1d129cff578399ca7077b63ee2d56d714c217555ad800a422ea62ee40f5d` |

## 2. PostGIS Import & Geometry Validation Results

Executed via `uv run --directory apps/api python ../../scripts/ingest_chandrapur_gis.py`:

- **Districts (`districts`):** `1` (`Chandrapur`, dissolved area `11,360.2571 km²` in `EPSG:32644`)
- **Talukas (`talukas`):** `15` (grouped by Census 2011 sub-district codes `4064`–`4078`)
- **Localities (`localities`):** `1,886` imported polygons (`0` rejected; `0` invalid in PostGIS; `0` wrong SRID)
- **Repaired Geometries (`4` total, via `shapely.validation.make_valid`):**
  1. `Kawadpeth Raiyyatwari` (`Mul`) — `Ring Self-intersection[79.642372664 20.009281953]`
  2. `Dongargaon Chak` (`Chimur`) — `Ring Self-intersection[79.53693711 20.5173233200001]`
  3. `[Unnamed polygon 2750904067]` (`Bramhapuri`) — `Ring Self-intersection[79.8073351 20.607108232]`
  4. `[Unnamed polygon 2750904067]` (`Bramhapuri`) — `Ring Self-intersection[79.784804444 20.4634937860001]`
- **River Network (`river_segments`):** `2,261` HydroRIVERS v1.0 segments clipped to Chandrapur + `0.25°` buffer; `name` preserved as `NULL` because HydroRIVERS does not supply river names.
- **Monitoring Stations (`monitoring_stations`):** `4` records:
  - `INDOFLOODS-gauge-609` (`Bamni (balharsha)`, Wardha): **verified CWC**, `19.81, 79.38`, inside Chandrapur (`True`), `WL=171.5 m`, `DL=174.0 m`, `HFL=176.45 m`.
  - `INDOFLOODS-gauge-571` (`Pauni`, Wainganga): **verified CWC**, `20.7947, 79.6478`, outside Chandrapur (`False`), `WL=226.73 m`, `DL=227.73 m`, `HFL=237.12 m`.
  - `CWC-UNVERIFIED-GHUGUS` (`Ghugus`, Wardha): **unverified location**, `latitude=NULL`, `longitude=NULL`, `geom=NULL`, inside Chandrapur (`True`).
  - `CWC-UNVERIFIED-ASHTI` (`Ashti`, Wainganga): **unverified location**, `latitude=NULL`, `longitude=NULL`, `geom=NULL`, outside Chandrapur (`False`).
- **Raster Derivatives (`raster_datasets`):**
  - `dem_copernicus_glo30`: `30.0 m`, bilinear reprojected to `EPSG:32644`, `NoData = -9999.0`, bounds `[78.792373, 19.454905, 79.997156, 20.736761]`.
  - `landcover_esa_worldcover`: `10.0 m`, nearest-neighbor reprojected to `EPSG:32644`, `NoData = 0.0`, bounds `[78.792574, 19.455035, 79.997078, 20.736611]`.
- **Spatial Indexes:** `GIST` indexes created via Alembic migration `0002_chandrapur_gis_foundation` on all 6 spatial tables (`idx_districts_geom`, `idx_talukas_geom`, `idx_localities_geom`, `idx_river_segments_geom`, `idx_monitoring_stations_geom`, `idx_raster_datasets_geom`).

## 3. Administrative Reconciliation Summary

Full output written to `data/processed/chandrapur_reconciliation_report.json`:

- **LGD Reference Status:** `BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED` — both `https://lgdirectory.gov.in/downloadDirectory.do` and `https://mahavillages.mahabhumi.gov.in/` require interactive CAPTCHA verification for bulk CSV export. All imported localities retain `lgd_code = NULL` and `reconciliation_status = "unreconciled_no_lgd"`. Place an operator-exported CSV at `data/raw/lgd_chandrapur_villages.csv` and re-run ingestion to reconcile without inventing IDs.
- **DataMeet CSV vs GeoJSON Discrepancies:**
  - `mh.csv` rows for Census 2011 district `509`: `1,828`
  - `mh1.geojson` features for `DISTRICT = Chandrapur`: `1,886` (`mh2.geojson` checked; `0` Chandrapur features)
  - `mh.csv` rows missing from GeoJSON: `18`
  - Unnamed GeoJSON polygons (`NAME` empty, 10-digit `CEN_2001` prefix): `73` (stored explicitly as `[Unnamed polygon ...]` with `locality_type = "unassigned_polygon"`)
  - Duplicate `census_2011_code` entries across separate GeoJSON features: `7` codes (`540203`, `540890`, `541044`, `541130`, `541297`, `541372`, `541537`)
  - Duplicate `(taluka, normalized_name)` groups: `45` groups (preserved individually without silent merging)

## 4. Map Library Evaluation Decision

Evaluated **MapLibre GL JS** (`maplibre-gl@6.23.1`, BSD-3-Clause) vs **Leaflet** (BSD-2-Clause):

- **GeoJSON & ~1,800 polygon performance:** MapLibre renders GeoJSON via WebGL `geojson-vt` worker tiling smoothly across `1,886` Chandrapur village polygons + `2,261` river segments, avoiding SVG DOM bloat.
- **Styling & Interaction:** Declarative JSON paint/filter expressions support selected-polygon highlighting and future Phase 2/4 impact choropleths without mutating DOM nodes; zero React 19 peer-dependency friction.
- **Licensing & Offline Resilience:** BSD-3-Clause with no proprietary Mapbox token; works with a neutral offline canvas style plus an optional OSM raster tile toggle.
- **Integration Note:** `maplibre-gl` v6 loads `maplibre-gl-worker.mjs` as a module worker; `apps/web/package.json` copies it to `public/maplibre-gl-worker.mjs` in `predev`/`prebuild` and configures `setWorkerUrl("/maplibre-gl-worker.mjs")`.

## 5. Known Limitations (Updated Phase 1.2)

1. LGD village codes remain `NULL` (`unreconciled_no_lgd`) until an operator uploads or places an officially exported `lgd_chandrapur_villages.csv` via the Phase 1.2 operator reconciliation workflow (`POST /api/v1/geography/reconciliation/lgd-csv`).
2. `Ghugus` and `Ashti` monitoring stations lack verified gauge coordinates and are intentionally excluded from map pins (see enriched metadata in [`GEOGRAPHIC_DATA_QUALITY.md`](GEOGRAPHIC_DATA_QUALITY.md)).
3. Topological river attribution (`river_attribution.py`) resolves `Wardha`, `Wainganga`, and `Pranhita` mainstems + connected basin tributaries across `6,160` HydroRIVERS segments (`2,261` local + `3,899` upstream catchment), while leaving `107` disconnected segments `unclassified` and keeping tributary names (`Erai`, etc.) `NULL` pending an official named hydrography reference.
4. Terrain (`elevation_mean_m`, `elevation_min_m`, `elevation_max_m`, `elevation_range_m`, NoData-safe `slope_mean_deg`, `low_elevation_fraction <= 190m MSL`), river proximity, and ESA WorldCover 2021 proportions are now extracted with full provenance (`33,948` rows in `locality_features`, version `phase1_2_v1`). See [`GEOGRAPHIC_DATA_QUALITY.md`](GEOGRAPHIC_DATA_QUALITY.md) for coverage, NoData rules, and unresolved gaps.

