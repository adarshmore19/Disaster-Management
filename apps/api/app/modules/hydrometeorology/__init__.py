"""Synchronous hydrometeorology ingestion adapters and run-tracking helpers."""

from __future__ import annotations

from app.modules.hydrometeorology.ingest_gpm_imerg import (
    get_gpm_product_info,
    ingest_gpm_imerg,
)
from app.modules.hydrometeorology.ingest_hydrology import (
    ParsedGaugeBatch,
    StationLookupEntry,
    ingest_cwc_gauge_data,
    ingest_indofloods_events,
    parse_cwc_gauge_csv,
    parse_indofloods_events_csv,
)
from app.modules.hydrometeorology.ingest_rainfall import (
    aggregate_gridded_rainfall_to_localities,
    build_locality_gdf,
    complete_ingestion_run,
    create_ingestion_run,
    get_ingestion_summary,
    ingest_imd_rainfall,
)
from app.modules.hydrometeorology.ingest_satellite import (
    footprint_to_32644_multipolygon,
    footprint_to_wkb_element,
    get_scene_catalog,
    ingest_sentinel1_metadata,
    normalize_sentinel1_scenes,
    update_scene_processing_status,
)

__all__ = [
    "ParsedGaugeBatch",
    "StationLookupEntry",
    "aggregate_gridded_rainfall_to_localities",
    "build_locality_gdf",
    "complete_ingestion_run",
    "create_ingestion_run",
    "footprint_to_32644_multipolygon",
    "footprint_to_wkb_element",
    "get_gpm_product_info",
    "get_ingestion_summary",
    "get_scene_catalog",
    "ingest_cwc_gauge_data",
    "ingest_gpm_imerg",
    "ingest_imd_rainfall",
    "ingest_indofloods_events",
    "ingest_sentinel1_metadata",
    "normalize_sentinel1_scenes",
    "parse_cwc_gauge_csv",
    "parse_indofloods_events_csv",
    "update_scene_processing_status",
]
