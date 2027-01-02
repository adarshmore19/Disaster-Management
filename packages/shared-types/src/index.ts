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

export type GeoJsonPosition = number[];

export interface GeoJsonPointGeometry {
  type: "Point";
  coordinates: GeoJsonPosition;
}

export interface GeoJsonMultiPointGeometry {
  type: "MultiPoint";
  coordinates: GeoJsonPosition[];
}

export interface GeoJsonLineStringGeometry {
  type: "LineString";
  coordinates: GeoJsonPosition[];
}

export interface GeoJsonMultiLineStringGeometry {
  type: "MultiLineString";
  coordinates: GeoJsonPosition[][];
}

export interface GeoJsonPolygonGeometry {
  type: "Polygon";
  coordinates: GeoJsonPosition[][];
}

export interface GeoJsonMultiPolygonGeometry {
  type: "MultiPolygon";
  coordinates: GeoJsonPosition[][][];
}

export type GeoJsonGeometry =
  | GeoJsonPointGeometry
  | GeoJsonMultiPointGeometry
  | GeoJsonLineStringGeometry
  | GeoJsonMultiLineStringGeometry
  | GeoJsonPolygonGeometry
  | GeoJsonMultiPolygonGeometry;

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

export interface PaginatedListResponse<T> {
  items: T[];
  pagination: PaginationMeta;
}

export interface WeatherObservationItem {
  id: string;
  observation_date: string;
  locality_id: number | null;
  locality_name: string | null;
  value_mm: number | null;
  source_dataset: string;
  grid_coverage_fraction: number | null;
  validation_status: string;
}

export interface HydrologicalObservationItem {
  id: string;
  observation_time: string;
  monitoring_station_id: number | null;
  station_name: string | null;
  measurement_type: string;
  value: number | null;
  normalized_unit: string;
  verification_status: string;
}

export interface FloodEventItem {
  id: string;
  event_name: string;
  event_type: string;
  start_date: string | null;
  end_date: string | null;
  district_id: number | null;
  evidence_confidence: string;
  verification_status: string;
}

export interface SatelliteSceneItem {
  id: string;
  scene_id: string;
  acquisition_date: string;
  orbit: string | null;
  polarization: string | null;
  product_type: string;
  processing_status: string;
  flood_extent_available: boolean;
}

export interface HydrometeorologyAvailabilityResponse {
  rainfall: {
    localities_with_data: number;
    total_observations: number;
  };
  hydrological: {
    total_stations: number;
    stations_with_observations: number;
  };
  flood_events: {
    total_events: number;
    events_with_evidence: number;
  };
  satellite: {
    scenes_available: number;
    scenes_with_flood_extents: number;
  };
}

export type RiskCategory = "low" | "moderate" | "high" | "critical";
export type ConfidenceTier = "high" | "moderate" | "low" | "insufficient_evidence";

export interface TrainingReadinessResponse {
  status: "ready" | "blocked_insufficient_labels" | string;
  can_train_supervised_model: boolean;
  feature_schema_version: string;
  localities_total: number;
  localities_with_static_terrain: number;
  localities_with_hand: number;
  flood_events_total: number;
  verified_events_with_dates: number;
  weather_observations_total: number;
  hydrological_observations_total: number;
  satellite_scenes_total: number;
  label_counts: Record<string, number>;
  minimum_required_events: number;
  minimum_required_positive_labels: number;
  minimum_required_negative_labels: number;
  blockers: string[];
  available_capabilities: string[];
}

export interface PredictionModelRunItem {
  id: string;
  model_name: string;
  model_family: string;
  model_version: string;
  status: string;
  dataset_kind: string;
  split_strategy: string;
  feature_schema_version: string;
  has_artifact: boolean;
  training_events_count: number;
  training_rows_count: number;
  positive_labels_count: number;
  negative_labels_count: number;
  metrics: Record<string, unknown>;
  feature_importance: Array<Record<string, unknown>>;
  risk_thresholds: Record<string, unknown>;
  limitations: string[];
  trained_by: string;
  created_at: string;
}

export interface PredictionModelRunListResponse {
  items: PredictionModelRunItem[];
  supported_model_families: string[];
}

export interface TopDriverItem {
  feature: string;
  label: string;
  value: number;
  contribution: number;
  direction: "increases_risk" | "reduces_risk" | string;
}

export interface EventLocalityPredictionItem {
  id: string;
  model_run_id: string;
  model_family: string;
  model_version: string;
  flood_event_id: string;
  locality_id: number;
  locality_name: string;
  taluka_name: string | null;
  prediction_timestamp: string;
  prediction_cutoff_at: string;
  risk_score: number;
  risk_category: RiskCategory | string;
  confidence_tier: ConfidenceTier | string;
  uncertainty_interval: {
    lower: number;
    upper: number;
    method: string;
  } | null;
  data_freshness: Record<string, unknown>;
  top_drivers: TopDriverItem[];
  missing_data_warnings: string[];
  evidence_references: string[];
  explanation_summary: string;
}

