export interface NationalLevelCount {
  level: string;
  count: number;
}

export interface HazardCountItem {
  hazard_category: string;
  count: number;
  total_deaths: number | null;
}

export interface VerificationCountItem {
  verification_status: string;
  count: number;
}

export interface StateDisasterCountItem {
  state_name: string;
  count: number;
  critical_or_catastrophic: number;
  total_deaths: number | null;
}

export interface NationalOverviewResponse {
  country: string;
  admin_counts: NationalLevelCount[];
  chandrapur_pilot_localities: number;
  chandrapur_pilot_talukas: number;
  total_historical_disasters: number;
  total_source_evidences: number;
  verified_disasters: number;
  conflicted_disasters: number;
  hazard_taxonomy_categories: number;
  hazard_taxonomy_subtypes: number;
  integrated_datasets: number;
  total_registered_datasets: number;
  by_hazard: HazardCountItem[];
  by_verification: VerificationCountItem[];
  top_states: StateDisasterCountItem[];
  epistemic_notice: string;
}

export interface AdminUnitSummary {
  id: number;
  parent_id: number | null;
  level: string;
  country_iso3: string;
  name: string;
  canonical_code: string;
  lgd_code: string | null;
  census_2011_code: string | null;
  state_name: string | null;
  district_name: string | null;
  subdistrict_name: string | null;
  alternate_names: string[];
  local_names: Record<string, string>;
  area_sq_km: number | null;
  centroid_lat: number | null;
  centroid_lon: number | null;
  verification_status: string;
  reference_date: string | null;
  pilot_district_id: number | null;
  pilot_taluka_id: number | null;
  pilot_locality_id: number | null;
}

export interface AdminBoundaryVersionItem {
  id: string;
  admin_unit_id: number;
  predecessor_unit_id: number | null;
  change_type: string;
  effective_date: string | null;
  reference_note: string;
}

export interface HistoricalDisasterSummary {
  id: string;
  event_code: string;
  event_name: string;
  hazard_id: string;
  hazard_category: string;
  hazard_subtype: string;
  start_date: string | null;
  end_date: string | null;
  date_precision: string;
  state_name: string | null;
  district_name: string | null;
  subdistrict_name: string | null;
  village_name: string | null;
  location_accuracy: string;
  latitude: number | null;
  longitude: number | null;
  severity: string;
  original_source_severity: string | null;
  deaths: number | null;
  injuries: number | null;
  displaced_population: number | null;
  primary_source_org: string;
  verification_status: string;
  confidence_level: string;
  conflicting_reports_flag: boolean;
  is_historical: boolean;
  is_test_data: boolean;
  version: number;
  image_count?: number;
  primary_thumbnail_url?: string | null;
  has_verified_imagery?: boolean;
}

export interface HistoricalDisasterImageItem {
  id: string;
  disaster_id: string;
  filename: string;
  local_asset_path: string | null;
  thumbnail_path: string | null;
  source_url: string;
  source_page_url: string | null;
  original_source: string;
  publisher: string;
  caption: string;
  description: string | null;
  image_type: string;
  capture_date: string | null;
  publication_date: string | null;
  geographic_association: string | null;
  license: string;
  attribution: string;
  verification_status: string;
  evidence_classification: string;
  evidence_confidence: string;
  sha256: string;
  size_bytes: number | null;
  display_order: number;
  is_broken: boolean;
  verified_by: string | null;
  verified_at: string | null;
  rejection_reason: string | null;
  is_test_data: boolean;
  created_at: string;
}

export interface AdminUnitDetailResponse {
  unit: AdminUnitSummary;
  parent: AdminUnitSummary | null;
  children: AdminUnitSummary[];
  children_total: number;
  disaster_count: number;
  recent_disasters: HistoricalDisasterSummary[];
  boundary_versions: AdminBoundaryVersionItem[];
  geometry_geojson: Record<string, unknown> | null;
}

export interface AdminUnitListResponse {
  total: number;
  limit: number;
  offset: number;
  items: AdminUnitSummary[];
}

export interface HazardTaxonomyItem {
  id: string;
  parent_category: string;
  subtype_name: string;
  description: string;
  relevant_regions: string[];
  data_requirements: string[];
  historical_datasets: string[];
  prediction_readiness: string;
  source_references: string[];
  historical_event_count: number;
}

