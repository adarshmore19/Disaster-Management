# SentinelAI National Multi-Hazard Platform Architecture

> **Scope:** Expansion of SentinelAI from the Chandrapur flood pilot (`EPSG:32644`) to an India-wide, multi-hazard disaster intelligence, Digital Twin, and human-supervised coordination platform (`EPSG:4326`).
> **Architecture Pattern:** Modular Monolith (`FastAPI` + `SQLAlchemy 2.x` + `GeoAlchemy2` + `PostGIS` + `Alembic` + `Rust PyO3` + `Next.js 15` + `MapLibre GL JS`). No unnecessary microservices, Kubernetes, Redis, or MongoDB were added.

---

## 1. Dual-CRS Spatial Strategy

| Scope | SRID | Stored Models | Rationale |
|---|---|---|---|
| **National India Foundation** | `EPSG:4326` (WGS84) | `admin_units`, `historical_disasters` (`point_geom`, `footprint_geom`) | Avoids multi-zone UTM distortion across India's 68°E–98°E longitudinal span (~4 UTM zones: 42N–46N); supports native `GEOGRAPHY` geodesic area calculation (`ST_Area(geom::geography)`) and MapLibre `ST_TileEnvelope` `3857` vector tile emission. |
| **Chandrapur Flood Pilot** | `EPSG:32644` (UTM 44N) | `districts`, `talukas`, `localities`, `river_segments`, `monitoring_stations`, operational tables (`incidents`, `shelters`, `road_closures`, etc.) | Preserves exact meter-scale planar geometry, Rust D8 HAND drainage distances, and all Phases A–E queries without breaking any existing contracts. |

---

## 2. Database Layer (`0008_national_multi_hazard`)

11 normalized PostgreSQL/PostGIS tables added cleanly on top of revision `0007_phase_d1_imports_contacts` (`alembic check` clean):

1. `admin_units`: 5-tier national administrative hierarchy (`country` -> `state` -> `district` -> `subdistrict` -> `village`), carrying `lgd_code`, `census_2011_code`, `canonical_code`, `alternate_names` (`JSONB`), `local_names` (`JSONB`), `area_sq_km`, GiST `MULTIPOLYGON` in `4326`, boundary validity dates (`valid_from`, `valid_to`, `is_current`, `version_tag`), and direct foreign keys linking back to Chandrapur (`pilot_district_id`, `pilot_taluka_id`, `pilot_locality_id`).
2. `admin_boundary_versions`:Tracks historical state splits, renamings, and reorganizations (e.g., 2014 Andhra Pradesh -> Telangana split; 2019 J&K -> J&K + Ladakh reorganization).
3. `hazard_taxonomy`: Standardized multi-hazard classification (`59` subtypes across `8` parent categories).
4. `national_dataset_registry`: Honest publisher/license/resolution/restriction ledger (`25` Indian & International datasets) explicitly separating `INTEGRATED`, `ACQUIRED_METADATA`, `DISCOVERED_OPEN_PORTAL`, `GATED_AUTH_REQUIRED`, `CAPTCHA_BLOCKED`, and `MANUAL_EXPORT_REQUIRED`.
5. `historical_ingestion_jobs`: Auditable staging, geographic reconciliation preview, validation errors, publication approval, and rollback state tracking for CSV/GeoJSON national imports.
6. `historical_disasters`: Unified India historical registry (`is_historical=true`, missing casualty/loss metrics kept strictly `NULL`, never `0`).
7. `historical_disaster_attributions`: Many-to-many linkage between events and affected `admin_units` with `attribution_level`, preventing the epistemic error of stamping a district-wide event onto every village.
8. `historical_disaster_sources`: Separate source-level evidence rows preserving conflicting fatality/severity reports without silent overwrite.
9. `historical_verification_reviews`: Officer decision log across `{RAW, NEEDS_REVIEW, PARTIALLY_VERIFIED, VERIFIED, CONFLICTED, REJECTED}`.
10. `hazard_model_registry`: Independent readiness tracker for `10` hazard prediction models (`metrics_json` kept `NULL` until genuinely trained on verified labels).
11. `national_digital_twin_layers`: Explicit layer catalog separating ready static/historical layers from blocked datasets and unavailable hydraulic simulations (`is_live_simulation=false`).

---

## 3. API & Vector Tile Delivery (`/api/v1/national/*`)

- `GET /overview`: Aggregated verified DB metrics & completeness notice.
- `GET /geography/units` & `GET /geography/units/{unit_id}`: Hierarchical search, alternate names/codes search, parent/children navigation, version lineage, and geo-attributed events.
- `GET /geography/boundaries`: Simplified `EPSG:4326` GeoJSON polygons filtered by `level`, `bbox`, `state_name`, `parent_id`.
- `GET /geography/tiles/{level}/{z}/{x}/{y}.mvt`: Live PostGIS `ST_AsMVT` / `ST_AsMVTGeom` vector tile endpoint with zoom-adaptive topology simplification (`application/vnd.mapbox-vector-tile`).
- `GET /hazards` & `GET /predictions/readiness` & `GET /digital-twin/layers`: Reference taxonomy, 10 independent model readiness checks, and 13 Digital Twin layer specs.
- `GET /disasters`, `GET /disasters/geojson`, `GET /disasters/timeline`, `GET /disasters/{id}`: Multi-filter querying (`hazard_category`, `state_name`, `year_from/to`, `severity`, `verification_status`, `bbox`), clustered event GeoJSON + cyclone tracks, annual timeline buckets, and full multi-source dossier.
- `POST /disasters/{id}/review`: Officer RBAC (`incidents:verify`) verification state transitions + `audit_events`.
- `GET/POST /ingestion/jobs*`: RBAC-protected CSV/GeoJSON staging (`EVIDENCE_REVIEW`), human-approved publication (`PUBLISHED`), and exclusive-record rollback (`ROLLED_BACK`).

---

## 4. Frontend Modules (`apps/web/src/app/national/*`)

Preserves the Warm Ivory (`#F4F0E6` / `#FFFCF5`) and Warm Charcoal (`#151713` / `#1C1F19`) `design.md` token system, custom SVG cursors, `Motion` entrance choreography, and all existing Phase A–E Chandrapur routes while adding:
- `/national`: National Overview KPIs, hazard distribution, state table, model readiness cards.
- `/national/map`: Interactive India `MapLibre GL JS` workspace using `/boundaries` + zoom-activated PostGIS District MVT tiles + clustered event markers + IBTrACS cyclone trajectories + inspection drawer.
- `/national/disasters`: Searchable Disaster Registry + clickable interactive annual timeline + multi-source evidence & officer verification desk.
- `/national/hazards`: 59-subtype Hazard Taxonomy explorer, 10-model Prediction Readiness matrix, and Digital Twin layer honesty audit.
- `/national/geography`: 5-tier drilldown browser & Data Quality completeness dashboard.
- `/national/sources`: 25-source catalog + CSV/GeoJSON Staging, Publish & Rollback desk.