export interface EventPredictionsResponse {
  flood_event_id: string | null;
  event_name: string | null;
  model_run: PredictionModelRunItem | null;
  risk_distribution: Record<string, number>;
  readiness_status: string;
  blockers: string[];
  items: EventLocalityPredictionItem[];
  pagination: PaginationMeta;
}

export interface DigitalTwinLayerSpec {
  layer_id: string;
  title: string;
  category: string;
  evidence_type: string;
  status: "available" | "unavailable" | string;
  record_count: number;
  source_dataset: string;
  freshness_timestamp: string | null;
  endpoint: string | null;
  notes: string;
}

export interface HydraulicSimulationReadiness {
  engine_planned: string;
  status: string;
  can_run_physical_simulation: boolean;
  missing_hydraulic_inputs: string[];
  terrain_hand_ready: boolean;
  terrain_hand_engine: string;
  evidence_separation_notice: string;
}

export interface DigitalTwinSimulationRunItem {
  id: string;
  flood_event_id: string | null;
  scenario_name: string;
  simulation_kind: string;
  engine_name: string;
  status: string;
  parameters: Record<string, unknown>;
  summary: Record<string, unknown>;
  limitations_text: string;
  created_at: string;
}

export interface DigitalTwinStateResponse {
  district_name: string;
  storage_crs: string;
  output_crs: string;
  selected_event_id: string | null;
  selected_event_name: string | null;
  layers: DigitalTwinLayerSpec[];
  hydraulic_readiness: HydraulicSimulationReadiness;
  recent_simulation_runs: DigitalTwinSimulationRunItem[];
}

export interface DigitalTwinTimelineSnapshot {
  timestamp: string;
  snapshot_kind: string;
  source_table: string;
  record_count: number;
  summary: string;
}

export interface DigitalTwinTimelineResponse {
  flood_event_id: string;
  event_name: string;
  start_date: string | null;
  end_date: string | null;
  snapshot_count: number;
  snapshots: DigitalTwinTimelineSnapshot[];
  empty_reason: string | null;
}

export interface DigitalTwinLocalityOverlayProperties {
  id: number;
  name: string;
  locality_type: string;
  taluka_name: string | null;
  reconciliation_status: string;
  is_identity_unverified: boolean;
  area_sq_km: number;
  hand_mean_m: number | null;
  hand_le_2m_frac: number | null;
  elevation_mean_m: number | null;
  landcover_builtup_frac: number | null;
  risk_score: number | null;
  risk_category: string | null;
  confidence_tier: string | null;
}

export interface DigitalTwinLocalityOverlayResponse {
  type: "FeatureCollection";
  features: Array<GeoJsonFeature<DigitalTwinLocalityOverlayProperties>>;
  pagination: PaginationMeta;
  metadata: Record<string, unknown>;
}

export interface DigitalTwinLocalityDossierResponse {
  locality_id: number;
  name: string;
  locality_type: string;
  taluka_name: string | null;
  reconciliation_status: string;
  is_identity_unverified: boolean;
  lgd_code: string | null;
  area_sq_km: number;
  centroid_lat: number;
  centroid_lon: number;
  terrain_metrics: Record<string, number | null>;
  landcover_metrics: Record<string, number | null>;
  river_proximity: Record<string, number | null>;
  ground_truth_label: Record<string, unknown> | null;
  event_prediction: Record<string, unknown> | null;
  evidence_separation_notes: string[];
}

export interface SessionActorResponse {
  authenticated: boolean;
  actor_id: string;
  role: string;
  username: string | null;
  full_name: string | null;
  auth_method: string;
  permissions: string[];
  csrf_token?: string | null;
}

export interface UserAccountItem {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: string;
  organization: string | null;
  is_active: boolean;
  created_at: string;
}

export interface IncidentHistoryItem {
  id: string;
  from_status: string | null;
  to_status: string;
  changed_by: string;
  note: string | null;
  evidence_references: string[];
  created_at: string;
}

