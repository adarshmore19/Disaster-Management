# National Digital Twin Layers & Honesty Report

## 1. Layer Inventory (`national_digital_twin_layers` — 13 Layers)

The National Digital Twin cleanly distinguishes between verified static geographic assets, historical disaster footprints, missing exposure feeds, and unbuilt physical simulations (`is_live_simulation = false` across all 13 current specs):

| Layer ID | Group | Readiness | Epistemic Limitation |
|---|---|---|---|
| `dt_nat_admin_hierarchy` | Terrain & Hydrology | `READY` | 36 States & 736 Districts verified; outside Chandrapur subdistricts/villages require LGD/Census GIS supply. |
| `dt_chandrapur_hand` | Terrain & Hydrology | `PILOT_READY` | Static 30m D8 HAND terrain indicator ONLY — **not** a dynamic hydrodynamic flood depth simulation. |
| `dt_cwc_gauges` | Terrain & Hydrology | `METADATA_ONLY` | 214 INDOFLOODS CWC station coordinates & danger thresholds; live water level requires NWIC API. |
| `dt_eq_historical` | Hazard Footprints | `READY` | NOAA NGDC + USGS M>=5.0 epicenters; pre-1960 locations have manual estimation variance. |
| `dt_cyclone_tracks` | Hazard Footprints | `READY` | 1,428 IBTrACS cyclone track LineStrings; shows storm center track rather than wind-field swath. |
| `dt_tsunami_events` | Hazard Footprints | `READY` | 21 NGDC tsunami triggers; inundation polygons require topobathy DEM. |
| `dt_eonet_multi_events` | Hazard Footprints | `READY` | 149 NASA EONET/GDACS satellite events; omits smaller local emergencies. |
| `dt_landslide_susceptibility` | Hazard Footprints | `DATA_BLOCKED` | Blocked on GSI Bhukosh portal authentication. |
| `dt_flood_sim_national` | Hazard Footprints | `UNAVAILABLE_NOT_SIMULATED` | 2D shallow-water simulation unbuilt; explicitly marked unavailable. |
| `dt_exposure_chandrapur_pop` | Exposure | `PILOT_READY` | Census 2011 + ESA WorldCover 10m across 1,886 Chandrapur villages. |
| `dt_exposure_national_pop` | Exposure | `DATA_BLOCKED` | WorldPop 100m / national PCA village polygons not yet ingested. |
| `dt_infra_shelters` | Operations | `SCHEMA_READY_EMPTY_REAL` | Operational PostgreSQL table ready; awaiting verified municipal/DDMA CSV import. |
| `dt_infra_closures` | Operations | `SCHEMA_READY_EMPTY_REAL` | Verified road closure workflow active; never implies unmonitored roads are safe. |

