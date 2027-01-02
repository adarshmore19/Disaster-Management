# Remaining SentinelAI Roadmap (Post National Multi-Hazard Expansion Baseline)

Phases A (architecture & Rust kernels), B (event-specific ML dataset/training/explainability pipeline), C (Chandrapur Flood Digital Twin), D (Emergency Operations, RBAC, Incident/Shelter/Resource/Assignment/Road Closure Workflows & Immutable Audit Trail), D.1 (Security/Concurrency Hardening, 9-Category CSV/GeoJSON Import Pipeline, 14-Step Chandrapur Drill), E (Final Website Baseline), and National Multi-Hazard Expansion (`EPSG:4326` 36-State / 736-District hierarchy, 59-subtype hazard taxonomy, 2,119 real historical disasters across NOAA/USGS/IBTrACS/NASA EONET, PostGIS MVT tiles, 6 `/national*` UI views) are implemented and verified.

Primary next engineering streams:
- **ML Model Training & National Ingestion Expansion:** Supply authenticated Indian agency feeds (IMD gridded NetCDF, NWIC/India-WRIS gauge series, NRSC Bhuvan / Copernicus SAR flood masks, GSI Bhukosh landslides, FIRMS `MAP_KEY`, LGD bulk CSV) and verified locality flood labels to train calibrated models via `/api/v1/predictions/*` and `/api/v1/national/predictions/readiness`.
- **SentinelAI Mobile Application:** Consume existing `/api/v1/*` and `/api/v1/national/*` operational, geospatial, authentication, and multi-hazard intelligence contracts over HTTPS/RBAC.

Remaining progression depends on **external data acquisition**, **hydrodynamic inputs**, and **deployment hardening**:

1. **External Data Ingestion (Unblocks Live ML & Digital Twin Timeline)**
   - Operator upload of manually exported LGD Chandrapur village CSV (`POST /api/v1/geography/reconciliation/lgd-csv`) to reconcile `unverified` locality identities.
   - Scheduled ETL runs for **IMD / NASA GPM IMERG V07 rainfall** (`weather_observations`) and **CWC stage/discharge time series** (`hydrological_observations`).
   - Ingestion of **DDMA / INDOFLOODS dated flood events** (`flood_events`) and **verified village-level flood labels** (`locality_flood_labels` + **Sentinel-1 SAR** flood masks) to meet minimum supervised thresholds (`>= 3` dated events, `>= 25` positive & negative labels) before triggering `POST /api/v1/predictions/runs/train`.
2. **Hydrodynamic Coupling (`lisflood_fp_planned` / `hec_ras_planned`)**
   - Acquire surveyed Chandrapur river bathymetry, CWC rating curves, and calibrated Manning's `n` before activating coupled 1D/2D inundation runs in `/digital-twin`.
3. **Production Deployment & Operational Data Populating**
   - Replace CLI-bootstrapped local demo credentials (`scripts/bootstrap_ops_users.py`) with district SSO / provisioned staff accounts and set `AUTH_REQUIRED=true` + strong `SECRET_KEY` + HTTPS `Secure` cookies before internet exposure.
   - Populate official verified Chandrapur district shelters (`shelters`), road network geometry, and standby rescue resources (`response_resources`) using the implemented `/api/v1/shelters` and `/api/v1/resources` operator verification workflows.
   - Add automated CI job running live PostgreSQL/PostGIS + Playwright E2E checks on every PR alongside existing lint/unit suites, and add Redis-backed shared rate limiting if scaling horizontally past a single FastAPI worker.
