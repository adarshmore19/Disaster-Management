# SentinelAI — Phase C Completion Report
## Chandrapur Event-Specific Flood Digital Twin

**Completed:** 2026-12-30  
**Scope:** Multi-layer Chandrapur GIS Digital Twin backend (`/api/v1/digital-twin/*`), 12-layer provenance registry, Rust D8 HAND district terrain integration, event observation timeline, hydraulic simulation boundary separation, MapLibre interactive `/digital-twin` workspace, and Playwright live audit.

---

## 1. Architecture & Scientific Boundaries

The Digital Twin integrates real PostGIS administrative/river/station vector geometry (`EPSG:32644` storage -> `EPSG:4326` GeoJSON delivery), Rust-computed Copernicus GLO-30 D8 HAND relief metrics, ESA WorldCover exposure fractions, and Phase B event predictions—while enforcing strict epistemic boundaries:

1. **Static Terrain Relief (`terrain_hand`):** Computed in Rust (`sentinelai_hand_kernel` v0.1, D8 flow propagation to attributed HydroRIVERS segments) over `19.49M` pixels (`4,691 × 4,155`) in `1,014.86 ms` and persisted for all `1,886` Chandrapur localities (`hand_mean_m`, `hand_min_m`, `hand_max_m`, `hand_le_2m_frac`, `hand_le_5m_frac`) plus `data/processed/chandrapur_hand_32644.tif`. Explicitly badged as **physical terrain susceptibility only**.
2. **ML Event Risk (`predicted_locality_risk`):** Populated strictly from `EventLocalityPrediction` when real event runs exist; unavailable (`0`) until external flood labels are ingested.
3. **Remotely Sensed Extent (`satellite_flood_extent`):** Populated only when Sentinel-1 surface-water masks exist (`0`).
4. **Hydrodynamic Simulation (`hydraulic_readiness`):** `evaluate_hydraulic_boundary_run()` audits real inputs (`upstream_discharge_series`, `gauge_rating_curves`, `river_bathymetry_dem`, `manning_roughness_coefficients`) and refuses to run or display fake physically simulated water depth (`blocked_missing_hydraulic_inputs`), persisting auditable rows to `digital_twin_simulation_runs`.

---

## 2. 12-Layer Evidence Registry (Live PostGIS State)

| # | Layer ID | Status | Live Count | Evidence Type |
| --- | --- | --- | ---: | --- |
| 1 | `district_boundary` | `available` | `1` | `base_geography` |
| 2 | `taluka_boundaries` | `available` | `15` | `base_geography` |
| 3 | `locality_polygons` | `available` | `1,886` | `base_geography` |
| 4 | `river_networks` | `available` | `6,160` | `base_geography` |
| 5 | `monitoring_stations` | `available` | `4` | `station_reference` |
| 6 | `terrain_hand` | `available` | `1,886` | `terrain_susceptibility` |
| 7 | `landcover_worldcover` | `available` | `1,886` | `exposure_baseline` |
| 8 | `rainfall_observations` | `unavailable` | `0` | `meteorological_observation` |
| 9 | `historical_flood_evidence` | `unavailable` | `0` | `historical_evidence` |
| 10 | `satellite_flood_extent` | `unavailable` | `0` | `satellite_observed_inundation` |
| 11 | `predicted_locality_risk` | `unavailable` | `0` | `ml_impact_prediction` |
| 12 | `critical_infrastructure` | `unavailable` | `0` | `exposure_infrastructure` |

---

## 3. Files Added & API Endpoints

- **Backend:**
  - [`apps/api/app/models/digital_twin.py`](../apps/api/app/models/digital_twin.py) (`DigitalTwinSimulationRun`)
  - [`apps/api/app/modules/digital_twin/service.py`](../apps/api/app/modules/digital_twin/service.py)
  - [`apps/api/app/schemas/digital_twin.py`](../apps/api/app/schemas/digital_twin.py)
  - [`apps/api/app/api/v1/digital_twin.py`](../apps/api/app/api/v1/digital_twin.py):
    - `GET /api/v1/digital-twin/state`
    - `GET /api/v1/digital-twin/localities/overlay` (`ST_SimplifyPreserveTopology(geom, 150)` + prejoined HAND/WorldCover/ML risk in `1.29 MB`, `~0.23s`, zero N+1 queries)
    - `GET /api/v1/digital-twin/localities/{locality_id}`
    - `GET /api/v1/digital-twin/events/{event_id}/timeline`
    - `POST /api/v1/digital-twin/simulation/evaluate` (`require_operator` protected)
  - [`apps/api/tests/test_digital_twin.py`](../apps/api/tests/test_digital_twin.py)
- **Frontend:**
  - [`apps/web/src/features/digital-twin/DigitalTwinMapCanvas.tsx`](../apps/web/src/features/digital-twin/DigitalTwinMapCanvas.tsx)
  - [`apps/web/src/features/digital-twin/DigitalTwinConsoleView.tsx`](../apps/web/src/features/digital-twin/DigitalTwinConsoleView.tsx)
  - [`apps/web/src/app/digital-twin/page.tsx`](../apps/web/src/app/digital-twin/page.tsx)
  - [`apps/web/tests/digital-twin-view.test.tsx`](../apps/web/tests/digital-twin-view.test.tsx)

---

## 4. Playwright E2E & Visual Verification Evidence

Executed live against Next.js `127.0.0.1:3010` + FastAPI `127.0.0.1:8010` connected to Chandrapur PostGIS (`5432`):
- **All 4 UI routes verified (`/` , `/map`, `/predictions`, `/digital-twin`):** HTTP `200`, `0` console errors, `0` failed network requests (`>= 400`).
- **Interactive Dossier & MapLibre Overlay:** Verified `1,886` locality polygons rendered colored by Rust D8 HAND relief, HydroRIVERS mainstems (`Wardha`, `Wainganga`, `Pranhita`), live locality dossier (`Chandsurla`, `HAND Mean: 2.36 m`, `UNVERIFIED IDENTITY` badge), search-and-jump update (`Shivanichor (Tra from Ballarpur)` -> `HAND Mean: 3.42 m`), mode switching (`D8 HAND Terrain`, `LGD Identity`), Light & Control-Room Dark themes (`1440×900`), mobile responsive (`390×844`, `scrollWidth <= innerWidth`), and `prefers-reduced-motion: reduce`.
- **Note on real URL bug caught by Playwright:** Initial live test surfaced `404` on `/api/v1/hydrometeorology/events` (frontend client mismatched `/hydrometeorology/flood-events`), fixed cleanly across `api-client.ts`, `digital_twin/service.py`, and Vitest suites prior to final rebuild.

