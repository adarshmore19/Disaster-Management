"""Reference catalogs for India-wide multi-hazard
taxonomy, data sources, models, and twin layers."""

from __future__ import annotations

from typing import Any

HAZARD_TAXONOMY_SEEDS: list[dict[str, Any]] = [
    # Hydrological (9)
    {
        "id": "riverine_flood",
        "parent_category": "hydrological",
        "subtype_name": "Riverine Flood",
        "description": (
            "Overbank river inundation driven by catchment rainfall, upstream tributary "
            "confluence, and prolonged stage exceedance."
        ),
        "relevant_regions": [
            "Ganga-Brahmaputra Basin",
            "Godavari Basin (Chandrapur)",
            "Mahanadi Basin",
            "Krishna Basin",
            "Assam & Bihar Plains",
        ],
        "data_requirements": [
            "CWC/WRIS gauge discharge",
            "IMD gridded rainfall",
            "DEM & HAND",
            "HydroRIVERS network",
            "Locality flood labels",
        ],
        "historical_datasets": [
            "NOAA/NASA EONET floods",
            "INDOFLOODS metadata",
            "Chandrapur pilot historical log",
        ],
        "prediction_readiness": "pipeline_built_blocked_by_labels",
        "source_references": [
            "NDMA Flood Guidelines",
            "CWC Flood Forecasting Manual",
            "WMO Multi-Hazard Terminology",
        ],
    },
    {
        "id": "urban_flood",
        "parent_category": "hydrological",
        "subtype_name": "Urban Flood",
        "description": (
            "Pluvial and drainage-surcharge inundation in dense municipal wards with high "
            "impervious cover."
        ),
        "relevant_regions": [
            "Mumbai",
            "Chennai",
            "Bengaluru",
            "Hyderabad",
            "Kolkata",
            "Pune",
            "Ahmedabad",
        ],
        "data_requirements": [
            "Sub-hourly AWS rainfall",
            "Stormwater drainage network",
            "High-res urban DEM (<5m)",
            "Ward waterlogging logs",
        ],
        "historical_datasets": ["NDMA Urban Flood Reports", "Municipal waterlogging logs"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": [
            "NDMA Urban Flooding Management",
            "Smart Cities Mission Drainage Specs",
        ],
    },
    {
        "id": "flash_flood",
        "parent_category": "hydrological",
        "subtype_name": "Flash Flood",
        "description": (
            "Rapid-onset (<6h) high-velocity flooding in steep catchments and foothill valleys."
        ),
        "relevant_regions": [
            "Uttarakhand",
            "Himachal Pradesh",
            "Sikkim",
            "Arunachal Pradesh",
            "Western Ghats",
            "Jammu & Kashmir",
        ],
        "data_requirements": [
            "Radar QPE",
            "Soil moisture",
            "Sub-daily GPM IMERG",
            "Steep slope catchment polygons",
        ],
        "historical_datasets": ["IMD Flash Flood Guidance", "CWC Himalayan reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["WMO Flash Flood Guidance System", "IMD FFGS South Asia"],
    },
    {
        "id": "cloudburst_flood",
        "parent_category": "hydrological",
        "subtype_name": "Cloudburst Flood",
        "description": (
            "Localized extreme precipitation (>100 mm/h) triggering catastrophic mountain "
            "valley flooding and debris surges."
        ),
        "relevant_regions": [
            "Ladakh",
            "Uttarakhand",
            "Himachal Pradesh",
            "Sikkim",
            "Northeast Himalaya",
        ],
        "data_requirements": [
            "Doppler weather radar",
            "Orographic convection indicators",
            "Slope drainage order",
        ],
        "historical_datasets": ["IMD Disaster Weather Events", "NDMA Situation Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD Cloudburst Definition", "NDMA Himalayan Hazard Studies"],
    },
    {
        "id": "dam_break_flood",
        "parent_category": "hydrological",
        "subtype_name": "Dam-Break Flood",
        "description": (
            "Sudden catastrophic downstream flood wave caused by structural dam breach or "
            "spillway failure."
        ),
        "relevant_regions": [
            (
                "Downstream reaches of major Indian reservoirs across Madhya Pradesh, "
                "Maharashtra, Gujarat, Kerala, Odisha"
            ),
        ],
        "data_requirements": [
            "NDSA Dam safety inspection",
            "Reservoir storage volume",
            "1D/2D unsteady hydrodynamic model",
            "Downstream valley geometry",
        ],
        "historical_datasets": ["NDSA / CWC Dam Safety Records"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["Dam Safety Act 2021 (India)", "NDSA Emergency Action Plans"],
    },
    {
        "id": "reservoir_release_flood",
        "parent_category": "hydrological",
        "subtype_name": "Reservoir-Release Flood",
        "description": (
            "Downstream floodplain inundation triggered or amplified by scheduled/emergency "
            "spillway gate releases (e.g., Irai Dam -> Chandrapur)."
        ),
        "relevant_regions": [
            "Wardha-Irai Basin (Chandrapur)",
            "Damodar Valley",
            "Krishna-Tungabhadra",
            "Cauvery",
            "Narmada",
        ],
        "data_requirements": [
            "Real-time reservoir inflow/outflow telemetry",
            "Spillway release logs",
            "Downstream reach travel times",
        ],
        "historical_datasets": ["WRIS Reservoir Data", "CWC flood advisories"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["CWC Integrated Reservoir Operation Guidelines"],
    },
    {
        "id": "glacial_lake_outburst_flood",
        "parent_category": "hydrological",
        "subtype_name": "Glacial Lake Outburst Flood (GLOF)",
        "description": (
            "Sudden release of meltwater from moraine- or ice-dammed high-altitude lakes "
            "causing severe downstream valley devastation."
        ),
        "relevant_regions": [
            "Sikkim (South Lhonak)",
            "Uttarakhand",
            "Himachal Pradesh",
            "Ladakh",
            "Arunachal Pradesh",
            "Jammu & Kashmir",
        ],
        "data_requirements": [
            "High-res optical/SAR glacial lake inventory",
            "Moraine stability",
            "Cryospheric slope trigger alerts",
            "River valley routing",
        ],
        "historical_datasets": ["NRSC/CWC Glacial Lake Inventory", "NDMA GLOF Compendium"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA Management of GLOF", "NRSC Glacial Lake Atlas"],
    },
    {
        "id": "coastal_flood",
        "parent_category": "hydrological",
        "subtype_name": "Coastal Flood",
        "description": (
            "Low-lying littoral inundation driven by spring tides, monsoon onshore winds, and "
            "wave setup."
        ),
        "relevant_regions": [
            "Sundarbans (West Bengal)",
            "Odisha Coast",
            "Andhra Pradesh",
            "Tamil Nadu",
            "Kerala",
            "Gujarat",
        ],
        "data_requirements": [
            "INCOIS tide gauge observations",
            "Coastal LiDAR/SRTM",
            "Shoreline bathymetry",
        ],
        "historical_datasets": ["INCOIS Coastal Advisories", "NASA EONET floods"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["INCOIS Coastal Vulnerability Index"],
    },
    {
        "id": "storm_surge",
        "parent_category": "hydrological",
        "subtype_name": "Storm Surge",
        "description": (
            "Abnormal sea-level rise along the coastline pushed by tropical cyclone wind "
            "stress and low central pressure."
        ),
        "relevant_regions": [
            "East Coast (Odisha, West Bengal, AP, TN)",
            "West Coast (Gujarat, Konkan)",
        ],
        "data_requirements": [
            "IBTrACS / IMD cyclone track & radius of maximum wind",
            "ADCIRC/INCOIS surge model",
            "Coastal DEM",
        ],
        "historical_datasets": ["NOAA IBTrACS NI storms", "IMD Cyclone eAtlas"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["IMD Storm Surge Advisories", "WMO Tropical Cyclone Programme"],
    },
    # Geological (8)
    {
        "id": "earthquake",
        "parent_category": "geological",
        "subtype_name": "Earthquake",
        "description": (
            "Seismic ground shaking and fault rupture across BIS Seismic Zones II-V, "
            "including Himalayan plate boundary and intraplate rifts."
        ),
        "relevant_regions": [
            "Zone V (Northeast, J&K, HP, Uttarakhand, Kutch, Andaman)",
            "Zone IV (Delhi-NCR, Bihar, North Bengal)",
            "Zone III (Peninsular corridors)",
        ],
        "data_requirements": [
            "USGS/NCS seismic catalog",
            "Vs30 site amplification",
            "BIS 1893 zone factors",
            "Building fragility taxonomy",
        ],
        "historical_datasets": ["NOAA NGDC Significant Earthquakes", "USGS ComCat India M>=5.0"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["NCS / MoES Seismological Network", "BIS IS 1893 Seismic Zoning"],
    },
    {
        "id": "landslide",
        "parent_category": "geological",
        "subtype_name": "Landslide",
        "description": (
            "Rotational or translational slope failure along steep hill ranges saturated by "
            "monsoon rainfall or destabilized by road cuts."
        ),
        "relevant_regions": [
            "Western Ghats (Kerala, Maharashtra, Karnataka)",
            "Himachal Pradesh",
            "Uttarakhand",
            "Sikkim",
            "Darjeeling",
            "NE States",
        ],
        "data_requirements": [
            "GSI Bhukosh landslide inventory",
            "DEM slope & curvature",
            "Antecedent rainfall thresholds",
            "Lithology",
        ],
        "historical_datasets": [
            "GSI Landslide Inventory",
            "NASA Cooperative Open Online Landslide Repository",
        ],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": [
            "GSI NLSM (National Landslide Susceptibility Mapping)",
            "NDMA Landslide Strategy",
        ],
    },
    {
        "id": "rockfall",
        "parent_category": "geological",
        "subtype_name": "Rockfall",
        "description": (
            "Rapid free-fall and bouncing of detached bedrock blocks along fractured highway "
            "cliffs and escarpments."
        ),
        "relevant_regions": [
            "NH-7 / Char Dham corridors",
            "Konkan Railway",
            "Western Ghats ghats",
            "Kashmir NH-44",
        ],
        "data_requirements": [
            "Rock mass discontinuity density",
            "Freeze-thaw / rainfall trigger",
            "Highway buffer geometry",
        ],
        "historical_datasets": ["BRO / NHAI Slope Failure Logs", "GSI Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["GSI Rockfall Assessment Guidelines"],
    },
    {
        "id": "debris_flow",
        "parent_category": "geological",
        "subtype_name": "Debris Flow",
        "description": (
            "Fast-moving water-saturated slurry of soil, boulders, and timber rushing down "
            "steep mountain channels."
        ),
        "relevant_regions": [
            "Uttarakhand",
            "Himachal Pradesh",
            "Sikkim",
            "Wayanad & Idukki (Kerala)",
            "Arunachal Pradesh",
        ],
        "data_requirements": [
            "Channel slope gradient",
            "Unconsolidated colluvium map",
            "Short-duration intense rainfall",
        ],
        "historical_datasets": ["GSI Post-Disaster Inventories", "IMD Event Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA Landslide & Debris Flow Guidelines"],
    },
    {
        "id": "mudflow",
        "parent_category": "geological",
        "subtype_name": "Mudflow",
        "description": (
            "Fine-grained cohesive earth and clay slurry mobilization triggered by prolonged "
            "monsoon saturation."
        ),
        "relevant_regions": [
            "Western Ghats lateritic slopes",
            "Nilgiris",
            "Meghalaya",
            "Nagaland",
        ],
        "data_requirements": ["Regolith moisture", "Clay mineralogy", "Cumulative 72h rainfall"],
        "historical_datasets": ["SDMA Event Logs", "GSI Site Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["GSI Geohazard Compendium"],
    },
    {
        "id": "land_subsidence",
        "parent_category": "geological",
        "subtype_name": "Land Subsidence",
        "description": (
            "Gradual or sudden ground sinking caused by groundwater extraction, underground "
            "coal mining voids, or slope creep (e.g., Joshimath, Jharia)."
        ),
        "relevant_regions": [
            "Joshimath (Uttarakhand)",
            "Jharia & Raniganj Coalfields",
            "Chandrapur Mining Belt",
            "Delhi-NCR Alluvium",
        ],
        "data_requirements": [
            "Sentinel-1 InSAR LOS deformation",
            "Coal mine void polygons",
            "Piezometric water-table drop",
        ],
        "historical_datasets": ["NRSC InSAR Deformation Reports", "CMPDI Mining Subsidence"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NRSC/ISRO Subsidence Studies", "NDMA Joshimath Report"],
    },
    {
        "id": "sinkhole",
        "parent_category": "geological",
        "subtype_name": "Sinkhole",
        "description": "Sudden surface collapse into subterranean karst or mining cavities.",
        "relevant_regions": [
            "Meghalaya Karst Belt",
            "Central/Eastern Coal Belts",
            "Urban pipe-leak cavities",
        ],
        "data_requirements": [
            "Carbonate lithology",
            "Subsurface cavity survey",
            "Water-main rupture logs",
        ],
        "historical_datasets": ["GSI Site Incident Records"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["GSI Karst & Cavity Investigations"],
    },
    {
        "id": "volcanic_hazard",
        "parent_category": "geological",
        "subtype_name": "Volcanic Hazard",
        "description": (
            "Ash emission, lava effusion, and maritime advisories restricted geographically "
            "to India's active Andaman arc (Barren Island)."
        ),
        "relevant_regions": ["Andaman & Nicobar Islands (Barren Island / Narcondam)"],
        "data_requirements": [
            "VAAC Darwin ash advisories",
            "MODIS/VIIRS thermal anomalies",
            "Aeronautical exclusion zones",
        ],
        "historical_datasets": ["Smithsonian Global Volcanism Program", "GSI Andaman Monitoring"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["GSI Barren Island bulletins", "Smithsonian GVP"],
    },
    # Cryospheric (7 — accurate subtypes rather than ambiguous 'ice slide')
    {
        "id": "snow_avalanche",
        "parent_category": "cryospheric",
        "subtype_name": "Snow Avalanche",
        "description": (
            "Rapid slab or loose-snow mass movement down snow-covered Himalayan slopes "
            "exceeding 25-30°."
        ),
        "relevant_regions": [
            "Jammu & Kashmir",
            "Ladakh",
            "Himachal Pradesh (Lahaul-Spiti)",
            "Uttarakhand",
            "Sikkim",
            "Arunachal Pradesh",
        ],
        "data_requirements": [
            "DGRE/SASE snowpack stratigraphy",
            "Slope aspect & angle",
            "Fresh snowfall water equivalent",
            "Wind-loading index",
        ],
        "historical_datasets": ["DRDO-DGRE Avalanche Bulletins"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": [
            "DRDO DGRE (formerly SASE) Avalanche Bulletins",
            "NDMA Snow Avalanche Guidelines",
        ],
    },
    {
        "id": "ice_avalanche",
        "parent_category": "cryospheric",
        "subtype_name": "Ice Avalanche",
        "description": (
            "Serac or hanging-glacier fracture generating high-momentum ice-block avalanches "
            "(scientific subtype replacing informal 'ice slide')."
        ),
        "relevant_regions": ["High Himalaya (>4,000m): Garhwal, Kumaon, Karakoram, Sikkim"],
        "data_requirements": [
            "High-res optical glacier crevasse mapping",
            "Permafrost temperature trend",
            "Hanging-glacier slope",
        ],
        "historical_datasets": ["DGRE / GSI Glaciology Bulletins"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IACS Cryospheric Classification", "NDMA Cryosphere Studies"],
    },
    {
        "id": "glacier_collapse",
        "parent_category": "cryospheric",
        "subtype_name": "Glacier Collapse",
        "description": (
            "Large-scale detachment of a glacier tongue triggered by basal lubrication, "
            "warming permafrost, or bedrock failure."
        ),
        "relevant_regions": ["High Himalayan Glaciated Valleys"],
        "data_requirements": [
            "Multi-temporal SAR velocity",
            "Ice thickness estimation",
            "Thermal anomalies",
        ],
        "historical_datasets": [
            "GSI Glaciology Inventory",
            "Scientific Peer-Reviewed Case Studies",
        ],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["ICIMOD Cryosphere Knowledge Hub"],
    },
    {
        "id": "glacier_slope_failure",
        "parent_category": "cryospheric",
        "subtype_name": "Glacier-Related Slope Failure",
        "description": (
            "Debuttressed valley-wall rock/moraine collapse following rapid glacier retreat "
            "and permafrost thaw."
        ),
        "relevant_regions": [
            "Uttarakhand (Rishiganga corridor)",
            "Sikkim",
            "Himachal Pradesh",
            "Ladakh",
        ],
        "data_requirements": [
            "Glacier terminus retreat time series",
            "Permafrost warming zones",
            "Valley rockwall steepness",
        ],
        "historical_datasets": ["Chamoli 2021 scientific post-mortem", "GSI Cryosphere Logs"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["Shugar et al. (Science 2021)", "NDMA Mountain Hazard Guidance"],
    },
    {
        "id": "glacial_lake_failure",
        "parent_category": "cryospheric",
        "subtype_name": "Glacial Lake Dam Failure",
        "description": (
            "Piping, overtopping, or ice-core melt failure of natural moraine dams impounding "
            "supraglacial or proglacial lakes."
        ),
        "relevant_regions": [
            "Sikkim",
            "Uttarakhand",
            "Himachal Pradesh",
            "Ladakh",
            "Arunachal Pradesh",
        ],
        "data_requirements": [
            "Moraine dam freeboard & width",
            "Lake area expansion trajectory",
            "InSAR subsidence on moraine",
        ],
        "historical_datasets": ["CWC/NRSC Glacial Lake Monitoring"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA GLOF Risk Assessment Protocol"],
    },
    {
        "id": "snow_road_blockage",
        "parent_category": "cryospheric",
        "subtype_name": "Snow-Related Road Blockage",
        "description": (
            "High-altitude strategic pass closures caused by drifting snow, black ice, or "
            "minor avalanche deposition."
        ),
        "relevant_regions": [
            "Zoji La",
            "Rohtang/Atal Tunnel corridors",
            "Sela Pass",
            "Nathu La",
            "Khardung La",
        ],
        "data_requirements": [
            "BRO road status feeds",
            "High-elevation snowfall forecast",
            "Wind drift",
        ],
        "historical_datasets": ["BRO Winter Clearance Bulletins"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["Border Roads Organisation Operational Bulletins"],
    },
    {
        "id": "rock_avalanche",
        "parent_category": "cryospheric",
        "subtype_name": "Cryospheric Rock Avalanche",
        "description": (
            "Long-runout rock-ice mixture avalanche detached from frozen high-altitude peaks "
            "(e.g., 2021 Chamoli Ronti Peak trigger)."
        ),
        "relevant_regions": ["High Himalaya (>3,500m)"],
        "data_requirements": [
            "Permafrost boundary DEM",
            "High-altitude seismic triggers",
            "Valley runout geometry",
        ],
        "historical_datasets": ["Wadia Institute of Himalayan Geology Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["WIHG / GSI Himalayan Investigations"],
    },
    # Meteorological (14)
    {
        "id": "tropical_cyclone",
        "parent_category": "meteorological",
        "subtype_name": "Tropical Cyclone",
        "description": (
            "Organized warm-core cyclonic disturbance in the Bay of Bengal or Arabian Sea "
            "(34-47 kt sustained winds)."
        ),
        "relevant_regions": [
            "Odisha",
            "Andhra Pradesh",
            "West Bengal",
            "Tamil Nadu",
            "Puducherry",
            "Gujarat",
            "Maharashtra",
        ],
        "data_requirements": [
            "IBTrACS / IMD RSMC New Delhi track",
            "SST & wind shear",
            "Coastal district buffers",
        ],
        "historical_datasets": ["NOAA IBTrACS North Indian Ocean", "NASA EONET Severe Storms"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["IMD RSMC New Delhi Classification", "NOAA IBTrACS v04r01"],
    },
    {
        "id": "severe_cyclonic_storm",
        "parent_category": "meteorological",
        "subtype_name": "Severe Cyclonic Storm",
        "description": (
            "IMD-classified Severe Cyclonic Storm (48-63 kt sustained surface winds) driving "
            "structural wind damage and coastal surge."
        ),
        "relevant_regions": ["Bay of Bengal & Arabian Sea Littoral States"],
        "data_requirements": [
            "3-min MSW wind estimates",
            "Landfall coordinates",
            "Surge elevation",
        ],
        "historical_datasets": ["NOAA IBTrACS NI", "IMD Cyclone Advisories"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["IMD Cyclone Warning SOP"],
    },
    {
        "id": "extremely_severe_cyclonic_storm",
        "parent_category": "meteorological",
        "subtype_name": "Extremely Severe Cyclonic Storm",
        "description": (
            "High-intensity cyclone (90-119 kt, e.g., Fani 2019, Tauktae 2021) causing "
            "widespread housing, power, and telecom disruption."
        ),
        "relevant_regions": [
            "Odisha",
            "Andhra Pradesh",
            "Gujarat",
            "Konkan/Maharashtra",
            "West Bengal",
        ],
        "data_requirements": [
            "Eyewall track corridor",
            "Power/telecom grid exposure",
            "Wind speed gust factors",
        ],
        "historical_datasets": ["NOAA IBTrACS NI"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["NDMA Cyclone Management Guidelines"],
    },
    {
        "id": "super_cyclonic_storm",
        "parent_category": "meteorological",
        "subtype_name": "Super Cyclonic Storm",
        "description": (
            "Extreme tropical cyclone (>=120 kt / 222 km/h, e.g., 1999 Odisha, Amphan 2020) "
            "causing catastrophic surge and multi-district devastation."
        ),
        "relevant_regions": ["Odisha", "West Bengal (Sundarbans)", "Andhra Pradesh"],
        "data_requirements": [
            "Full track & radius fields",
            "Evacuation shelter capacity",
            "Multi-day rainfall envelope",
        ],
        "historical_datasets": ["NOAA IBTrACS NI"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["IMD RSMC Tropical Cyclone Scale"],
    },
    {
        "id": "tornado",
        "parent_category": "meteorological",
        "subtype_name": "Tornado / Funnel Vortex",
        "description": (
            "Violently rotating column of air in contact with the ground associated with "
            "severe Gangetic pre-monsoon convection."
        ),
        "relevant_regions": ["West Bengal", "Assam", "Bihar", "Odisha", "Eastern UP"],
        "data_requirements": [
            "Doppler velocity couplets",
            "CAPE & deep-layer shear",
            "Verified ground damage swath",
        ],
        "historical_datasets": ["IMD Pre-Monsoon Tornado Compendium"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD Severe Convection Bulletins"],
    },
    {
        "id": "thunderstorm",
        "parent_category": "meteorological",
        "subtype_name": "Severe Thunderstorm / Kalbaisakhi",
        "description": (
            "Deep convective squall lines producing damaging downburst gusts, heavy rain, and "
            "structural treefalls."
        ),
        "relevant_regions": [
            "Gangetic West Bengal",
            "Jharkhand",
            "Odisha",
            "Bihar",
            "North India Plains",
        ],
        "data_requirements": [
            "Doppler radar reflectivity",
            "Nowcast 0\u20133h alerts",
            "District warning history",
        ],
        "historical_datasets": ["IMD Nowcast Bulletins"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD Nor'wester / Kalbaisakhi Advisories"],
    },
    {
        "id": "lightning",
        "parent_category": "meteorological",
        "subtype_name": "Lightning",
        "description": (
            "Cloud-to-ground electrical discharge—India's highest single-cause weather "
            "fatality driver across eastern & central rural belts."
        ),
        "relevant_regions": [
            "Odisha",
            "Madhya Pradesh",
            "Bihar",
            "Jharkhand",
            "Uttar Pradesh",
            "Maharashtra (Vidarbha)",
        ],
        "data_requirements": [
            "IITM / IMD Damini lightning strike density",
            "Cloud-top IR temperature",
            "Agricultural labour exposure",
        ],
        "historical_datasets": [
            "NCRB Lightning Fatality Statistics",
            "Climate Resilient Observing Systems Promotion Council Reports",
        ],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA Action Plan on Lightning", "IITM Pune Damini"],
    },
    {
        "id": "hailstorm",
        "parent_category": "meteorological",
        "subtype_name": "Hailstorm",
        "description": (
            "Pre-monsoon/winter convective hail deposition devastating standing rabi crops, "
            "orchards, and rural roofing."
        ),
        "relevant_regions": [
            "Vidarbha (Chandrapur/Nagpur)",
            "Marathwada",
            "Madhya Pradesh",
            "Himachal Orchards",
            "Haryana",
            "Rajasthan",
        ],
        "data_requirements": [
            "Freezing level altitude",
            "Dual-pol radar ZDR/CC",
            "Crop phenology calendar",
        ],
        "historical_datasets": ["State Revenue Crop Damage Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD Hailstorm Bulletins"],
    },
    {
        "id": "heatwave",
        "parent_category": "meteorological",
        "subtype_name": "Heatwave / Severe Heatwave",
        "description": (
            "Prolonged maximum temperature exceedance (>40°C plains / >45°C or +4.5°C "
            "anomaly) elevating heat-stroke mortality and grid load."
        ),
        "relevant_regions": [
            "Vidarbha (Chandrapur)",
            "Rajasthan",
            "Telangana",
            "AP",
            "Odisha",
            "Bihar",
            "Delhi-NCR",
            "Gujarat",
        ],
        "data_requirements": [
            "IMD station Tmax & wet-bulb index",
            "Urban heat island LST",
            "Heat Action Plan vulnerability",
        ],
        "historical_datasets": ["IMD Heatwave Bulletins", "NDMA Heat Action Plan Data"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD Heatwave Criteria", "NDMA Heat Action Plan Guidelines"],
    },
    {
        "id": "cold_wave",
        "parent_category": "meteorological",
        "subtype_name": "Cold Wave / Frost",
        "description": (
            "Severe minimum temperature drop and persistent dense fog disrupting rail/air "
            "transit and causing hypothermia/frost crop loss."
        ),
        "relevant_regions": [
            "Punjab",
            "Haryana",
            "Delhi-NCR",
            "Uttar Pradesh",
            "Bihar",
            "Rajasthan",
            "Jammu & Kashmir",
        ],
        "data_requirements": [
            "IMD station Tmin anomalies",
            "Dense fog visibility logs",
            "Night shelter capacity",
        ],
        "historical_datasets": ["IMD Winter Weather Summaries"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA Cold Wave Action Plan"],
    },
    {
        "id": "extreme_rainfall",
        "parent_category": "meteorological",
        "subtype_name": "Extreme Rainfall",
        "description": (
            "Single-day (>204.4 mm) or multi-day synoptic monsoon depression precipitation "
            "driving regional flooding."
        ),
        "relevant_regions": [
            "Konkan & Western Ghats",
            "Central India (Vidarbha/MP)",
            "Northeast India",
            "Coastal Belts",
        ],
        "data_requirements": [
            "IMD 0.25\u00b0 gridded rainfall",
            "GPM IMERG 30-min",
            "Synoptic low-pressure tracks",
        ],
        "historical_datasets": ["IMD Gridded Archive (1901-present)"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD Precipitation Classification"],
    },
    {
        "id": "cloudburst",
        "parent_category": "meteorological",
        "subtype_name": "Cloudburst",
        "description": (
            "Synoptic/orographic intense rainfall >=100 mm/hr within a 20-30 km² catchment."
        ),
        "relevant_regions": [
            "Uttarakhand",
            "Himachal Pradesh",
            "Jammu & Kashmir",
            "Ladakh",
            "Sikkim",
        ],
        "data_requirements": [
            "Orographic vertical velocity",
            "Sub-hourly AWS/Radar",
            "Catchment topography",
        ],
        "historical_datasets": ["IMD Disaster Compendia"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD Technical Definition"],
    },
    {
        "id": "dust_storm",
        "parent_category": "meteorological",
        "subtype_name": "Dust Storm / Andhi",
        "description": (
            "Dry convective outflow and haboob winds entraining Thar desert aerosols across "
            "the Indo-Gangetic plain."
        ),
        "relevant_regions": ["Rajasthan", "Haryana", "Delhi-NCR", "Western UP", "Punjab"],
        "data_requirements": [
            "AOD satellite retrievals",
            "Pre-monsoon boundary layer gusts",
            "PM10 monitoring",
        ],
        "historical_datasets": ["IMD Dust Storm Events"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD SDS-WAS Sand & Dust Storm"],
    },
    {
        "id": "severe_wind",
        "parent_category": "meteorological",
        "subtype_name": "Severe Wind Event",
        "description": (
            "Non-cyclonic damaging synoptic or topographic winds affecting transmission "
            "towers, cranes, and coastal craft."
        ),
        "relevant_regions": ["Pan-India coastal & mountain passes"],
        "data_requirements": ["Anemometer peak gusts", "Gust-damage reports"],
        "historical_datasets": ["IMD High Wind Logs"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["BIS Wind Load Zones IS 875"],
    },
    # Wildfire (6)
    {
        "id": "forest_fire",
        "parent_category": "wildfire",
        "subtype_name": "Forest Fire",
        "description": (
            "Dry-deciduous and pine-needle surface/crown fires across Indian Reserve Forests "
            "and Tiger Reserves (e.g., Tadoba-Andhari, Uttarakhand)."
        ),
        "relevant_regions": [
            "Uttarakhand",
            "Himachal",
            "Odisha",
            "Chhattisgarh",
            "Madhya Pradesh",
            "Maharashtra (Gadchiroli/Chandrapur)",
            "Northeast",
        ],
        "data_requirements": [
            "MODIS/VIIRS active hotspots (FIRMS/FSI)",
            "Fuel dryness & NDVI",
            "Forest beat boundaries",
            "Wind speed",
        ],
        "historical_datasets": ["NASA EONET India Wildfires", "FSI Forest Fire Bulletins"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["FSI Forest Fire Alert System (FAST)", "NASA FIRMS / EONET"],
    },
    {
        "id": "grassland_fire",
        "parent_category": "wildfire",
        "subtype_name": "Grassland & Scrub Fire",
        "description": (
            "Fast-spreading dry savanna, tall-grass floodplain, and scrubland fires "
            "threatening wildlife habitats and rural perimeters."
        ),
        "relevant_regions": ["Terai Arc", "Kaziranga", "Kutch Banni", "Deccan Scrub"],
        "data_requirements": [
            "Thermal hotspots",
            "Grassland land-cover mask",
            "Pre-monsoon dryness",
        ],
        "historical_datasets": ["NASA EONET India Wildfires"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["FSI Land-Cover Fire Stratification"],
    },
    {
        "id": "vegetation_fire",
        "parent_category": "wildfire",
        "subtype_name": "Agricultural / Vegetation Fire",
        "description": (
            "Stubble/residue and peri-urban vegetation fires generating severe regional haze "
            "and respiratory emergencies."
        ),
        "relevant_regions": ["Punjab", "Haryana", "Western UP", "Madhya Pradesh"],
        "data_requirements": [
            "VIIRS 375m hotspots",
            "Cropland mask",
            "Boundary-layer ventilation index",
        ],
        "historical_datasets": ["IARI CREAMS Bulletins", "NASA EONET"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["IARI Residue Burning Monitoring"],
    },
    {
        "id": "large_scale_wildfire",
        "parent_category": "wildfire",
        "subtype_name": "Large-Scale Wildfire Complex",
        "description": (
            "Multi-day complex forest fires spanning >500 hectares across multiple forest "
            "divisions requiring aerial/NDRF suppression."
        ),
        "relevant_regions": [
            "Uttarakhand Garhwal/Kumaon",
            "Simlipal (Odisha)",
            "Bastar/Gadchiroli",
            "Manipur/Mizoram",
        ],
        "data_requirements": [
            "GDACS/EONET burned area hectares",
            "Sentinel-2 dNBR severity",
            "Suppression access roads",
        ],
        "historical_datasets": ["NASA EONET / GDACS Wildfire Reports"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["NDMA National Action Plan on Forest Fires"],
    },
    {
        "id": "peat_fire",
        "parent_category": "wildfire",
        "subtype_name": "Organic / Subsurface Soil Fire",
        "description": (
            "Smouldering organic-rich marsh or coal-seam adjacent ground fire producing "
            "persistent toxic smoke."
        ),
        "relevant_regions": [
            "Assam/Manipur wetlands",
            "Coalfield outcrop belts (Jharia/Chandrapur)",
        ],
        "data_requirements": ["SWIR/TIR anomalies", "Subsurface temperature logs"],
        "historical_datasets": ["CMPDI Thermal Surveys"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["DGMS Coalfield Fire Monitoring"],
    },
    {
        "id": "smoke_emergency",
        "parent_category": "wildfire",
        "subtype_name": "Transboundary Smoke & Air Quality Emergency",
        "description": (
            "Severe PM2.5 / CO plumes triggered by biomass burning and stagnant winter "
            "inversions affecting urban health."
        ),
        "relevant_regions": [
            "Indo-Gangetic Plain",
            "Himalayan Valleys",
            "Central India Forest Corridors",
        ],
        "data_requirements": [
            "CPCB CAAQMS AQI feeds",
            "MODIS AOD plume transport",
            "Hospital respiratory caseload",
        ],
        "historical_datasets": ["CPCB National Air Quality Index Archive"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["CPCB GRAP & NDMA Air Emergency Advisories"],
    },
    # Agricultural & Climatic (5)
    {
        "id": "meteorological_drought",
        "parent_category": "agricultural_climatic",
        "subtype_name": "Meteorological Drought",
        "description": (
            "Seasonal rainfall deficit >=26% (moderate) or >50% (severe) below long-period "
            "normal across meteorological subdivisions."
        ),
        "relevant_regions": [
            "Marathwada",
            "Vidarbha",
            "Bundelkhand",
            "Rajasthan",
            "Rayalaseema",
            "North Interior Karnataka",
        ],
        "data_requirements": [
            "IMD SPI / SPEI standardized precipitation indices",
            "Monsoon onset/withdrawal dates",
        ],
        "historical_datasets": ["IMD Subdivisional Rainfall Archive"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["Ministry of Agriculture Drought Manual 2020"],
    },
    {
        "id": "agricultural_drought",
        "parent_category": "agricultural_climatic",
        "subtype_name": "Agricultural Drought",
        "description": (
            "Root-zone soil moisture stress during critical kharif/rabi growth stages "
            "degrading crop vigor (NDVI/VCI deficits)."
        ),
        "relevant_regions": [
            "Rainfed agro-ecological zones across Maharashtra, Karnataka, MP, Rajasthan, Odisha",
        ],
        "data_requirements": [
            "ISRO/MNCFC NDVI/VCI anomalies",
            "PASM soil moisture",
            "Kharif sown area statistics",
        ],
        "historical_datasets": ["MNCFC FASAL/NADAMS Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["DAC&FW Manual for Drought Management", "MNCFC"],
    },
    {
        "id": "hydrological_drought",
        "parent_category": "agricultural_climatic",
        "subtype_name": "Hydrological Drought",
        "description": (
            "Prolonged depletion of surface reservoirs, river baseflows, and aquifer heads "
            "affecting drinking-water tankers and irrigation."
        ),
        "relevant_regions": [
            "Peninsular Hard-Rock Aquifers",
            "Latur/Solapur/Beed",
            "Bundelkhand",
            "Cauvery Basin",
        ],
        "data_requirements": [
            "CWC 150-reservoir storage bulletins",
            "CGWB piezometric groundwater levels",
        ],
        "historical_datasets": ["CWC Weekly Reservoir Bulletins"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["CWC Reservoir Storage Monitoring", "CGWB"],
    },
    {
        "id": "crop_extreme_weather",
        "parent_category": "agricultural_climatic",
        "subtype_name": "Crop-Impacting Extreme Weather",
        "description": (
            "Unseasonal rains, hail, heat-spikes at grain-filling, or frost degrading crop "
            "yields (distinct from macro drought)."
        ),
        "relevant_regions": ["Wheat & horticulture belts (Punjab, Haryana, MP, MH, HP)"],
        "data_requirements": ["Crop stage calendar", "Agromet advisories", "PMFBY loss surveys"],
        "historical_datasets": ["State Agricultural Relief Logs"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["IMD Gramin Krishi Mausam Sewa"],
    },
    {
        "id": "livestock_climatic_event",
        "parent_category": "agricultural_climatic",
        "subtype_name": "Livestock-Impacting Climatic Event",
        "description": (
            "Fodder scarcity, heat-stress mortality, or severe mountain snowfall impacting "
            "pastoral livelihoods."
        ),
        "relevant_regions": ["Western Rajasthan", "Kutch", "Ladakh Changthang", "Deccan Plateau"],
        "data_requirements": [
            "Pasture biomass anomaly",
            "Thermal-Humidity Index (THI)",
            "Fodder camp inventory",
        ],
        "historical_datasets": ["State Animal Husbandry Relief Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA Fodder & Livestock Relief Framework"],
    },
    # Coastal & Marine (5)
    {
        "id": "tsunami",
        "parent_category": "coastal_marine",
        "subtype_name": "Tsunami",
        "description": (
            "Submarine seismic or landslide-generated long-period ocean wave trains "
            "threatening Indian Ocean coasts (Andaman-Sumatra & Makran trenches)."
        ),
        "relevant_regions": [
            "Andaman & Nicobar",
            "Tamil Nadu",
            "Puducherry",
            "Andhra Pradesh",
            "Kerala",
            "Odisha",
            "Gujarat (Makran risk)",
        ],
        "data_requirements": [
            "INCOIS ITEWC BPR buoys",
            "Subduction earthquake M>=6.5",
            "Runup elevation DEM",
        ],
        "historical_datasets": ["NOAA NGDC Historical Tsunami Database (India: 21 events)"],
        "prediction_readiness": "data_available_model_unbuilt",
        "source_references": ["INCOIS Indian Tsunami Early Warning Centre", "NOAA NGDC"],
    },
    {
        "id": "coastal_erosion",
        "parent_category": "coastal_marine",
        "subtype_name": "Coastal Erosion",
        "description": (
            "Chronic and storm-accelerated shoreline retreat threatening fishing villages and "
            "coastal highways."
        ),
        "relevant_regions": [
            "Kerala",
            "West Bengal (Sagar/Ghoramara)",
            "Odisha (Kendrapara)",
            "Puducherry",
            "Karnataka",
        ],
        "data_requirements": [
            "NCCR shoreline change atlas (1990\u2013present)",
            "Nearshore wave energy",
        ],
        "historical_datasets": ["NCCR MoES Shoreline Atlas"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NCCR National Assessment of Shoreline Changes"],
    },
    {
        "id": "coastal_storm_surge",
        "parent_category": "coastal_marine",
        "subtype_name": "Coastal Storm Surge & Kallakadal",
        "description": (
            "Extreme coastal inundation from cyclone surge or Indian Ocean 'Kallakadal' long- "
            "period swell waves."
        ),
        "relevant_regions": [
            "Kerala & Tamil Nadu coast (Kallakadal)",
            "Odisha",
            "Sundarbans",
            "Gujarat",
        ],
        "data_requirements": [
            "INCOIS Swell Surge Forecast",
            "Tidal phase",
            "Coastal berm elevation",
        ],
        "historical_datasets": ["INCOIS Kallakadal Advisories"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["INCOIS High Wave & Swell Surge Alerts"],
    },
    {
        "id": "coastal_inundation",
        "parent_category": "coastal_marine",
        "subtype_name": "Compound Coastal-Estuarine Inundation",
        "description": (
            "Simultaneous riverine flood discharge colliding with high spring tide or storm "
            "surge in deltaic estuaries."
        ),
        "relevant_regions": [
            "Sundarbans",
            "Mahanadi Delta",
            "Godavari-Krishna Deltas",
            "Vembanad Backwaters",
        ],
        "data_requirements": [
            "Coupled river stage + coastal surge levels",
            "Estuarine bathymetry",
        ],
        "historical_datasets": ["INCOIS-CWC Joint Case Studies"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["INCOIS Multi-Hazard Coastal Studies"],
    },
    {
        "id": "marine_extreme_weather",
        "parent_category": "coastal_marine",
        "subtype_name": "Marine Extreme Weather / Rough Seas",
        "description": (
            "Sudden squalls and >3.5m significant wave height endangering artisanal fishing "
            "fleets and offshore platforms."
        ),
        "relevant_regions": ["EEZ India, Arabian Sea, Bay of Bengal coastal fisheries"],
        "data_requirements": ["INCOIS Fishermen Warning Feeds", "Scatterometer surface winds"],
        "historical_datasets": ["Indian Coast Guard SAR Statistics"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["INCOIS Ocean State Forecast"],
    },
    # Other Hazards (5)
    {
        "id": "industrial_accident",
        "parent_category": "other_hazards",
        "subtype_name": "Industrial Accident",
        "description": (
            "Refinery, coal mine, power plant, or factory explosions/fires requiring "
            "hazardous-radius evacuation."
        ),
        "relevant_regions": [
            "Industrial corridors (Gujarat, Maharashtra, Tamil Nadu, Jharkhand, Odisha)",
        ],
        "data_requirements": [
            "PESO/DISH hazardous factory registry",
            "Downwind dispersion buffer",
            "Emergency mutual-aid inventory",
        ],
        "historical_datasets": ["NDMA Chemical/Industrial Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["Manufacture, Storage and Import of Hazardous Chemicals Rules"],
    },
    {
        "id": "chemical_disaster",
        "parent_category": "other_hazards",
        "subtype_name": "Chemical / Hazmat Release",
        "description": (
            "Toxic gas, ammonia, chlorine, or hazardous chemical leak from plants or highway "
            "tanker crashes."
        ),
        "relevant_regions": ["MAH (Major Accident Hazard) districts across India"],
        "data_requirements": [
            "ALOHA-style Gaussian dispersion inputs",
            "Meteorological stability class",
            "Hospital antidotes inventory",
        ],
        "historical_datasets": ["NDMA MAH Unit Compendium"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA Chemical Disasters (Industrial) Guidelines"],
    },
    {
        "id": "dam_failure",
        "parent_category": "other_hazards",
        "subtype_name": "Dam / Embankment Structural Failure",
        "description": (
            "Seepage, piping, overtopping, or gate failure on major dams, barrages, or flood "
            "embankments."
        ),
        "relevant_regions": ["Bihar/Assam embankments", "National Register of Large Dams basins"],
        "data_requirements": ["NRLD structural metadata", "Piezometric seepage monitoring"],
        "historical_datasets": ["CWC/NDSA Structural Incident Reports"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["National Dam Safety Authority"],
    },
    {
        "id": "infrastructure_failure",
        "parent_category": "other_hazards",
        "subtype_name": "Critical Infrastructure Failure",
        "description": (
            "Bridge collapse, tunnel emergency, regional grid blackout, or levee breach "
            "amplifying public safety risk."
        ),
        "relevant_regions": ["Pan-India transport, grid, and water supply assets"],
        "data_requirements": ["Asset health registry", "Structural load exceedance logs"],
        "historical_datasets": ["NDMA / Ministry Incident Archives"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA Critical Infrastructure Resilience Framework"],
    },
    {
        "id": "biological_emergency",
        "parent_category": "other_hazards",
        "subtype_name": "Biological / Public Health Emergency",
        "description": (
            "Post-flood vector/waterborne outbreak or zoonotic epidemic surge requiring "
            "medical surge logistics."
        ),
        "relevant_regions": ["Pan-India districts (IDSP integrated surveillance)"],
        "data_requirements": [
            "IDSP weekly outbreak alerts",
            "District hospital bed & Cold-chain capacity",
        ],
        "historical_datasets": ["NCDC / IDSP Public Bulletins"],
        "prediction_readiness": "schema_ready_data_blocked",
        "source_references": ["NDMA Biological Disasters Guidelines"],
    },
]

NATIONAL_DATASET_SEEDS: list[dict[str, Any]] = [
    # --- Integrated & Acquired Real Datasets ---
    {
        "id": "geoboundaries_india_adm1",
        "name": "geoBoundaries India ADM1 (States & UTs)",
        "scope": "international_open",
        "publisher": "William & Mary geoBoundaries (Census/SOI derived)",
        "access_method": "REST Metadata JSON + Simplified GeoJSON download",
        "coverage": "All 28 Indian States and 8 Union Territories (36 polygons)",
        "historical_period": "Release v6 (2023-2024 aligned)",
        "spatial_resolution": "Vector polygon (simplified national topology, EPSG:4326)",
        "granularity": "State / Union Territory",
        "license": "CC BY 2.5 IN / geoBoundaries open academic/operational terms",
        "attribution": "geoBoundaries v6.0 — Runfola et al.",
        "restrictions": (
            "Not a legally binding Survey of India international boundary instrument; "
            "simplified geometry for rapid rendering."
        ),
        "data_quality_notes": (
            "Clean 36-unit ADM1 coverage with ISO 3166-2:IN codes; Telangana/Ladakh/Jammu & "
            "Kashmir reflected."
        ),
        "integration_status": "INTEGRATED",
        "record_count": 36,
        "source_url": "https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/",
    },
    {
        "id": "geoboundaries_india_adm2",
        "name": "geoBoundaries India ADM2 (Districts)",
        "scope": "international_open",
        "publisher": "William & Mary geoBoundaries",
        "access_method": "REST Metadata JSON + Simplified GeoJSON download",
        "coverage": "736 Indian Districts across 36 States/UTs",
        "historical_period": "Release v6",
        "spatial_resolution": "Vector polygon (EPSG:4326)",
        "granularity": "District",
        "license": "ODbL 1.0",
        "attribution": "geoBoundaries ADM2 India (ODbL 1.0)",
        "restrictions": (
            "Does not include subdistricts (ADM3 unavailable on API); newly split districts "
            "post-2023 tracked via boundary version lineage."
        ),
        "data_quality_notes": (
            "Reconciled cleanly against Chandrapur District pilot (`pilot_district_id`) and "
            "parent States."
        ),
        "integration_status": "INTEGRATED",
        "record_count": 736,
        "source_url": "https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/",
    },
    {
        "id": "noaa_ngdc_earthquakes",
        "name": "NOAA NGDC / NCEI Significant Earthquake Catalog (India)",
        "scope": "international",
        "publisher": "NOAA National Centers for Environmental Information",
        "access_method": "NCEI Hazard API v1 JSON",
        "coverage": "India (1618-present, catastrophic & damaging earthquakes)",
        "historical_period": "1618 - present",
        "spatial_resolution": "Epicenter point coordinates",
        "granularity": "Individual significant earthquake",
        "license": "U.S. Government Public Domain",
        "attribution": "National Geophysical Data Center / World Data Service (NGDC/WDS)",
        "restrictions": (
            "Historical fatalities carry estimation uncertainty prior to modern census reporting."
        ),
        "data_quality_notes": (
            "Contains real deaths, intensity/MMI, and damage orders; missing fields preserved "
            "as NULL."
        ),
        "integration_status": "INTEGRATED",
        "record_count": 102,
        "source_url": (
            "https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/earthquakes?country=INDIA"
        ),
    },
    {
        "id": "usgs_india_earthquakes",
        "name": "USGS ComCat Earthquake Catalog (India Bounding Box M>=5.0)",
        "scope": "international",
        "publisher": "U.S. Geological Survey",
        "access_method": "USGS FDSN Event Web Service GeoJSON",
        "coverage": "6°N-38°N, 68°E-98°E (1900-present, M>=5.0)",
        "historical_period": "1900 - present (latest 2,000 events)",
        "spatial_resolution": "Instrumental hypocenter point (lat/lon/depth)",
        "granularity": "Individual earthquake event",
        "license": "USGS Public Domain",
        "attribution": "U.S. Geological Survey Earthquake Hazards Program",
        "restrictions": (
            "BBox covers neighboring plate boundaries (Hindu Kush, Tibet, Myanmar, Bay of "
            "Bengal); spatial containment tags off-territory quakes transparently."
        ),
        "data_quality_notes": (
            "Deduplicated against NOAA NGDC catalog via date+proximity match with source "
            "conflict preservation."
        ),
        "integration_status": "INTEGRATED",
        "record_count": 2000,
        "source_url": "https://earthquake.usgs.gov/fdsnws/event/1/query",
    },
    {
        "id": "noaa_ngdc_tsunamis",
        "name": "NOAA NGDC / NCEI Historical Tsunami Database (India)",
        "scope": "international",
        "publisher": "NOAA National Centers for Environmental Information",
        "access_method": "NCEI Hazard API v1 JSON",
        "coverage": "India coastal and Andaman-Nicobar events (1819-present)",
        "historical_period": "1819 - present",
        "spatial_resolution": "Source epicenter & runup coordinates",
        "granularity": "Tsunami event",
        "license": "U.S. Government Public Domain",
        "attribution": "NCEI/WDS Global Historical Tsunami Database",
        "restrictions": (
            "Some historical runups have validity codes < 4; retained transparently in event "
            "source metadata."
        ),
        "data_quality_notes": (
            "Includes 1819 Kutch, 1881 Car Nicobar, 1945 Makran, and 2004 Indian Ocean "
            "tsunami records."
        ),
        "integration_status": "INTEGRATED",
        "record_count": 21,
        "source_url": (
            "https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/events?country=INDIA"
        ),
    },
    {
        "id": "noaa_ibtracs_ni",
        "name": "NOAA IBTrACS North Indian Ocean Cyclone Best Track (v04r01)",
        "scope": "international",
        "publisher": "NOAA NCEI / WMO RSMC New Delhi inputs",
        "access_method": "IBTrACS Direct CSV archive",
        "coverage": "Bay of Bengal & Arabian Sea (NI Basin, 1842-present)",
        "historical_period": "1842 - present",
        "spatial_resolution": "6-hourly storm track vertices -> LineString trajectory",
        "granularity": "Cyclone track & landfall state",
        "license": "NOAA Public Domain / CC0",
        "attribution": "Knapp et al., IBTrACS v04r01 (RSMC New Delhi / JTWC best-track inputs)",
        "restrictions": (
            "Pre-satellite (pre-1979) peak winds and tracks have higher uncertainty; only "
            "storms reaching India land or coastal 1.5° buffer (~150km) are promoted to India "
            "disaster registry while full basin stats are tracked."
        ),
        "data_quality_notes": "Grouped by SID preserving track LineString and peak wind (knots).",
        "integration_status": "INTEGRATED",
        "record_count": 1863,
        "source_url": (
            "https://www.ncei.noaa.gov/data/international-best-track-archive-for-clim"
            "ate-stewardship-ibtracs/v04r01/access/csv/ibtracs.NI.list.v04r01.csv"
        ),
    },
    {
        "id": "nasa_eonet_india",
        "name": "NASA EONET Disaster Events (India Bounding Box)",
        "scope": "international",
        "publisher": "NASA Earth Observatory Natural Event Tracker / GDACS",
        "access_method": "NASA EONET v3 REST JSON API",
        "coverage": "India bbox (Wildfires, Severe Floods, Severe Storms)",
        "historical_period": "Recent & Active events archive (200 events)",
        "spatial_resolution": "Event centroid / multi-timestamp track",
        "granularity": "Verified satellite-tracked event",
        "license": "NASA Open Data Policy",
        "attribution": "NASA EONET v3 + GDACS event links",
        "restrictions": (
            "Coverage reflects EONET thresholded significant detections rather than an "
            "exhaustive village ledger."
        ),
        "data_quality_notes": (
            "Contains 165 wildfires, 31 floods, and 4 severe storms spatially attributed to "
            "Indian States/Districts via PostGIS containment."
        ),
        "integration_status": "INTEGRATED",
        "record_count": 200,
        "source_url": "https://eonet.gsfc.nasa.gov/api/v3/events",
    },
    {
        "id": "indofloods_cwc_stations",
        "name": "INDOFLOODS CWC Gauge Station Metadata",
        "scope": "indian",
        "publisher": "INDOFLOODS / IIT Delhi & CWC Derived Dataset",
        "access_method": "CSV dataset on repository disk",
        "coverage": "214 Indian River Basins & CWC Gauge Stations across states",
        "historical_period": "1971 - 2020 station series metadata",
        "spatial_resolution": "Gauge point coordinates (EPSG:4326)",
        "granularity": "Hydrological station",
        "license": "CC BY 4.0",
        "attribution": "INDOFLOODS Dataset (derived from CWC daily stage/discharge records)",
        "restrictions": (
            "Only station metadata CSV is present on local disk; daily discharge timeseries "
            "NetCDF/CSV requires full Zenodo download."
        ),
        "data_quality_notes": (
            "Includes CWC Danger Level, Warning Level, Catchment Area, and Reliability rating."
        ),
        "integration_status": "ACQUIRED_METADATA",
        "record_count": 214,
        "source_url": "https://zenodo.org/records/14584655",
    },
    {
        "id": "datameet_mh_census",
        "name": "DataMeet Maharashtra Census Village Code Directory",
        "scope": "indian",
        "publisher": "DataMeet Community / Census of India 2011",
        "access_method": "GitHub CSV on disk",
        "coverage": "48,108 Maharashtra Census 2001/2011 villages & subdistricts",
        "historical_period": "Census 2001 & 2011",
        "spatial_resolution": "Tabular Census code hierarchy",
        "granularity": "Village / Census town code",
        "license": "ODbL / Public Domain Census identifiers",
        "attribution": "DataMeet India Census Code Crosswalk",
        "restrictions": "Tabular code mapping only; pan-India village polygons not included.",
        "data_quality_notes": (
            "Supports Chandrapur village code reconciliation without fabricating boundaries."
        ),
        "integration_status": "ACQUIRED_METADATA",
        "record_count": 48108,
        "source_url": "https://github.com/datameet/maps",
    },
    {
        "id": "chandrapur_pilot_gis",
        "name": "Chandrapur District Pilot GIS & HAND Foundation",
        "scope": "indian",
        "publisher": "SentinelAI Pilot (Copernicus DEM, HydroRIVERS, ESA WorldCover, Census)",
        "access_method": "Local PostGIS EPSG:32644 + Rust D8 HAND Engine",
        "coverage": (
            "Chandrapur District: 15 Talukas, 1,886 Villages, 6,160 HydroRIVERS segments, "
            "9,430 HAND rows"
        ),
        "historical_period": "2020-2024 baseline static terrain & administrative layers",
        "spatial_resolution": "30m Copernicus DEM / 10m WorldCover",
        "granularity": "Village / Locality + River Segment",
        "license": "ESA/Copernicus Open + Census Open",
        "attribution": "Copernicus GLO-30, WWF HydroSHEDS/HydroRIVERS, ESA WorldCover v200",
        "restrictions": (
            "Static HAND terrain is NOT a dynamic hydraulic simulation; supervised locality "
            "flood labels remain unavailable."
        ),
        "data_quality_notes": (
            "100% intact operational pilot preserved and linked to National `admin_units`."
        ),
        "integration_status": "INTEGRATED",
        "record_count": 1886,
        "source_url": (
            "https://spacedata.copernicus.eu/collections/copernicus-digital-elevation-model"
        ),
    },
    # --- Investigated Indian & International Sources (Transparently Non-Fabricated Status) ---
    {
        "id": "lgd_india",
        "name": "Local Government Directory (LGD) Official India Codes",
        "scope": "indian",
        "publisher": "Ministry of Panchayati Raj, Government of India",
        "access_method": "Web portal / scheduled directory downloads",
        "coverage": "All States, Districts, Subdistricts, Blocks, Gram Panchayats, Villages, ULBs",
        "historical_period": "Live official hierarchy",
        "spatial_resolution": "Authoritative numeric codes (non-spatial)",
        "granularity": "Village & Urban Local Body",
        "license": "Government Open Data (GODL-India)",
        "attribution": "Local Government Directory, Govt of India",
        "restrictions": (
            "Portal uses dynamic form/CAPTCHA controls for bulk scraping; bulk CSV drop "
            "supported via SentinelAI National Ingestion Pipeline."
        ),
        "data_quality_notes": (
            "Schema natively supports `lgd_code` and boundary version tracking once official "
            "bulk CSV is supplied."
        ),
        "integration_status": "CAPTCHA_BLOCKED",
        "record_count": 0,
        "source_url": "https://lgdirectory.gov.in/",
    },
    {
        "id": "census_india_2011",
        "name": "Census of India 2011 Primary Census Abstract",
        "scope": "indian",
        "publisher": "Office of the Registrar General & Census Commissioner, India",
        "access_method": "Census Digital Library CSV/XLS",
        "coverage": "All 640+ 2011 Districts & ~640,000 Villages",
        "historical_period": "2011 Census",
        "spatial_resolution": "Administrative tabular",
        "granularity": "Village / Ward",
        "license": "Government Open Data India",
        "attribution": "Census of India 2011",
        "restrictions": (
            "2021 Census delayed; 2011 codes require crosswalk to post-2011 split districts "
            "(e.g. Telangana)."
        ),
        "data_quality_notes": (
            "Chandrapur & Maharashtra codes partially present in DataMeet crosswalk; national "
            "bulk load supported via ingestion pipeline."
        ),
        "integration_status": "DISCOVERED_OPEN_PORTAL",
        "record_count": 0,
        "source_url": "https://censusindia.gov.in/",
    },
    {
        "id": "imd_gridded_obs",
        "name": "IMD Gridded Rainfall, Heatwave & Cyclone Bulletins",
        "scope": "indian",
        "publisher": "India Meteorological Department (MoES)",
        "access_method": "IMDLIB / NetCDF open grid + Mausam API",
        "coverage": "Pan-India 0.25° daily rainfall & 1.0° temperature",
        "historical_period": "1901 - present",
        "spatial_resolution": "0.25° (~25 km)",
        "granularity": "Daily grid cell / District warning",
        "license": "IMD Open Research & Disaster Management Use",
        "attribution": "India Meteorological Department, MoES",
        "restrictions": (
            "Pilot Chandrapur subset integrated in `hydromet`; national NetCDF grid "
            "acquisition queued in Phase F ML."
        ),
        "data_quality_notes": "Authoritative Indian synoptic source.",
        "integration_status": "DISCOVERED_OPEN_PORTAL",
        "record_count": 0,
        "source_url": "https://imdpune.gov.in/",
    },
    {
        "id": "cwc_india_wris_nwic",
        "name": "CWC / India-WRIS / NWIC Hydrological Portal",
        "scope": "indian",
        "publisher": "Central Water Commission & National Water Informatics Centre",
        "access_method": "Web GIS Portal / Authenticated Partner API",
        "coverage": "India River Basins, Flood Forecasting Stations & Reservoirs",
        "historical_period": "Real-time & archival",
        "spatial_resolution": "Point gauge stations",
        "granularity": "Hourly/Daily gauge stage & inflow",
        "license": "Govt of India Restricted / Agency Sharing",
        "attribution": "Central Water Commission / India-WRIS / NWIC",
        "restrictions": (
            "Live telemetry and bulk station APIs require inter-agency government credentials."
        ),
        "data_quality_notes": (
            "INDOFLOODS historical open station metadata acts as validated baseline until "
            "NWIC key provisioning."
        ),
        "integration_status": "GATED_AUTH_REQUIRED",
        "record_count": 0,
        "source_url": "https://indiawris.gov.in/wris/",
    },
    {
        "id": "ndma_ndmis",
        "name": "NDMA Situation Reports & NDMIS Damage Ledger",
        "scope": "indian",
        "publisher": "National Disaster Management Authority / MHA Disaster Management Division",
        "access_method": "MHA NDMIS Portal & Daily Situation PDFs",
        "coverage": "Pan-India State/District Monsoon & Disaster Damages",
        "historical_period": "Daily monsoon sitreps + NDMIS archive",
        "spatial_resolution": "District / State narrative",
        "granularity": "Disaster event sitrep",
        "license": "Government Public Bulletins / Official Portal",
        "attribution": "NDMA & MHA Disaster Management Division",
        "restrictions": (
            "NDMIS requires state/district government login; MHA daily sitreps are "
            "unstructured PDFs needing human review."
        ),
        "data_quality_notes": (
            "Manual/semi-structured ingestion supported through SentinelAI Evidence Review "
            "workflow."
        ),
        "integration_status": "GATED_AUTH_REQUIRED",
        "record_count": 0,
        "source_url": "https://ndmis.mha.gov.in/",
    },
    {
        "id": "gsi_bhukosh",
        "name": "Geological Survey of India (Bhukosh Landslide & Seismic)",
        "scope": "indian",
        "publisher": "Geological Survey of India, Ministry of Mines",
        "access_method": "Bhukosh Spatial Portal (Login/Session)",
        "coverage": "National Landslide Susceptibility Mapping (1:50k) & Historical Landslides",
        "historical_period": "Archival - present",
        "spatial_resolution": "1:50,000 vector polygons & point events",
        "granularity": "Slope polygon / Landslide point",
        "license": "GSI Open Registration Terms",
        "attribution": "Geological Survey of India",
        "restrictions": "Shapefile downloads require registered Bhukosh portal login.",
        "data_quality_notes": (
            "Authoritative national landslide susceptibility & "
            "macroseismic reference."
        ),
        "integration_status": "GATED_AUTH_REQUIRED",
        "record_count": 0,
        "source_url": "https://bhukosh.gsi.gov.in/",
    },
    {
        "id": "fsi_forest_fire",
        "name": "Forest Survey of India (FSI FAST 3.0 Fire Alerts)",
        "scope": "indian",
        "publisher": "Forest Survey of India, MoEFCC",
        "access_method": "FSI Geoportal / SNPP-VIIRS SMS & Web Map",
        "coverage": "Indian Forest Divisions & Beats",
        "historical_period": "2017 - present near-real-time",
        "spatial_resolution": "375m VIIRS / 1km MODIS",
        "granularity": "Forest beat fire point",
        "license": "MoEFCC Public Advisories",
        "attribution": "Forest Survey of India",
        "restrictions": (
            "Bulk forest-beat fire CSV export requires forest-department/registered portal "
            "access; NASA EONET wildfire clusters integrated as open complement."
        ),
        "data_quality_notes": "Complementary NASA EONET wildfire detections integrated.",
        "integration_status": "DISCOVERED_OPEN_PORTAL",
        "record_count": 0,
        "source_url": "https://fsigeoportal.gov.in/",
    },
    {
        "id": "incois_warnings",
        "name": "INCOIS Tsunami, Storm Surge & High Wave Warnings",
        "scope": "indian",
        "publisher": "Indian National Centre for Ocean Information Services (MoES)",
        "access_method": "CAP XML / Web Bulletins",
        "coverage": "Indian Coastline & Andaman-Nicobar / Lakshadweep",
        "historical_period": "Real-time early warning",
        "spatial_resolution": "Coastal zone polygons",
        "granularity": "Coastal district bulletin",
        "license": "MoES Open Public Warning",
        "attribution": "ESSO-INCOIS, Hyderabad",
        "restrictions": (
            "Live CAP polling intentionally omitted in static sandbox; NOAA NGDC historical "
            "India tsunamis integrated."
        ),
        "data_quality_notes": "Authoritative Indian Ocean warning agency.",
        "integration_status": "DISCOVERED_OPEN_PORTAL",
        "record_count": 0,
        "source_url": "https://incois.gov.in/",
    },
    {
        "id": "nrsc_isro_bhuvan",
        "name": "NRSC / ISRO Bhuvan Flood Inundation & Thematic Maps",
        "scope": "indian",
        "publisher": "National Remote Sensing Centre, ISRO",
        "access_method": "Bhuvan OGC WMS / Authenticated Archive Download",
        "coverage": "India Major Flooded States (Assam, Bihar, UP, Odisha, AP, Kerala, MH)",
        "historical_period": "Satellite flood Atlas & Near-Real-Time",
        "spatial_resolution": "10m-56m Sentinel-1 / RISAT / AWiFS",
        "granularity": "Observed flood inundation polygon",
        "license": "ISRO / NRSC Non-Commercial Terms",
        "attribution": "NRSC / ISRO Bhuvan Disaster Services",
        "restrictions": "Vector flood mask shapefile downloads require NRSC Bhuvan registration.",
        "data_quality_notes": (
            "Primary target for Phase B/F national supervised flood-extent label acquisition."
        ),
        "integration_status": "GATED_AUTH_REQUIRED",
        "record_count": 0,
        "source_url": "https://bhuvan-app1.nrsc.gov.in/disaster/disaster.php",
    },
    {
        "id": "sdma_ddma_records",
        "name": "State & District Disaster Management Authority (SDMA/DDMA) Records",
        "scope": "indian",
        "publisher": "28 SDMAs & District Collectors",
        "access_method": "Official CSV / GeoJSON / Sitrep Portal Upload",
        "coverage": "State & District verified impacts, shelters & damages",
        "historical_period": "Event-specific",
        "spatial_resolution": "District / Taluka / Village",
        "granularity": "Official damage & shelter roster",
        "license": "Government Official Records",
        "attribution": "Respective SDMA / DDMA",
        "restrictions": (
            "Heterogeneous formats across states; handled via SentinelAI Human-Reviewed "
            "Staging Import Pipeline."
        ),
        "data_quality_notes": (
            "Strict epistemic guard prevents unreviewed claims "
            "entering verified ledger."
        ),
        "integration_status": "MANUAL_EXPORT_REQUIRED",
        "record_count": 0,
        "source_url": "https://ndma.gov.in/about-us/sdma",
    },
    {
        "id": "emdat_cred",
        "name": "EM-DAT International Disaster Database (India Subset)",
        "scope": "international",
        "publisher": "CRED, UCLouvain",
        "access_method": "Authenticated Portal Export (XLSX/CSV)",
        "coverage": "India mass-impact disasters (>=10 deaths or >=100 affected or declaration)",
        "historical_period": "1900 - present",
        "spatial_resolution": "GAUL State/District lists",
        "granularity": "Macro catastrophe event",
        "license": "CRED Free for Academic / Non-Commercial Use (Registration Required)",
        "attribution": "EM-DAT, CRED / UCLouvain, Brussels, Belgium",
        "restrictions": (
            "Requires user login on public.emdat.be; SentinelAI Ingestion Pipeline supports "
            "direct EM-DAT CSV/GeoJSON upload without bypassing auth."
        ),
        "data_quality_notes": (
            "Rich deaths, injured, homeless, and economic loss figures once exported by "
            "authorized researcher."
        ),
        "integration_status": "MANUAL_EXPORT_REQUIRED",
        "record_count": 0,
        "source_url": "https://public.emdat.be/",
    },
    {
        "id": "nasa_firms_active_fire",
        "name": "NASA FIRMS VIIRS / MODIS Active Fire Products",
        "scope": "international",
        "publisher": "NASA LANCE / Earthdata",
        "access_method": "REST API (requires MAP_KEY) & Country CSV",
        "coverage": "All India thermal anomalies",
        "historical_period": "2000 (MODIS) / 2012 (VIIRS) - present",
        "spatial_resolution": "375m (VIIRS) / 1km (MODIS)",
        "granularity": "Thermal hotspot detection",
        "license": "NASA Open Data",
        "attribution": "NASA FIRMS",
        "restrictions": "API queries require free MAP_KEY secret (not bundled in repository).",
        "data_quality_notes": (
            "Integrates seamlessly when `FIRMS_MAP_KEY` environment secret is provisioned."
        ),
        "integration_status": "GATED_AUTH_REQUIRED",
        "record_count": 0,
        "source_url": "https://firms.modaps.eosdis.nasa.gov/",
    },
    {
        "id": "copernicus_ems_gfm",
        "name": "Copernicus Emergency Management Service & Global Flood Monitoring",
        "scope": "international",
        "publisher": "European Commission / JRC",
        "access_method": "EMS Rapid Mapping API / GFM WMS & GeoJSON",
        "coverage": "Major activated events & 20m Sentinel-1 automated flood monitoring",
        "historical_period": "2021 - present (GFM)",
        "spatial_resolution": "20m Sentinel-1",
        "granularity": "Flood delineation vector / raster",
        "license": "Copernicus Free & Open",
        "attribution": "European Union, Copernicus Emergency Management Service",
        "restrictions": (
            "Sentinel-1 revisit 6-12 days may miss peak flash floods; queued for SAR validation."
        ),
        "data_quality_notes": "Candidate physical ground-truth validation layer alongside NRSC.",
        "integration_status": "DISCOVERED_OPEN_PORTAL",
        "record_count": 0,
        "source_url": "https://emergency.copernicus.eu/",
    },
    {
        "id": "gpm_imerg_precipitation",
        "name": "NASA GPM IMERG Half-Hourly Precipitation",
        "scope": "international",
        "publisher": "NASA GES DISC / JAXA",
        "access_method": "OPeNDAP / Earthdata Login",
        "coverage": "All India 0.1° x 0.1° (30-min)",
        "historical_period": "2000 - present",
        "spatial_resolution": "0.1° (~10 km)",
        "granularity": "30-min / 24h / 72h rainfall accumulation",
        "license": "NASA Open Data (Earthdata login required)",
        "attribution": "Huffman et al., NASA GPM IMERG V07",
        "restrictions": "Requires NASA Earthdata bearer credentials.",
        "data_quality_notes": (
            "Critical dynamic rainfall driver for national flash-flood & landslide early warning."
        ),
        "integration_status": "GATED_AUTH_REQUIRED",
        "record_count": 0,
        "source_url": "https://gpm.nasa.gov/data/imerg",
    },
    {
        "id": "global_flood_database",
        "name": "DFO / Cloud to Street Global Flood Database",
        "scope": "international",
        "publisher": "Dartmouth Flood Observatory & Cloud to Street",
        "access_method": "Earth Engine / Zenodo GeoTIFF catalog",
        "coverage": (
            "913 major flood events globally (significant Indian river basin floods 2000-2018)"
        ),
        "historical_period": "2000 - 2018",
        "spatial_resolution": "250m MODIS observed inundation",
        "granularity": "Event maximum observed extent",
        "license": "CC BY 4.0",
        "attribution": "Tellman et al., Nature 2021 / DFO",
        "restrictions": (
            "MODIS 250m misses narrow tributary floods and heavy "
            "cloud-obscured peaks."
        ),
        "data_quality_notes": (
            "High-value historical flood validation polygons for India's Ganga, Brahmaputra, "
            "Godavari, and Mahanadi basins."
        ),
        "integration_status": "DISCOVERED_OPEN_PORTAL",
        "record_count": 0,
        "source_url": "https://global-flood-database.cloudtostreet.ai/",
    },
]

HAZARD_MODEL_SEEDS: list[dict[str, Any]] = [
    {
        "id": "flood_impact",
        "hazard_category": "hydrological",
        "display_name": "Flood Impact Prediction (National -> Chandrapur Pilot)",
        "readiness_state": "BLOCKED_MISSING_LABELS",
        "modeling_approach": (
            "Event-specific spatial-temporal LightGBM / Calibrated Logistic & Random Forest "
            "estimating locality impact probability (Phase B pipeline implemented in repo)."
        ),
        "required_inputs": [
            "IMD 24h/48h/72h antecedent rainfall",
            "CWC/INDOFLOODS river stage & rate of rise",
            "Rust D8 HAND elevation & HydroRIVERS distance",
            "Verified locality-level flood affected/unaffected ground-truth labels",
        ],
        "available_inputs": [
            "Chandrapur 1,886 localities, 9,430 HAND features, 6,160 river segments",
            "INDOFLOODS 214 national gauge metadata",
            "31 NASA EONET national macro flood records",
        ],
        "missing_blockers": [
            (
                "Verified locality-level positive & confirmed-unaffected flood labels for "
                "Chandrapur and national river basins"
            ),
            (
                "Live/historical daily CWC station stage time-series ingestion (NWIC/INDOFLOODS "
                "NetCDF)"
            ),
        ],
        "validation_strategy": (
            "Spatial block holdout + temporal leave-one-flood-event-out CV + Brier "
            "calibration (PR-AUC prioritized)."
        ),
        "metrics_json": None,
        "limitations": (
            "Training is explicitly blocked rather than fitted on synthetic or river- "
            "proximity pseudo-labels."
        ),
    },
    {
        "id": "earthquake_shaking",
        "hazard_category": "geological",
        "display_name": "Seismic Shaking & Structural Exposure Assessment",
        "readiness_state": "DATA_AVAILABLE_MODEL_UNBUILT",
        "modeling_approach": (
            "Ground Motion Prediction Equation (GMPE) intensity attenuation coupled with BIS "
            "IS 1893 zones and Census building typology."
        ),
        "required_inputs": [
            "Seismic hypocenter & magnitude",
            "Fault plane geometry",
            "Vs30 site amplification raster",
            "Building taxonomy",
        ],
        "available_inputs": ["102 NOAA NGDC + 2,000 USGS M>=5.0 earthquakes in EPSG:4326"],
        "missing_blockers": [
            "National Vs30 shear-wave velocity grid",
            "District building-material vulnerability curves",
        ],
        "validation_strategy": (
            "Hindcast macroseismic MMI against USGS ShakeMap & NGDC documented damage intensities."
        ),
        "metrics_json": None,
        "limitations": (
            "Deterministic ShakeMap scenarios cannot predict earthquake occurrence times; "
            "useful solely for post-event impact estimation."
        ),
    },
    {
        "id": "landslide_susceptibility",
        "hazard_category": "geological",
        "subtype_focus": "landslide",
        "display_name": "Rainfall-Triggered Landslide Susceptibility & Thresholding",
        "readiness_state": "BLOCKED_MISSING_DATA",
        "modeling_approach": (
            "Dynamic antecedent-rainfall I-D thresholds overlaid on static slope/lithology "
            "susceptibility."
        ),
        "required_inputs": [
            "GSI Bhukosh landslide polygon inventory",
            "30m DEM slope/curvature/aspect",
            "Soil & lithology",
            "Hourly rainfall",
        ],
        "available_inputs": ["36 ADM1 + 736 ADM2 administrative polygons"],
        "missing_blockers": [
            "Authenticated GSI Bhukosh landslide inventory download",
            "National Copernicus 30m slope mosaic in PostGIS",
        ],
        "validation_strategy": (
            "Catchment-level temporal split over monsoon seasons across Western Ghats and Himalaya."
        ),
        "metrics_json": None,
        "limitations": (
            "Requires verified non-landslide background sampling to prevent false alarm inflation."
        ),
    },
    {
        "id": "cyclone_track_wind",
        "hazard_category": "meteorological",
        "display_name": "Cyclone Wind-Field & Coastal Surge Exposure",
        "readiness_state": "DATA_AVAILABLE_MODEL_UNBUILT",
        "modeling_approach": (
            "Holland parametric wind vortex + district distance-decay impact model anchored "
            "on IBTrACS & IMD cones."
        ),
        "required_inputs": [
            "IBTrACS / IMD storm track & RMW",
            "District housing & power-grid vulnerability",
            "Coastal surge DEM",
        ],
        "available_inputs": [
            "NOAA IBTrACS North Indian Ocean historical storm trajectories in PostGIS",
        ],
        "missing_blockers": [
            "IMD operational forecast track feed adapter",
            "District kutcha/pucca housing fragility dataset",
        ],
        "validation_strategy": (
            "Leave-one-cyclone-out hindcast against Odisha/AP/Gujarat "
            "documented damages."
        ),
        "metrics_json": None,
        "limitations": (
            "Historical pre-1979 IBTrACS records have incomplete radius-of-max-wind metadata."
        ),
    },
    {
        "id": "tsunami_inundation",
        "hazard_category": "coastal_marine",
        "display_name": "Tsunami Coastal Runup & Evacuation Zone Estimator",
        "readiness_state": "DATA_AVAILABLE_MODEL_UNBUILT",
        "modeling_approach": (
            "Pre-computed shallow-water fault scenarios matched to INCOIS bulletins + low- "
            "elevation coastal DEM exposure."
        ),
        "required_inputs": [
            "Bathymetry (GEBCO)",
            "Coastal <15m DEM",
            "INCOIS real-time warning zones",
        ],
        "available_inputs": ["21 NOAA NGDC India tsunami event records + coastal ADM2 districts"],
        "missing_blockers": [
            "Sub-meter coastal topobathy DEM",
            "Verified coastal shelter elevation verification",
        ],
        "validation_strategy": (
            "2004 Indian Ocean runup comparison against NIOT/INCOIS field survey transects."
        ),
        "metrics_json": None,
        "limitations": "Never overrides INCOIS official Tsunami Early Warning Centre advisories.",
    },
    {
        "id": "wildfire_spread",
        "hazard_category": "wildfire",
        "display_name": "Forest Fire Ignition & Spread Danger Index",
        "readiness_state": "DATA_AVAILABLE_MODEL_UNBUILT",
        "modeling_approach": (
            "Canadian Fire Weather Index (FWI) + fuel-type susceptibility calibrated against "
            "VIIRS active fire detections."
        ),
        "required_inputs": [
            "NASA FIRMS / FSI active fire points",
            "ERA5/IMD relative humidity & wind",
            "ESA WorldCover forest fuel mask",
        ],
        "available_inputs": ["165 NASA EONET India large wildfire records"],
        "missing_blockers": [
            "NASA FIRMS MAP_KEY / FSI fire-point historical series",
            "National live weather fuel moisture grids",
        ],
        "validation_strategy": (
            "Temporal seasonal validation across Uttarakhand, Central India, and Northeast "
            "forest divisions."
        ),
        "metrics_json": None,
        "limitations": (
            "Small agricultural residue burns must be filtered out from crown forest fire models."
        ),
    },
    {
        "id": "drought_index",
        "hazard_category": "agricultural_climatic",
        "display_name": "Agricultural & Meteorological Drought Severity Monitor",
        "readiness_state": "BLOCKED_MISSING_DATA",
        "modeling_approach": (
            "Multi-timescale SPI/SPEI combined with MODIS/ISRO VCI vegetation anomaly index "
            "at district level."
        ),
        "required_inputs": [
            "IMD gridded rainfall",
            "MODIS/Sentinel NDVI anomalies",
            "CWC reservoir storage",
        ],
        "available_inputs": ["736 ADM2 District polygons ready for zonal statistics"],
        "missing_blockers": [
            "IMD 0.25\u00b0 gridded NetCDF historical archive",
            "Satellite NDVI/VCI zonal timeseries",
        ],
        "validation_strategy": (
            "Alignment against official State Drought Declarations (Ministry of Agriculture "
            "Manual 2020 thresholds)."
        ),
        "metrics_json": None,
        "limitations": (
            "Drought declaration involves socio-hydrological thresholds beyond rainfall "
            "deficit alone."
        ),
    },
    {
        "id": "heatwave_hazard",
        "hazard_category": "meteorological",
        "display_name": "Heatwave & Wet-Bulb Thermal Stress Estimator",
        "readiness_state": "BLOCKED_MISSING_DATA",
        "modeling_approach": (
            "IMD district maximum-temperature exceedance + humidity heat-index exposure "
            "weighting elderly/outdoor labour."
        ),
        "required_inputs": [
            "IMD daily Tmax + relative humidity",
            "MODIS Land Surface Temperature",
            "Urban ward demographic vulnerability",
        ],
        "available_inputs": ["District & urban hierarchy schema"],
        "missing_blockers": ["IMD 1.0° / station daily temperature & humidity feeds"],
        "validation_strategy": (
            "Station exceedance recall against IMD Heatwave Bulletins and municipal heat- "
            "action triggers."
        ),
        "metrics_json": None,
        "limitations": (
            "Urban microclimate pockets can exceed synoptic station temperatures by 3-5°C."
        ),
    },
    {
        "id": "cryospheric_glof_avalanche",
        "hazard_category": "cryospheric",
        "display_name": "Himalayan Cryospheric (GLOF & Avalanche) Hazard Readiness",
        "readiness_state": "BLOCKED_MISSING_DATA",
        "modeling_approach": (
            "Glacial lake moraine vulnerability ranking + downstream routing combined with "
            "DGRE snowpack stability indicators."
        ),
        "required_inputs": [
            "NRSC Glacial Lake Inventory",
            "High-res DEM downstream valley profile",
            "DGRE avalanche advisories",
        ],
        "available_inputs": [
            "Himalayan State & District boundaries (J&K, Ladakh, HP, UK, SK, AR)",
        ],
        "missing_blockers": [
            "Glacial lake bathymetry/growth polygons",
            "DGRE snowpack & high-altitude AWS telemetry",
        ],
        "validation_strategy": (
            "Hindcast downstream arrival time against documented Himalayan GLOF/rock-ice events."
        ),
        "metrics_json": None,
        "limitations": "Mountain valleys remain severely telemetry-sparse above 4,000m.",
    },
    {
        "id": "lightning_convective",
        "hazard_category": "meteorological",
        "display_name": "Convective Lightning Nowcast & Vulnerability Overlay",
        "readiness_state": "BLOCKED_MISSING_DATA",
        "modeling_approach": (
            "0-3 hour storm-cell advection overlay mapped against open rural labour exposure."
        ),
        "required_inputs": ["IITM Damini / INSAT lightning feeds", "Doppler C-band radar mosaic"],
        "available_inputs": ["National district taxonomy"],
        "missing_blockers": ["Real-time IITM/IMD lightning flash stream API access"],
        "validation_strategy": (
            "False-alarm-ratio vs probability-of-detection on 30-min "
            "district polygons."
        ),
        "metrics_json": None,
        "limitations": (
            "Cannot predict individual strike coordinates; district/block probabilistic "
            "nowcast only."
        ),
    },
]

DIGITAL_TWIN_LAYER_SEEDS: list[dict[str, Any]] = [
    {
        "id": "dt_nat_admin_hierarchy",
        "layer_group": "terrain_hydrology",
        "title": "India Administrative Hierarchy (Nation, 36 States/UTs, 736 Districts)",
        "hazard_scope": "all_hazards",
        "source": "geoBoundaries v6 + Chandrapur Pilot Census/Taluka/Village",
        "resolution": "Vector EPSG:4326 (plus Chandrapur 1,886 villages EPSG:32644)",
        "reference_date": "2024-2026",
        "processing_method": (
            "PostGIS normalized `admin_units` + ST_AsMVT vector tiles & simplified viewport "
            "GeoJSON."
        ),
        "coverage": "All India (State/District) + Chandrapur full 5-tier pilot",
        "limitations": (
            "Subdistricts and villages outside Chandrapur District require bulk LGD/Census "
            "GIS supply."
        ),
        "readiness": "READY",
        "is_live_simulation": False,
    },
    {
        "id": "dt_chandrapur_hand",
        "layer_group": "terrain_hydrology",
        "title": "Chandrapur Static D8 HAND Terrain & River Network",
        "hazard_scope": "hydrological",
        "source": "Copernicus GLO-30 DEM + HydroRIVERS + Rust PyO3 Engine",
        "resolution": "30m DEM aggregated per locality (9,430 HAND threshold features)",
        "reference_date": "2020-2024 static",
        "processing_method": (
            "Rust D8 drainage flow-accumulation & Height Above Nearest Drainage computation."
        ),
        "coverage": "Chandrapur District Pilot (1,886 localities, 6,160 river reaches)",
        "limitations": (
            "Static terrain susceptibility indicator ONLY; not a dynamic momentum-conserving "
            "hydraulic flood simulation."
        ),
        "readiness": "PILOT_READY",
        "is_live_simulation": False,
    },
    {
        "id": "dt_cwc_gauges",
        "layer_group": "terrain_hydrology",
        "title": "INDOFLOODS CWC National Hydrological Gauge Metadata",
        "hazard_scope": "hydrological",
        "source": "INDOFLOODS / CWC Derived Metadata",
        "resolution": "214 river gauge station coordinates",
        "reference_date": "1971-2020 metadata",
        "processing_method": "Registered in catalog with Danger/Warning thresholds.",
        "coverage": (
            "Major Indian River Basins (Cauvery, Godavari, Krishna, Ganga, Brahmaputra, Mahanadi)"
        ),
        "limitations": "Live water-level telemetry requires NWIC API integration.",
        "readiness": "METADATA_ONLY",
        "is_live_simulation": False,
    },
    {
        "id": "dt_eq_historical",
        "layer_group": "hazard_footprints",
        "title": "Historical Earthquake Epicenters & Significant Shaking Catalog",
        "hazard_scope": "geological",
        "source": "NOAA NGDC (India 1618-present) + USGS ComCat M>=5.0",
        "resolution": "Point epicenters + magnitude/MMI attributes (EPSG:4326)",
        "reference_date": "1618-2026",
        "processing_method": (
            "Cross-source spatio-temporal deduplication retaining "
            "multi-source evidence."
        ),
        "coverage": "India + Himalayan/Andaman seismic belt",
        "limitations": "Pre-1960 epicenters carry manual location approximation.",
        "readiness": "READY",
        "is_live_simulation": False,
    },
    {
        "id": "dt_cyclone_tracks",
        "layer_group": "hazard_footprints",
        "title": "North Indian Ocean Cyclone Historical Tracks & Landfall Corridors",
        "hazard_scope": "meteorological",
        "source": "NOAA IBTrACS v04r01 (RSMC New Delhi inputs)",
        "resolution": "6-hourly LineString trajectories + peak wind/pressure",
        "reference_date": "1842-present",
        "processing_method": (
            "Filtered to storms intersecting India or coastal 1.5° buffer with SID grouping."
        ),
        "coverage": "Bay of Bengal, Arabian Sea & Indian Littoral States",
        "limitations": "Track trajectories show storm centers rather than full wind-field swath.",
        "readiness": "READY",
        "is_live_simulation": False,
    },
    {
        "id": "dt_tsunami_events",
        "layer_group": "hazard_footprints",
        "title": "Historical Tsunami Events & Coastal Impact Records",
        "hazard_scope": "coastal_marine",
        "source": "NOAA NGDC Global Historical Tsunami Database",
        "resolution": "Event coordinates & runup records",
        "reference_date": "1819-present",
        "processing_method": (
            "Normalized with null-preserving casualty & housing "
            "destruction tallies."
        ),
        "coverage": "Andaman-Nicobar, East Coast, Gujarat",
        "limitations": "Inundation limit polygons require coastal sub-meter bathymetry.",
        "readiness": "READY",
        "is_live_simulation": False,
    },
    {
        "id": "dt_eonet_multi_events",
        "layer_group": "hazard_footprints",
        "title": "NASA EONET Satellite-Tracked Floods, Wildfires & Storms",
        "hazard_scope": "wildfire",
        "source": "NASA EONET v3 / GDACS",
        "resolution": "Event coordinate geometry + burned area where supplied",
        "reference_date": "Recent archive (200 events)",
        "processing_method": (
            "Spatially attributed against Indian States & Districts via PostGIS ST_Contains."
        ),
        "coverage": "All India bounding box",
        "limitations": (
            "Captures major satellite-flagged emergencies rather than "
            "small local fires."
        ),
        "readiness": "READY",
        "is_live_simulation": False,
    },
    {
        "id": "dt_landslide_susceptibility",
        "layer_group": "hazard_footprints",
        "title": "National Landslide & Slope Instability Zones",
        "hazard_scope": "geological",
        "source": "Pending GSI Bhukosh NLSM integration",
        "resolution": "1:50,000 slope polygons (target)",
        "reference_date": "Unavailable",
        "processing_method": "Requires authenticated GSI Bhukosh portal import.",
        "coverage": "Western Ghats, Himalaya, Northeast",
        "limitations": "Blocked pending authenticated GSI export.",
        "readiness": "DATA_BLOCKED",
        "is_live_simulation": False,
    },
    {
        "id": "dt_flood_sim_national",
        "layer_group": "hazard_footprints",
        "title": "2D Dynamic Hydrodynamic Flood Simulation",
        "hazard_scope": "hydrological",
        "source": "Unimplemented (Phase F hydraulic validation roadmap)",
        "resolution": "10-30m hydrodynamic grid (target)",
        "reference_date": "Not validated",
        "processing_method": (
            "Not fabricated; must use shallow-water equations + calibrated channel roughness."
        ),
        "coverage": "None currently validated",
        "limitations": (
            "Explicitly marked unavailable so static HAND is never misrepresented as "
            "hydraulic depth simulation."
        ),
        "readiness": "UNAVAILABLE_NOT_SIMULATED",
        "is_live_simulation": False,
    },
    {
        "id": "dt_exposure_chandrapur_pop",
        "layer_group": "exposure_population",
        "title": "Chandrapur Village Population & Land-Cover Exposure",
        "hazard_scope": "all_hazards",
        "source": "Census of India 2011 + ESA WorldCover 10m",
        "resolution": "Village polygon (1,886 localities)",
        "reference_date": "2011 / 2021",
        "processing_method": (
            "Zonal fractions of built-up, cropland, forest, and water stored in "
            "`locality_features`."
        ),
        "coverage": "Chandrapur District Pilot",
        "limitations": "Population reflects 2011 Census until updated Census release.",
        "readiness": "PILOT_READY",
        "is_live_simulation": False,
    },
    {
        "id": "dt_exposure_national_pop",
        "layer_group": "exposure_population",
        "title": "WorldPop / Census Pan-India Gridded Population Exposure",
        "hazard_scope": "all_hazards",
        "source": "Pending Census PCA & WorldPop 100m India ingestion",
        "resolution": "100m raster / Village PCA",
        "reference_date": "2011 / 2020",
        "processing_method": (
            "Raster zonal intersection pipeline planned post-national-ingestion milestone."
        ),
        "coverage": "Pan-India target",
        "limitations": "National population raster not yet ingested into PostGIS.",
        "readiness": "DATA_BLOCKED",
        "is_live_simulation": False,
    },
    {
        "id": "dt_infra_shelters",
        "layer_group": "infrastructure_operations",
        "title": "Verified Emergency Shelters & Capacity Registry",
        "hazard_scope": "all_hazards",
        "source": "SentinelAI Phase D/D.1 Operational Database",
        "resolution": "Point coordinates (validated against admin bounds)",
        "reference_date": "Live operational DB",
        "processing_method": (
            "Strict staging + verification gate; never marks "
            "unverified shelters safe."
        ),
        "coverage": "District operations database (Chandrapur & expandable)",
        "limitations": "Real DDMA Chandrapur shelter roster awaits official municipal CSV import.",
        "readiness": "SCHEMA_READY_EMPTY_REAL",
        "is_live_simulation": False,
    },
    {
        "id": "dt_infra_closures",
        "layer_group": "infrastructure_operations",
        "title": "Verified Road Closures & Obstruction Registry",
        "hazard_scope": "all_hazards",
        "source": "SentinelAI Phase D/D.1 Road Closure Workflow",
        "resolution": "LineString / Point geometry",
        "reference_date": "Live operational DB",
        "processing_method": (
            "Officer-verified closure tracking without asserting unmonitored roads are safe."
        ),
        "coverage": "Operational DB",
        "limitations": "Absence of a closure record never implies a road is safe for evacuation.",
        "readiness": "SCHEMA_READY_EMPTY_REAL",
        "is_live_simulation": False,
    },
]
