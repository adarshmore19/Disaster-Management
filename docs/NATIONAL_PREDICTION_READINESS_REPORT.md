# National Multi-Hazard Prediction Readiness Report

> **Strict Integrity Guarantee:** Zero machine-learning models in this release fabricate metrics, pseudo-labels, or probabilities. All `metrics_json` fields across `hazard_model_registry` are verified `NULL` until supervised labels and hazard inputs are acquired.

## 1. Independent Hazard Pipelines (`hazard_model_registry` — 10 Modules)

| Pipeline ID | Hazard Category | Current Readiness State | Available Assets | Explicit Missing Blockers |
|---|---|---|---|---|
| `flood_impact` | Hydrological | `BLOCKED_MISSING_LABELS` | Phase B LightGBM/LogReg pipeline implemented; Chandrapur 1,886 villages + 9,430 HAND features + INDOFLOODS 214 gauges | Verified locality-level positive/unaffected flood labels; daily CWC stage timeseries |
| `earthquake_shaking` | Geological | `DATA_AVAILABLE_MODEL_UNBUILT` | 102 NGDC + 419 USGS quakes (763 evidence rows) in `EPSG:4326` | National Vs30 site amplification grid; district structural fragility curves |
| `cyclone_track_wind` | Meteorological | `DATA_AVAILABLE_MODEL_UNBUILT` | 1,428 NOAA IBTrACS India trajectories & peak winds/pressures | IMD live cone adapter; coastal district kutcha/pucca vulnerability table |
| `tsunami_inundation` | Coastal/Marine | `DATA_AVAILABLE_MODEL_UNBUILT` | 21 NOAA NGDC tsunami records + littoral district geometries | Coastal <15m topobathy DEM; verified coastal shelter elevation registry |
| `wildfire_spread` | Wildfire | `DATA_AVAILABLE_MODEL_UNBUILT` | 134 NASA EONET India wildfire events | NASA FIRMS `MAP_KEY` / FSI fire-point historical series; live humidity/wind grids |
| `landslide_susceptibility` | Geological | `BLOCKED_MISSING_DATA` | 736 District polygons | GSI Bhukosh landslide polygon inventory; national 30m DEM slope mosaic |
| `drought_index` | Ag & Climatic | `BLOCKED_MISSING_DATA` | 736 District polygons for zonal stats | IMD 0.25° gridded rainfall NetCDF archive; NDVI/VCI anomalies |
| `heatwave_hazard` | Meteorological | `BLOCKED_MISSING_DATA` | District hierarchy | IMD daily Tmax & wet-bulb station feed; MODIS LST |
| `cryospheric_glof_avalanche` | Cryospheric | `BLOCKED_MISSING_DATA` | Himalayan State/District boundaries + 7 standardized subtypes | NRSC glacial lake polygons; DRDO-DGRE snowpack & high-altitude AWS telemetry |
| `lightning_convective` | Meteorological | `BLOCKED_MISSING_DATA` | National district taxonomy | IITM Damini / IMD lightning strike API access |

## 2. Safeguards Preventing Misrepresentation

- Chandrapur district flood impact estimation remains gated behind explicit dataset readiness checks (`/api/v1/predictions/readiness`).
- Static D8 HAND elevations and historical disaster registries are never marketed as calibrated probabilistic risk forecasts.
- Each hazard defines independent spatial-temporal holdout validation (e.g., leave-one-cyclone-out, leave-one-flood-event-out, seasonal landslide splits) so leakage is blocked by design.

