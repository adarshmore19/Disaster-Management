"""Pydantic schemas for India-wide national multi-hazard disaster intelligence endpoints."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NationalLevelCount(BaseModel):
    level: str
    count: int


class HazardCountItem(BaseModel):
    hazard_category: str
    count: int
    total_deaths: int | None = None


class VerificationCountItem(BaseModel):
    verification_status: str
    count: int


class StateDisasterCountItem(BaseModel):
    state_name: str
    count: int
    critical_or_catastrophic: int
    total_deaths: int | None = None


class NationalOverviewResponse(BaseModel):
    country: str = "India"
    admin_counts: list[NationalLevelCount]
    chandrapur_pilot_localities: int
    chandrapur_pilot_talukas: int
    total_historical_disasters: int
    total_source_evidences: int
    verified_disasters: int
    conflicted_disasters: int
    hazard_taxonomy_categories: int
    hazard_taxonomy_subtypes: int
    integrated_datasets: int
    total_registered_datasets: int
    by_hazard: list[HazardCountItem]
    by_verification: list[VerificationCountItem]
    top_states: list[StateDisasterCountItem]
    epistemic_notice: str


class AdminUnitSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    parent_id: int | None
    level: str
    country_iso3: str
    name: str
    canonical_code: str
    lgd_code: str | None
    census_2011_code: str | None
    state_name: str | None
    district_name: str | None
    subdistrict_name: str | None
    alternate_names: list[str]
    local_names: dict[str, str]
    area_sq_km: float | None
    centroid_lat: float | None
    centroid_lon: float | None
    verification_status: str
    reference_date: date | None
    pilot_district_id: int | None
    pilot_taluka_id: int | None
    pilot_locality_id: int | None


class AdminBoundaryVersionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    admin_unit_id: int
    predecessor_unit_id: int | None
    change_type: str
    effective_date: date | None
    reference_note: str


class AdminUnitDetailResponse(BaseModel):
    unit: AdminUnitSummary
    parent: AdminUnitSummary | None = None
    children: list[AdminUnitSummary]
    children_total: int
    disaster_count: int
    recent_disasters: list[HistoricalDisasterSummary]
    boundary_versions: list[AdminBoundaryVersionItem]
    geometry_geojson: dict[str, Any] | None = None


class AdminUnitListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[AdminUnitSummary]


class HazardTaxonomyItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    parent_category: str
    subtype_name: str
    description: str
    relevant_regions: list[str]
    data_requirements: list[str]
    historical_datasets: list[str]
    prediction_readiness: str
    source_references: list[str]
    historical_event_count: int = 0


class HazardModelReadinessItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    hazard_category: str
    display_name: str
    readiness_state: str
    modeling_approach: str
    required_inputs: list[str]
    available_inputs: list[str]
    missing_blockers: list[str]
    validation_strategy: str
    metrics_json: dict[str, Any] | None
    limitations: str
    updated_at: datetime


class HistoricalDisasterSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_code: str
    event_name: str
    hazard_id: str
    hazard_category: str
    hazard_subtype: str
    start_date: date | None
    end_date: date | None
    date_precision: str
    state_name: str | None
    district_name: str | None
    subdistrict_name: str | None
    village_name: str | None
    location_accuracy: str
    latitude: float | None
    longitude: float | None
    severity: str
    original_source_severity: str | None
    deaths: int | None
    injuries: int | None
    displaced_population: int | None
    primary_source_org: str
    verification_status: str
    confidence_level: str
    conflicting_reports_flag: bool
    is_historical: bool
    is_test_data: bool
    version: int
    image_count: int = 0
    primary_thumbnail_url: str | None = None
    has_verified_imagery: bool = False


class HistoricalDisasterImageItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    disaster_id: uuid.UUID
    filename: str
    local_asset_path: str | None
    thumbnail_path: str | None
    source_url: str
    source_page_url: str | None
    original_source: str
    publisher: str
    caption: str
    description: str | None
    image_type: str
    capture_date: date | None
    publication_date: date | None
    geographic_association: str | None
    license: str
    attribution: str
    verification_status: str
    evidence_classification: str
    evidence_confidence: str
    sha256: str
    size_bytes: int | None
    display_order: int
    is_broken: bool
    verified_by: str | None
    verified_at: datetime | None
    rejection_reason: str | None
    is_test_data: bool
    created_at: datetime


class StageDisasterImageRequest(BaseModel):
    filename: str = Field(min_length=3, max_length=255)
    source_url: str = Field(min_length=8, max_length=1000)
    source_page_url: str | None = Field(default=None, max_length=1000)
    original_source: str = Field(min_length=2, max_length=255)
    publisher: str = Field(min_length=2, max_length=200)
    caption: str = Field(min_length=10, max_length=1500)
    description: str | None = Field(default=None, max_length=2500)
    image_type: str = Field(default="official_photograph", max_length=64)
    capture_date: date | None = None
    publication_date: date | None = None
    geographic_association: str | None = Field(default=None, max_length=200)
    license: str = Field(min_length=2, max_length=160)
    attribution: str = Field(min_length=2, max_length=255)
    local_asset_path: str | None = Field(default=None, max_length=500)
    thumbnail_path: str | None = Field(default=None, max_length=500)
    sha256: str | None = Field(default=None, min_length=16, max_length=64)
    size_bytes: int | None = Field(default=None, ge=1)
    is_test_data: bool = False


class VerifyDisasterImageRequest(BaseModel):
    verification_status: str = Field(min_length=3, max_length=32)
    evidence_classification: str = Field(min_length=3, max_length=32)
    evidence_confidence: str = Field(default="medium", max_length=24)
    reason: str = Field(min_length=5, max_length=1000)
    is_broken: bool | None = None


class HistoricalDisasterSourceItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_org: str
    source_event_ref: str
    source_url_or_doi: str | None
    publication_date: date | None
    reported_deaths: int | None
    reported_severity: str | None
    conflict_notes: str | None
    raw_payload_json: dict[str, Any]
    imported_at: datetime


class HistoricalVerificationReviewItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reviewer_id: str
    previous_status: str
    new_status: str
    confidence_level: str | None
    reason: str
    reviewed_at: datetime


class HistoricalDisasterDetailResponse(BaseModel):
    disaster: HistoricalDisasterSummary
    missing_persons: int | None
    affected_households: int | None
    affected_villages: int | None
    building_damage: str | None
    road_damage: str | None
    bridge_damage: str | None
    infrastructure_damage: str | None
    agricultural_damage_ha: float | None
    livestock_losses: int | None
    economic_loss_usd_thousands: float | None
    primary_source_url: str | None
    data_limitations: str | None
    footprint_geojson: dict[str, Any] | None = None
    attributions: list[AdminUnitSummary]
    sources: list[HistoricalDisasterSourceItem]
    reviews: list[HistoricalVerificationReviewItem]
    images: list[HistoricalDisasterImageItem] = Field(default_factory=list)


class HistoricalDisasterListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[HistoricalDisasterSummary]


class DisasterTimelineBucket(BaseModel):
    year: int
    total: int
    by_category: dict[str, int]


class DisasterTimelineResponse(BaseModel):
    buckets: list[DisasterTimelineBucket]


class DisasterReviewRequest(BaseModel):
    verification_status: str = Field(..., min_length=3, max_length=32)
    confidence_level: str | None = Field(default=None, max_length=32)
    reason: str = Field(..., min_length=5, max_length=1000)


class NationalDatasetItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    scope: str
    publisher: str
    access_method: str
    coverage: str
    historical_period: str
    spatial_resolution: str
    granularity: str
    license: str
    attribution: str
    restrictions: str | None
    data_quality_notes: str
    integration_status: str
    record_count: int
    last_synced_at: datetime | None
    source_url: str


class NationalDigitalTwinLayerItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    layer_group: str
    title: str
    hazard_scope: str
    source: str
    resolution: str
    reference_date: str
    processing_method: str
    coverage: str
    limitations: str
    readiness: str
    is_live_simulation: bool


class DataQualityGapItem(BaseModel):
    dimension: str
    status: str
    detail: str
    missing_or_partial_count: int | None = None


class NationalDataQualityResponse(BaseModel):
    total_disasters: int
    missing_deaths_count: int
    missing_coordinates_count: int
    district_verified_count: int
    state_only_count: int
    approximate_location_count: int
    unverified_or_partial_count: int
    conflicted_reports_count: int
    states_with_subdistricts: int
    total_states: int
    gaps: list[DataQualityGapItem]


class HistoricalIngestionJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_name: str
    source_format: str
    pipeline_stage: str
    status: str
    file_checksum_sha256: str | None
    total_records: int
    inserted_records: int
    deduplicated_records: int
    conflict_records: int
    invalid_records: int
    validation_errors_json: list[dict[str, Any]]
    normalized_preview_json: list[dict[str, Any]]
    initiated_by: str
    approved_by: str | None
    rolled_back_at: datetime | None
    is_test_data: bool
    created_at: datetime
    completed_at: datetime | None


class RollbackJobRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=500)


class StageHistoricalIngestionRequest(BaseModel):
    source_name: str = Field(..., min_length=2, max_length=160)
    filename: str = Field(default="events.csv", min_length=3, max_length=160)
    content_text: str = Field(..., min_length=5)
    is_test_data: bool = False


AdminUnitDetailResponse.model_rebuild()
