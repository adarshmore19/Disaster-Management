# Multi-Hazard Scientific Taxonomy & Architecture

## 1. Taxonomy Coverage (`hazard_taxonomy`)

SentinelAI standardizes **59 hazard subtypes across 8 parent categories** stored in PostgreSQL (`hazard_taxonomy`):

| Parent Category | Subtype Count | Subtypes Implemented | Integrated Historical Events (`historical_disasters`) |
|---|---|---|---|
| **Hydrological** | **9** | `riverine_flood`, `urban_flood`, `flash_flood`, `cloudburst_flood`, `dam_break_flood`, `reservoir_release_flood`, `glacial_lake_outburst_flood`, `coastal_flood`, `storm_surge` | `11` (NASA EONET floods; Chandrapur riverine pilot separate) |
| **Geological** | **8** | `earthquake`, `landslide`, `rockfall`, `debris_flow`, `mudflow`, `land_subsidence`, `sinkhole`, `volcanic_hazard` (Barren Island) | `521` (NOAA NGDC + USGS ComCat M>=5.0) |
| **Cryospheric** | **7** | `snow_avalanche`, `ice_avalanche`, `glacier_collapse`, `glacier_slope_failure`, `glacial_lake_failure`, `snow_road_blockage`, `rock_avalanche` | `0` in open global feeds (schema & taxonomy ready; blocked on DGRE/GSI) |
| **Meteorological** | **14** | `tropical_cyclone`, `severe_cyclonic_storm`, `extremely_severe_cyclonic_storm`, `super_cyclonic_storm`, `tornado`, `thunderstorm`, `lightning`, `hailstorm`, `heatwave`, `cold_wave`, `extreme_rainfall`, `cloudburst`, `dust_storm`, `severe_wind` | `1,432` (NOAA IBTrACS NI storms + NASA EONET severe storms) |
| **Wildfire** | **6** | `forest_fire`, `grassland_fire`, `vegetation_fire`, `large_scale_wildfire`, `peat_fire`, `smoke_emergency` | `134` (NASA EONET / GDACS India wildfires) |
| **Agricultural & Climatic** | **5** | `meteorological_drought`, `agricultural_drought`, `hydrological_drought`, `crop_extreme_weather`, `livestock_climatic_event` | `0` (blocked on IMD gridded/MNCFC bulk series) |
| **Coastal & Marine** | **5** | `tsunami`, `coastal_erosion`, `coastal_storm_surge`, `coastal_inundation`, `marine_extreme_weather` | `21` (NOAA NGDC India Historical Tsunami DB) |
| **Other & Technological** | **5** | `industrial_accident`, `chemical_disaster`, `dam_failure`, `infrastructure_failure`, `biological_emergency` | `0` (extensible ingestion schema active) |

---

## 2. Scientific Normalization Notes

1. **Cryospheric Precision:** Rather than conflating mountain cryospheric phenomena under an ambiguous `"ice slide"` label, SentinelAI enforces distinct physical mechanisms (`snow_avalanche`, `ice_avalanche`, `glacier_collapse`, `glacier_slope_failure`, `glacial_lake_failure`, `snow_road_blockage`, and `rock_avalanche`), documented with Indian Himalayan source citations (DRDO-DGRE, GSI, NDMA, Wadia Institute).
2. **Independent Modeling:** Each hazard category tracks its own input feature stack, validation strategy, and data blockers in `hazard_model_registry` instead of forcing incompatible hazards into a single flood classifier.

