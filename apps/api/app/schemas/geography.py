"""Pydantic schemas for GIS services, GeoJSON FeatureCollections, and provenance."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class PaginationMeta(BaseModel):
    """Pagination envelope for spatial and tabular queries."""

    total: int
    limit: int
    offset: int


class DataSourceSummary(BaseModel):
    """Public metadata for an imported DataSource record."""

    id: uuid.UUID
    provider: str
    dataset_name: str
    source_url: str
    downloaded_at: datetime
    retrieval_method: str
    license: str
    source_crs: str | None
    target_crs: str | None
    dataset_version: str | None
    file_checksum: str
    geographic_coverage: str
    temporal_coverage: str | None
    validation_status: str
    record_count: int | None


class GeoJsonFeature(BaseModel):
    """RFC 7946 GeoJSON Feature."""

    type: Literal["Feature"] = "Feature"
    id: int | str
    geometry: dict[str, Any] | None
    properties: dict[str, Any]


class GeoJsonFeatureCollectionResponse(BaseModel):
    """Paginated GeoJSON FeatureCollection with CRS and provenance metadata."""

    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[GeoJsonFeature]
    pagination: PaginationMeta
    metadata: dict[str, Any] = Field(default_factory=dict)


class DistrictDetailResponse(BaseModel):
    """Detailed district response including summary counts and GeoJSON boundary."""

    id: int
    name: str
    state_name: str
    census_2011_code: str | None
    lgd_code: str | None
    area_sq_km: float
    taluka_count: int
    locality_count: int
    source: DataSourceSummary
    geometry: dict[str, Any]


class LocalityFeatureItem(BaseModel):
    """Versioned terrain, hydrological proximity, or land-cover feature with provenance."""

    feature_name: str
    feature_value: float
    unit: str
    source_dataset: str
    source_id: uuid.UUID | None
    processing_timestamp: datetime
    processing_version: str
    validity_status: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class LgdDecisionSummary(BaseModel):
    """Per-locality LGD reconciliation candidate and operator review decision."""

    id: int
    run_id: uuid.UUID
    locality_id: int
    locality_name: str
    sub_district_name: str | None
    census_2011_code: str | None
    assigned_lgd_code: str | None
    match_category: str
    candidate_lgd_code: str | None
    candidate_village_name: str | None
    candidate_sub_district: str | None
    matching_rule: str
    decision_status: str
    decided_by: str | None
    decided_at: datetime | None
    decision_note: str | None


class LgdDecisionListResponse(BaseModel):
    """Paginated operator review queue of LGD reconciliation decisions."""

    items: list[LgdDecisionSummary]
    pagination: PaginationMeta


class LgdReconciliationSummaryResponse(BaseModel):
    """Authoritative administrative reconciliation summary across Chandrapur localities."""

    latest_run_id: str | None
    lgd_reference_status: str
    lgd_file_name: str | None
    lgd_file_checksum: str | None
    last_run_at: str | None
    total_locality_polygons: int
    unnamed_polygons_count: int
    confirmed_lgd_count: int
    unreconciled_count: int
    duplicate_census_code_count: int
    duplicate_name_in_taluka_count: int
    exact_matches: int
    probable_matches: int
    ambiguous_matches: int
    unmatched_localities: int
    unmatched_lgd: int
    pending_review_count: int
    confirmed_decisions_count: int
    rejected_decisions_count: int


class LgdDecisionActionRequest(BaseModel):
    """Manual operator confirmation or rejection of an LGD match without merging."""

    action: Literal["confirm", "reject"]
    decided_by: str = Field(min_length=2, max_length=128)
    lgd_code: str | None = Field(default=None, max_length=32)
    note: str | None = Field(default=None, max_length=500)


class LgdCsvImportRequest(BaseModel):
    """Operator-supplied official LGD CSV payload for validation and matching."""

    file_name: str = Field(default="lgd_chandrapur_villages.csv", max_length=200)
    csv_content: str = Field(min_length=1, max_length=10_000_000)
    apply_exact_matches: bool = False
    created_by: str = Field(default="operator", min_length=2, max_length=128)


class LocalityDetailResponse(BaseModel):
    """Detailed locality polygon response including reconciliation, features, and provenance."""

    id: int
    district_id: int
    taluka_id: int | None
    name: str
    locality_type: str
    census_2011_code: str | None
    census_2001_code: str | None
    lgd_code: str | None
    sub_district_name: str | None
    source_record_id: str
    reconciliation_status: str
    is_duplicate_name_in_taluka: bool
    is_geometry_repaired: bool
    geometry_repair_note: str | None
    area_sq_km: float
    centroid_lat: float
    centroid_lon: float
    source: DataSourceSummary
    geometry: dict[str, Any]
    features: list[LocalityFeatureItem] = Field(default_factory=list)
    latest_reconciliation_decision: LgdDecisionSummary | None = None


class RasterDatasetSummary(BaseModel):
    """Terrain / land-cover derivative metadata response."""

    id: int
    dataset_kind: str
    tile_id: str
    raw_file_path: str
    processed_file_path: str | None
    source_crs: str
    target_crs: str
    resolution_m: float
    nodata_value: float | None
    acquisition_date: str | None
    processing_history: str
    bounds_4326: dict[str, float]
    source: DataSourceSummary