export interface HazardModelReadinessItem {
  id: string;
  hazard_category: string;
  display_name: string;
  readiness_state: string;
  modeling_approach: string;
  required_inputs: string[];
  available_inputs: string[];
  missing_blockers: string[];
  validation_strategy: string;
  metrics_json: Record<string, unknown> | null;
  limitations: string;
  updated_at: string;
}

export interface HistoricalDisasterSourceItem {
  id: string;
  source_org: string;
  source_event_ref: string;
  source_url_or_doi: string | null;
  publication_date: string | null;
  reported_deaths: number | null;
  reported_severity: string | null;
  conflict_notes: string | null;
  raw_payload_json: Record<string, unknown>;
  imported_at: string;
}

export interface HistoricalVerificationReviewItem {
  id: string;
  reviewer_id: string;
  previous_status: string;
  new_status: string;
  confidence_level: string | null;
  reason: string;
  reviewed_at: string;
}

export interface HistoricalDisasterDetailResponse {
  disaster: HistoricalDisasterSummary;
  missing_persons: number | null;
  affected_households: number | null;
  affected_villages: number | null;
  building_damage: string | null;
  road_damage: string | null;
  bridge_damage: string | null;
  infrastructure_damage: string | null;
  agricultural_damage_ha: number | null;
  livestock_losses: number | null;
  economic_loss_usd_thousands: number | null;
  primary_source_url: string | null;
  data_limitations: string | null;
  footprint_geojson: Record<string, unknown> | null;
  attributions: AdminUnitSummary[];
  sources: HistoricalDisasterSourceItem[];
  reviews: HistoricalVerificationReviewItem[];
  images?: HistoricalDisasterImageItem[];
}

export interface HistoricalDisasterListResponse {
  total: number;
  limit: number;
  offset: number;
  items: HistoricalDisasterSummary[];
}

export interface DisasterTimelineBucket {
  year: number;
  total: number;
  by_category: Record<string, number>;
}

export interface DisasterTimelineResponse {
  buckets: DisasterTimelineBucket[];
}

export interface NationalDatasetItem {
  id: string;
  name: string;
  scope: string;
  publisher: string;
  access_method: string;
  coverage: string;
  historical_period: string;
  spatial_resolution: string;
  granularity: string;
  license: string;
  attribution: string;
  restrictions: string | null;
  data_quality_notes: string;
  integration_status: string;
  record_count: number;
  last_synced_at: string | null;
  source_url: string;
}

export interface NationalDigitalTwinLayerItem {
  id: string;
  layer_group: string;
  title: string;
  hazard_scope: string;
  source: string;
  resolution: string;
  reference_date: string;
  processing_method: string;
  coverage: string;
  limitations: string;
  readiness: string;
  is_live_simulation: boolean;
}

export interface DataQualityGapItem {
  dimension: string;
  status: string;
  detail: string;
  missing_or_partial_count: number | null;
}

export interface NationalDataQualityResponse {
  total_disasters: number;
  missing_deaths_count: number;
  missing_coordinates_count: number;
  district_verified_count: number;
  state_only_count: number;
  approximate_location_count: number;
  unverified_or_partial_count: number;
  conflicted_reports_count: number;
  states_with_subdistricts: number;
  total_states: number;
  gaps: DataQualityGapItem[];
}

export interface HistoricalIngestionJobResponse {
  id: string;
  source_name: string;
  source_format: string;
  pipeline_stage: string;
  status: string;
  file_checksum_sha256: string | null;
  total_records: number;
  inserted_records: number;
  deduplicated_records: number;
  conflict_records: number;
  invalid_records: number;
  validation_errors_json: Array<Record<string, unknown>>;
  normalized_preview_json: Array<Record<string, unknown>>;
  initiated_by: string;
  approved_by: string | null;
  rolled_back_at: string | null;
  is_test_data: boolean;
  created_at: string;
  completed_at: string | null;
}

export interface NationalGeoJsonCollection {
  type: "FeatureCollection";
  metadata: Record<string, unknown>;
  features: Array<{
    type: "Feature";
    id?: string | number;
    geometry: { type: string; coordinates: unknown };
    properties: Record<string, unknown>;
  }>;
  track_features?: Array<{
    type: "Feature";
    id?: string | number;
    geometry: { type: string; coordinates: unknown };
    properties: Record<string, unknown>;
  }>;
}

