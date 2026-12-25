/**
 * Shared API contracts matching FastAPI Pydantic schemas (`apps/api/app/schemas/`).
 */

export type DependencyStatus = "ok" | "degraded" | "unavailable";

export type OperationalMode = "simulation" | "pilot";

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
  environment: string;
  operational_mode: OperationalMode;
  emergency_number: string;
  timestamp_utc: string;
}

export interface DependencyCheck {
  status: DependencyStatus;
  postgis_version: string | null;
  detail: string | null;
}

export interface ReadinessResponse {
  status: "ready" | "degraded" | "unavailable";
  service: string;
  version: string;
  timestamp_utc: string;
  checks: Record<string, DependencyCheck>;
}

export interface ErrorDetail {
  code: string;
  message: string;
  request_id: string | null;
  details: Array<Record<string, unknown>> | null;
}

export interface ErrorResponse {
  error: ErrorDetail;
}

export interface PaginationMeta {
  total: number;
  limit: number;
  offset: number;
}

export interface DataSourceSummary {
  id: string;
  provider: string;
  dataset_name: string;
  source_url: string;
  downloaded_at: string;
  retrieval_method: string;
  license: string;
  source_crs: string | null;
  target_crs: string | null;
  dataset_version: string | null;
  file_checksum: string;
  geographic_coverage: string;
  temporal_coverage: string | null;
  validation_status: string;
  record_count: number | null;
}

export interface GeoJsonGeometry {
  type: string;
  coordinates: unknown;
}

export interface GeoJsonFeature<TProps = Record<string, unknown>> {
  type: "Feature";
  id: number | string;
  geometry: GeoJsonGeometry | null;
  properties: TProps;
}

export interface GeoJsonFeatureCollectionResponse<TProps = Record<string, unknown>> {
  type: "FeatureCollection";
  features: Array<GeoJsonFeature<TProps>>;
  pagination: PaginationMeta;
  metadata: Record<string, unknown>;
}

export interface LocalitySummaryProperties {
  id: number;
  district_id: number;
  taluka_id: number | null;
  name: string;
  locality_type: string;
  census_2011_code: string | null;
  lgd_code: string | null;
  sub_district_name: string | null;
  reconciliation_status: string;
  is_duplicate_name_in_taluka: boolean;
  is_geometry_repaired: boolean;
  area_sq_km: number;
  centroid_lat: number;
  centroid_lon: number;
  source_id: string;
}

export interface RiverSegmentProperties {
  id: number;
  source_river_id: string;
  main_river_id: string | null;
  next_down_id: string | null;
  name: string | null;
  river_system: string | null;
  river_role: string;
  attribution_confidence: string;
  attribution_method: string | null;
  attribution_provenance: string | null;
  hydrological_scope: string;
  river_order: number | null;
  stream_order_type: string | null;
  length_km: number | null;
  catchment_sq_km: number | null;
  source_id: string;
}

export interface StationProperties {
  id: number;
  station_code: string;
  name: string;
  river_name: string;
  basin_name: string;
  admin_district: string | null;
  station_type: string;
  verification_status: string;
  is_inside_chandrapur: boolean | null;
  source_crs: string | null;
  latitude: number | null;
  longitude: number | null;
  warning_level_m: number | null;
  danger_level_m: number | null;
  high_flood_level_m: number | null;
  historical_data_availability: string;
  last_verified_at: string | null;
  provenance_note: string;
  source_id: string;
}

export interface LocalityFeatureItem {
  feature_name: string;
  feature_value: number;
  unit: string;
  source_dataset: string;
  source_id: string | null;
  processing_timestamp: string;
  processing_version: string;
  validity_status: string;
  metadata_json: Record<string, unknown>;
}

export interface LgdDecisionSummary {
  id: number;
  run_id: string;
  locality_id: number;
  locality_name: string;
  sub_district_name: string | null;
  census_2011_code: string | null;
  assigned_lgd_code: string | null;
  match_category: string;
  candidate_lgd_code: string | null;
  candidate_village_name: string | null;
  candidate_sub_district: string | null;
  matching_rule: string;
  decision_status: string;
  decided_by: string | null;
  decided_at: string | null;
  decision_note: string | null;
}

export interface LgdDecisionListResponse {
  items: LgdDecisionSummary[];
  pagination: PaginationMeta;
}

export interface LgdReconciliationSummaryResponse {
  latest_run_id: string | null;
  lgd_reference_status: string;
  lgd_file_name: string | null;
  lgd_file_checksum: string | null;
  last_run_at: string | null;
  total_locality_polygons: number;
  unnamed_polygons_count: number;
  confirmed_lgd_count: number;
  unreconciled_count: number;
  duplicate_census_code_count: number;
  duplicate_name_in_taluka_count: number;
  exact_matches: number;
  probable_matches: number;
  ambiguous_matches: number;
  unmatched_localities: number;
  unmatched_lgd: number;
  pending_review_count: number;
  confirmed_decisions_count: number;
  rejected_decisions_count: number;
}

export interface LgdDecisionActionRequest {
  action: "confirm" | "reject";
  decided_by: string;
  lgd_code?: string | null;
  note?: string | null;
}

export interface LgdCsvImportRequest {
  file_name: string;
  csv_content: string;
  apply_exact_matches?: boolean;
  created_by?: string;
}

export interface LocalityDetailResponse {
  id: number;
  district_id: number;
  taluka_id: number | null;
  name: string;
  locality_type: string;
  census_2011_code: string | null;
  census_2001_code: string | null;
  lgd_code: string | null;
  sub_district_name: string | null;
  source_record_id: string;
  reconciliation_status: string;
  is_duplicate_name_in_taluka: boolean;
  is_geometry_repaired: boolean;
  geometry_repair_note: string | null;
  area_sq_km: number;
  centroid_lat: number;
  centroid_lon: number;
  source: DataSourceSummary;
  geometry: GeoJsonGeometry;
  features: LocalityFeatureItem[];
  latest_reconciliation_decision: LgdDecisionSummary | null;
}

export interface RasterDatasetSummary {
  id: number;
  dataset_kind: string;
  tile_id: string;
  raw_file_path: string;
  processed_file_path: string | null;
  source_crs: string;
  target_crs: string;
  resolution_m: number;
  nodata_value: number | null;
  acquisition_date: string | null;
  processing_history: string;
  bounds_4326: Record<string, number>;
  source: DataSourceSummary;
}
