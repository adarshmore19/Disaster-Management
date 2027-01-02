# Real Data Source Integration & Investigation Report

## 1. Summary Ledger (`national_dataset_registry` — 25 Registered Sources)

| Status Category | Dataset Count | Linked Records | Real Status |
|---|---:|---:|---|
| `INTEGRATED` | **8** | **5,120+** (boundaries + disasters) | Downloaded, checksum-verified, parsed, and persisted into PostGIS. |
| `ACQUIRED_METADATA` | **2** | **48,322** | On repository disk (`indofloods` 214 gauges + `datameet/mh.csv` 48,108 Maharashtra codes). |
| `DISCOVERED_OPEN_PORTAL` | **6** | **0** | Public portals documented; bulk raster/alert archives queued for Phase F ETL. |
| `GATED_AUTH_REQUIRED` | **6** | **0** | Require institutional credentials (NDMIS, India-WRIS/NWIC, GSI Bhukosh, NRSC Bhuvan, GPM Earthdata, NASA FIRMS `MAP_KEY`). |
| `MANUAL_EXPORT_REQUIRED` | **2** | **0** | Require manual user export/login (EM-DAT CRED, SDMA/DDMA heterogeneous sitreps). |
| `CAPTCHA_BLOCKED` | **1** | **0** | LGD India bulk web portal gated by dynamic CAPTCHA; bulk CSV supported via ingestion UI once manually downloaded. |

---

## 2. Integrated Sources Details

1. **geoBoundaries v6 IND ADM1** (`geoboundaries_IND_ADM1_simplified.geojson`): `36` Indian States & Union Territories (`CC BY 2.5 IN`).
2. **geoBoundaries v6 IND ADM2** (`geoboundaries_IND_ADM2_simplified.geojson`): `736` Districts (`ODbL 1.0`).
3. **NOAA NCEI / NGDC Significant Earthquakes**: `102` catastrophic Indian earthquakes (1618–present, public domain).
4. **USGS ComCat M>=5.0 India Region**: `2,000` raw regional features fetched; spatial margin filter + deduplication ingested `419` new Indian-territory quakes and merged `344` source links onto existing quakes (`763` source evidence records total).
5. **NOAA NCEI / NGDC Historical Tsunamis**: `21` historical Indian tsunami events (`1819`–present).
6. **NOAA IBTrACS v04r01 North Indian Ocean**: `63,026` 6-hourly track points across `1,863` basin storms filtered to `1,428` Indian land/coastal-margin cyclone trajectories (`LineString` stored in `footprint_geom`).
7. **NASA EONET v3 India Bounding Box**: `200` events (`165` wildfires, `31` floods, `4` storms) filtered to `149` Indian territory events (`wildfires`, `floods`, `severeStorms`).
8. **Chandrapur Pilot GIS & D8 HAND** (`EPSG:32644` + `EPSG:4326` mirror): `1` District, `15` Talukas, `1,886` Villages, `6,160` HydroRIVERS segments, `9,430` HAND features.

## 3. Blocked & Gated Sources (Explicitly Non-Fabricated)

- **LGD Portal:** CAPTCHA/dynamic session controls prevent automated scraping (`CAPTCHA_BLOCKED`).
- **NDMIS / India-WRIS / NWIC / GSI Bhukosh / NRSC Bhuvan:** Require government agency or registered portal logins (`GATED_AUTH_REQUIRED`).
- **EM-DAT CRED / NASA GPM IMERG / NASA FIRMS:** Require academic/Earthdata/API-key registration (`MANUAL_EXPORT_REQUIRED` / `GATED_AUTH_REQUIRED`).
- **Open Unintegrated Portals:** IMD gridded NetCDF, FSI forest beats, INCOIS CAP alerts, Copernicus EMS/GFM 20m SAR, DFO Global Flood Database (`DISCOVERED_OPEN_PORTAL` — documented cleanly with URLs & resolution specs for future scheduled ETL).