export interface IncidentItem {
  id: string;
  title: string;
  description: string;
  category: string;
  hazard_type: string;
  severity: string;
  status: string;
  verification_status: string;
  locality_id: number | null;
  locality_name: string | null;
  geometry: GeoJsonGeometry | null;
  source: string;
  reporter_name: string | null;
  reporter_contact: string | null;
  evidence_references: string[];
  assigned_officer_id: string | null;
  assigned_officer_name: string | null;
  rejection_reason: string | null;
  version: number;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface IncidentDetailResponse extends IncidentItem {
  history: IncidentHistoryItem[];
}

export interface ShelterItem {
  id: string;
  name: string;
  address: string;
  locality_id: number | null;
  locality_name: string | null;
  geometry: GeoJsonGeometry | null;
  capacity: number;
  current_occupancy: number;
  available_capacity: number;
  facility_type: string;
  accessibility_notes: string | null;
  has_medical: boolean;
  has_water: boolean;
  has_food: boolean;
  has_electricity: boolean;
  operational_status: string;
  verification_status: string;
  verified_by: string | null;
  data_source: string;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface ResourceHistoryItem {
  id: string;
  action: string;
  previous_status: string | null;
  new_status: string;
  incident_id: string | null;
  actor_id: string;
  note: string | null;
  created_at: string;
}

export interface ResourceItem {
  id: string;
  name: string;
  category: string;
  quantity: number;
  unit: string;
  current_location_text: string | null;
  locality_id: number | null;
  geometry: GeoJsonGeometry | null;
  availability_status: string;
  responsible_organization: string;
  assigned_incident_id: string | null;
  assigned_responder_id: string | null;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface ResourceDetailResponse extends ResourceItem {
  history: ResourceHistoryItem[];
}

export interface AssignmentHistoryItem {
  id: string;
  from_status: string | null;
  to_status: string;
  changed_by: string;
  reason: string | null;
  created_at: string;
}

export interface AssignmentItem {
  id: string;
  incident_id: string;
  incident_title: string | null;
  responder_id: string | null;
  responder_name: string | null;
  resource_ids: string[];
  resource_names: string[];
  priority: string;
  status: string;
  assigned_by: string;
  decline_reason: string | null;
  operational_notes: string | null;
  version: number;
  created_at: string;
  accepted_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  updated_at: string;
  history: AssignmentHistoryItem[];
}

export interface RoadClosureHistoryItem {
  id: string;
  from_status: string | null;
  to_status: string;
  changed_by: string;
  note: string | null;
  created_at: string;
}

export interface RoadClosureItem {
  id: string;
  road_identifier: string;
  locality_id: number | null;
  locality_name: string | null;
  geometry: GeoJsonGeometry | null;
  reason: string;
  status: string;
  verification_status: string;
  start_time: string;
  expected_review_time: string | null;
  actual_reopening_time: string | null;
  reported_by: string;
  verified_by: string | null;
  evidence_references: string[];
  version: number;
  created_at: string;
  updated_at: string;
  history: RoadClosureHistoryItem[];
}

export interface AuditEventItem {
  id: string;
  actor_id: string;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  previous_state: Record<string, unknown> | null;
  new_state: Record<string, unknown> | null;
  reason: string | null;
  request_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface OperationsOverviewResponse {
  generated_at: string;
  data_freshness_note: string;
  access_mode?: string;
  geographic_scope?: Record<string, string>;
  national_context?: Record<string, number>;
  incidents: Record<string, number>;
  resources: Record<string, number>;
  shelters: Record<string, number>;
  road_closures: Record<string, number>;
  data_quality?: {
    missing_datasets?: string[];
    verified_contacts?: number;
    published_import_batches?: number;
    excluded_test_incidents?: number;
    access_policy_note?: string;
    route_safety_disclaimer?: string;
  };
  recent_incidents: IncidentItem[];
  recent_assignments: AssignmentItem[];
  recent_closures: RoadClosureItem[];
  recent_audit: AuditEventItem[];
}

export interface ResponderRosterItem {
  id: string;
  username: string;
  full_name: string;
  role: string;
  organization: string | null;
  is_active: boolean;
}

export interface OperationalImportErrorItem {
  row_number: number;
  field: string;
  message: string;
}

export interface OperationalImportDuplicateItem {
  row_number: number;
  identifier: string;
  match_type: string;
  existing_id: string | null;
}

export interface OperationalImportBatchItem {
  id: string;
  category: string;
  source_format: string;
  filename: string;
  file_checksum_sha256: string;
  source_organization: string;
  last_verified_at: string | null;
  input_crs: string;
  is_test_data: boolean;
  status: string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  duplicate_rows: number;
  validation_errors: OperationalImportErrorItem[];
  duplicate_details: OperationalImportDuplicateItem[];
  preview_sample: Array<Record<string, unknown>>;
  uploaded_by: string;
  approved_by: string | null;
  approval_note: string | null;
  created_at: string;
  published_at: string | null;
}

export interface ControlRoomContactItem {
  id: string;
  organization: string;
  role_title: string;
  contact_name: string | null;
  phone_number: string | null;
  alternate_phone: string | null;
  email: string | null;
  taluka_scope: string | null;
  verification_status: string;
  source_dataset: string;
  last_verified_at: string | null;
  is_active: boolean;
  is_test_data: boolean;
  created_at: string;
  updated_at: string;
}
