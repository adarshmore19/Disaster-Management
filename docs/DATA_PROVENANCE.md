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

## 3. Phase D & D.1 Operational, Import & Identity Registry Tables (`0006`, `0007`)

| Table Group | Seeded / Current State | Provenance & Integrity Policy |
| --- | --- | --- |
| `user_accounts`, `user_sessions` | 6 Chandrapur local staff RBAC accounts seeded via CLI [`scripts/bootstrap_ops_users.py`](../scripts/bootstrap_ops_users.py) | Passwords hashed with `hashlib.scrypt`; tokens stored as SHA-256 hashes; `change-password`/`reset-password` revoke active sessions; bootstrap skips existing rows & blocks default password in staging/prod |
| `incidents`, `incident_history` | `0` real disaster incidents in live DB | `is_test_data` isolates drill fixtures from default queries; `SELECT ... FOR UPDATE` + `version` `409` guards concurrent writes; PII masked unless permitted |
| `shelters` | `0` verified shelters in live DB | DB check constraints block negative capacity, overflow occupancy, or promoting `unverified` directly to `operational` |
| `response_resources`, `resource_history` | `0` resources in live DB | Row-locked (`SELECT ... FOR UPDATE`) allocation prevents double dispatch (`HTTP 409`) and mixing `is_test_data` across entities (`HTTP 422`) |
| `response_assignments`, `assignment_resources`, `assignment_history` | `0` assignments in live DB | Requires `verified` incident + authorized officer approval; ML scores never auto-dispatch teams |
| `road_closures`, `road_closure_history` | `0` road closures in live DB | Verified closures (solid red) vs unverified reports (dashed amber) rendered distinctly; absence of closures never implies route safety |
| `operational_import_batches`, `control_room_contacts` | `0` live production batches/contacts | Two-stage preview + bounds/CRS/duplicate validation + explicit officer approval before publishing; missing phone numbers stay `NULL` |
| `audit_events` | Append-only operational ledger (`trg_audit_events_immutable`) | PostgreSQL `BEFORE UPDATE OR DELETE` trigger rejects application or SQL mutations; overview `recent_audit` restricted to `audit:read` roles |


