# Remaining SentinelAI Roadmap (Post Final Website Baseline)

Phases A (architecture & Rust kernels), B (event-specific ML dataset/training/explainability pipeline), C (Chandrapur Flood Digital Twin), D (Emergency Operations, RBAC, Incident/Shelter/Resource/Assignment/Road Closure Workflows & Immutable Audit Trail), D.1 (Security/Concurrency Hardening, 9-Category CSV/GeoJSON Import Pipeline, 14-Step Chandrapur Drill), and Final Website Completion (`apps/web` design/navigation/accessibility/responsive/Playwright baseline) are implemented and verified.

Primary next engineering streams:
- **ML Model Training & Validation:** Populate historical Chandrapur hydrometeorological feeds and verified locality-level labels, then run calibrated training via `/api/v1/predictions/*`.
- **SentinelAI Mobile Application:** Consume existing `/api/v1/*` operational, geospatial, authentication, and alert contracts over HTTPS/RBAC.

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
