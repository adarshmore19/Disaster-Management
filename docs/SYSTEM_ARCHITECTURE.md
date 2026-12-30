# SentinelAI System Architecture (Phases A–D.1)

**Deployment Target:** Chandrapur District, Maharashtra, India (`EPSG:32644` storage / `EPSG:4326` web GeoJSON)  
**Topology:** Modular Monolith (`FastAPI` + `PostgreSQL/PostGIS`) with in-process **Rust PyO3 extensions** and a **Next.js 15 App Router + MapLibre GL JS** operational console.

```text
+------------------------------------------------------------------------------------+
|                       SentinelAI Web Console (apps/web)                            |
|  Next.js 15 · TypeScript · Tailwind · design.md (Geist / Motion) · MapLibre GL JS  |
|  Routes: / · /operations · /incidents · /incidents/[id] · /shelters · /resources   |
|          /assignments · /road-closures · /imports · /digital-twin · /predictions   |
|          /map · /audit                                                             |
+-----------------------------------------+------------------------------------------+
                                          | REST GeoJSON + JSON + HttpOnly Cookie + CSRF
                                          v
+------------------------------------------------------------------------------------+
|                    FastAPI Application Service (apps/api)                          |
|  /api/v1/auth · /incidents · /shelters · /resources · /assignments · /road-closures|
|  /api/v1/operations (overview, imports/*, contacts) · /audit · /geography · /hydromet|
|  Auth: scrypt + SHA-256 cookie sessions + X-CSRF-Token + IP/user rate limit + RBAC |
+----------+------------------------------+-----------------------------+------------+
           |                              |                             |
           v                              v                             v
+--------------------+     +--------------------------+     +------------------------+
| Rust PyO3 Kernels  |     | Python AI & Data Sci     |     | PostgreSQL 16 +        |
| (apps/api/rust)    |     | (scikit-learn, rasterio, |     | PostGIS 3.4            |
| • D8 HAND (117x)   |     |  geopandas, joblib)      |     | • Alembic 0001..0007   |
| • River DAG (petgr)|     | • Temporal/Spatial CV    |     | • GiST spatial indexes |
| • Grid & SAR crates|     | • Calibration + Drivers  |     | • SELECT FOR UPDATE    |
|                    |     | • Ops + Import Services  |     | • Immutable audit_events
+--------------------+     +--------------------------+     +------------------------+
```

## Core Domain Modules

1. **`app/core/auth.py` (Phase D Authentication & RBAC):** Dual-mode operational auth supporting HTTP-only session cookies (`sentinelai_session`), CSRF double-submit header validation (`X-CSRF-Token`), `hashlib.scrypt` password hashing, sliding-window login rate limiting (`8 attempts / 60s`), session revocation/expiration, legacy `X-API-Key` / `Bearer` header compatibility, and a 6-role permission matrix (`admin`, `ddma_officer`, `control_room_operator`, `field_responder`, `ngo_coordinator`, `readonly_reviewer`).
2. **`app/modules/operations/` (Phase D Emergency Coordination):**
   - `incidents_service.py`: Full incident lifecycle state machine (`draft -> reported -> under_review -> verified -> active -> assigned -> in_progress -> resolved -> closed` / `rejected`), optimistic `version` `409 Conflict` locking, reporter PII redaction for unprivileged viewers, and `Point(EPSG:32644)` GeoJSON output.
   - `shelters_service.py`: Verified shelter registry enforcing DB & service invariants (`0 <= current_occupancy <= capacity`, unverified shelters prohibited from `operational` status without verification).
   - `resources_service.py`: Response resource inventory & responder dispatch (`response_assignments`, `assignment_resources`) using PostgreSQL `SELECT ... FOR UPDATE` row locking to reject concurrent double-allocation with HTTP `409 Conflict`, automatic resource release upon assignment completion/cancellation, and explicit human-officer approval rules (never auto-dispatched by ML scores).
   - `closures_service.py`: Road closure reporting, verification, reopening, and GeoJSON layers distinguishing unverified reports from confirmed closures (never asserts route safety).
   - `overview_service.py` & `auth_service.py`: Real database-aggregated KPI overview and append-only `audit_events` writer backed by PostgreSQL trigger `trg_audit_events_immutable` (`BEFORE UPDATE OR DELETE`).
3. **`app/modules/geography/`:** District/taluka/locality geometry management, LGD reconciliation state machine (`LgdReconciliationRun`, `LgdReconciliationDecision`), topological HydroRIVERS DAG attribution (`river_attribution.py` + `sentinelai_river_network_kernel`), and Copernicus DEM / WorldCover / Rust D8 HAND extraction.
4. **`app/modules/hydrometeorology/`:** Area-weighted gridded IMD/GPM rainfall aggregation, CWC gauge ingestion (separating water level and discharge), INDOFLOODS district event parser, and Sentinel-1 scene footprint registration.
5. **`app/modules/flood_impact/` (Phase B):** Leakage-guarded `dataset_builder.py` (`phase_b_v1`), `trainer.py`, and `explainer.py`.
6. **`app/modules/digital_twin/` (Phase C + D):** 12-layer manifest compiler, chronological event timeline, `ST_SimplifyPreserveTopology` overlay enriched with HAND & ML risk, locality dossier inspector, auditable hydraulic readiness checks, and Phase D operational layer overlays (`ops_incidents`, `ops_shelters`, `ops_resources`, `ops_closures`).
