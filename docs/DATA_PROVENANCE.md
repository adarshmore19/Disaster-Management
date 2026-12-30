# SentinelAI Data Provenance & Integrity Ledger

This document records verified Chandrapur data currently persisted in PostGIS, strict provenance rules, and external datasets that remain unacquired.

---

## 1. Verified Datasets Persisted in PostGIS (`localhost:5432`)

| Dataset | Storage Table | Verified Count | CRS / Lineage |
| --- | --- | ---: | --- |
| District & Taluka Polygons | `districts`, `talukas` | `1`, `15` | `EPSG:32644`, checksum-registered in `data_sources` |
| Locality Polygons | `localities` | `1,886` | DataMeet Maharashtra villages (`ST_MakeValid` audit kept in `geometry_repair_note`), unverified LGD identities flagged explicitly |
| HydroRIVERS Network | `river_segments` | `6,160` | `2,261` Chandrapur-local + `3,899` upstream catchment; CWC-anchored `Wardha` (`Bamni`), `Wainganga` (`Pauni`), `Pranhita` confluence; unnamed tributaries kept `name=NULL` |
| Monitoring Stations | `monitoring_stations` | `4` | INDOFLOODS station metadata; unverified coordinates withheld from map plotting |
| Copernicus DEM GLO-30 | `raster_datasets` + `locality_features` | `1,886` localities | Static terrain relief (`elevation_*`, `slope_mean_deg`, `low_elevation_fraction`) |
| Rust D8 HAND Relief | `locality_features` (`phase1_4_hand_v1`) + `chandrapur_hand_32644.tif` | `9,430` rows (`1,886` localities) | Computed over `4,691 × 4,155` DEM pixels against attributed `river_segments` via `sentinelai_hand_kernel` |
| ESA WorldCover v200 (2021) | `raster_datasets` + `locality_features` | `1,886` localities | Built-up, cropland, tree cover, grassland, shrubland, water, wetland fractions (`EPSG:32644`) |

---

## 2. Empty Tables & External Data Blockers (Zero Fabricated Rows)

| Domain / Table | Live Row Count | Blocker / Next Action |
| --- | ---: | --- |
| `weather_observations` | `0` | Acquire licensed IMD `0.25°` gridded rainfall or NASA GPM IMERG V07 netCDF/HDF5 series |
| `hydrological_observations` | `0` | Acquire CWC/WRIS daily gauge level & discharge time series (`Bamni`, `Pauni`, etc.) |
| `flood_events` & `flood_event_evidence` | `0` | Ingest verified INDOFLOODS / DDMA flood event start/end dates |
| `locality_flood_labels` | `0` | Acquire official village-level inundation reports or validated Sentinel-1 flood masks (`unknown` never coerced to `unaffected`) |
| `satellite_scenes` | `0` | Ingest Copernicus Sentinel-1 IW GRD metadata & verified water masks |
| `lgd_code` confirmation | Partial (`unreconciled_no_lgd`) | Official LGD portal bulk CSV export is CAPTCHA-gated; operator must supply CSV via authenticated `POST /api/v1/geography/reconciliation/lgd-csv` |
| `critical_infrastructure` & Hydraulic inputs | `0` | Pending verified Chandrapur shelters, road network topology, river bathymetry, Manning's `n`, and CWC rating curves |

---

## 3. Phase D Operational & Identity Registry Tables (`0006_phase_d_operations_rbac`)

| Table Group | Seeded / Current State | Provenance & Integrity Policy |
| --- | --- | --- |
| `user_accounts`, `user_sessions` | 6 Chandrapur local staff RBAC accounts seeded via CLI [`scripts/bootstrap_ops_users.py`](../scripts/bootstrap_ops_users.py) | Passwords hashed with `hashlib.scrypt`; tokens stored as SHA-256 hashes; no plaintext credentials stored |
| `incidents`, `incident_history` | `0` real disaster incidents in live DB | Real operator/responder entry workflow via `/api/v1/incidents`; zero fabricated reports; PII masked unless permitted |
| `shelters` | `0` verified shelters in live DB | Empty state preserved honestly; DB check constraints block negative capacity, overflow occupancy, or promoting `unverified` directly to `operational` |
| `response_resources`, `resource_history` | `0` resources in live DB | Row-locked (`SELECT ... FOR UPDATE`) allocation prevents double dispatch (`HTTP 409`) |
| `response_assignments`, `assignment_resources`, `assignment_history` | `0` assignments in live DB | Requires `verified` incident + authorized officer approval; ML scores never auto-dispatch teams |
| `road_closures`, `road_closure_history` | `0` road closures in live DB | Verified closures vs unverified reports rendered distinctly; absence of closures never implies route safety |
| `audit_events` | Append-only operational ledger (`trg_audit_events_immutable`) | PostgreSQL `BEFORE UPDATE OR DELETE` trigger rejects application or SQL mutations |


