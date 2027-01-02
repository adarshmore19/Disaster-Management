# Unified India Historical Disaster Registry & Ingestion Pipeline

## 1. Live Database Summary (`historical_disasters` & `historical_disaster_sources`)

Reproducible execution of `scripts/ingest_national_data.py` populated:
- **Total Deduplicated Historical Events:** **2,119** (`is_historical = true`, `is_test_data = false`)
- **Total Linked Agency Evidence Records:** **2,463**
- **Cross-Source Deduplicated Merges:** **344** USGS earthquakes merged with existing NOAA NGDC / prior entries cleanly instead of creating duplicate rows.
- **Cross-Source Conflicts Preserved:** **16** events carry `conflicting_reports_flag = true` with preserved side-by-side agency evidence rows.
- **Reported Fatality Sums (strictly from reported rows; `NULL` never coerced to `0`):**
  - Geological (Earthquakes): `63,508` reported across NOAA NGDC significant events (`USGS` rows omit deaths as `NULL`).
  - Coastal/Marine (Tsunamis): `23,872` reported across NOAA NGDC tsunami records.
  - Meteorological / Wildfire / Hydrological: `NULL` sum because `NOAA IBTrACS` and `NASA EONET` provide storm wind/pressure/area rather than casualty counts.

## 2. Verification & Spatial Attribution Breakdown

| Spatial Accuracy Tier (`location_accuracy`) | Event Count | Rule Applied |
|---|---:|---|
| `district_verified` | **1,438** | PostGIS `ST_Contains(admin_units.geom, point)` matched inside an ADM2 District polygon. |
| `approximate_location` | **673** | Offshore ocean cyclone tracks / Andaman-Nicobar & Himalayan border buffer events outside strict ADM2 land polygons. |
| `state_verified` | **6** | Point matched ADM1 State polygon when nested ADM2 boundary was indeterminate. |
| `unknown_location` | **2** | Source catalog lacked usable coordinates (`latitude`/`longitude` kept `NULL`). |

- **Verification Statuses:** `872 VERIFIED` | `1,247 PARTIALLY_VERIFIED` (`historical_disasters` supports `RAW`, `NEEDS_REVIEW`, `PARTIALLY_VERIFIED`, `VERIFIED`, `CONFLICTED`, `REJECTED` transitions with mandatory reason and immutable audit logging).

## 3. Multi-Stage Reusable Historical Ingestion Pipeline

`apps/api/app/modules/national/ingestion.py` implements the end-to-end human-supervised lifecycle:
`Raw CSV/GeoJSON Upload -> Schema & Hazard Taxonomy Validation -> Coordinate/AdminUnit Geographic Reconciliation -> Spatial-Temporal Deduplication (±2 days, ±1.0°) -> Evidence Preview (staged_for_review) -> RBAC Officer Approval (published) -> Audit-Logged Rollback (rolled_back)`.

All mutating endpoints (`/disasters/{id}/review`, `/ingestion/jobs/stage`, `/publish`, `/rollback`) require `incidents:verify` RBAC permission (`admin`, `ddma_officer`, `control_room_operator`) and record `audit_events` + `historical_verification_reviews`.

