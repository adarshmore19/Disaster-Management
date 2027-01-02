import type { z } from "zod";
import {
  digitalTwinLocalityDossierSchema,
  digitalTwinOverlaySchema,
  digitalTwinStateSchema,
  digitalTwinTimelineSchema,
  eventPredictionsSchema,
  floodEventListSchema,
  geoJsonFeatureCollectionSchema,
  healthResponseSchema,
  hydrometeorologyAvailabilitySchema,
  lgdDecisionListSchema,
  lgdReconciliationSummarySchema,
  localityDetailSchema,
  predictionModelRunListSchema,
  rainfallListResponseSchema,
  readinessResponseSchema,
  trainingReadinessSchema,
} from "@/lib/api-schemas";
import { clientEnv } from "@/lib/env";
import type {
  AssignmentItem,
  AuditEventItem,
  ControlRoomContactItem,
  DataSourceSummary,
  DigitalTwinLocalityDossierResponse,
  DigitalTwinLocalityOverlayResponse,
  DigitalTwinStateResponse,
  DigitalTwinTimelineResponse,
  ErrorResponse,
  EventLocalityPredictionItem,
  EventPredictionsResponse,
  FloodEventItem,
  GeoJsonFeatureCollectionResponse,
  HealthResponse,
  HydrometeorologyAvailabilityResponse,
  IncidentDetailResponse,
  IncidentItem,
  LgdCsvImportRequest,
  LgdDecisionActionRequest,
  LgdDecisionListResponse,
  LgdDecisionSummary,
  LgdReconciliationSummaryResponse,
  LocalityDetailResponse,
  LocalitySummaryProperties,
  OperationalImportBatchItem,
  OperationsOverviewResponse,
  PaginatedListResponse,
  PredictionModelRunListResponse,
  RasterDatasetSummary,
  ReadinessResponse,
  ResourceDetailResponse,
  ResourceItem,
  ResponderRosterItem,
  RiverSegmentProperties,
  RoadClosureItem,
  SessionActorResponse,
  ShelterItem,
  StationProperties,
  TrainingReadinessResponse,
  UserAccountItem,
  WeatherObservationItem,
} from "@/types/api";

export class ApiClientError extends Error {
  readonly status: number | null;
  readonly code: string;

  constructor(message: string, status: number | null = null, code = "api_error") {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
  }
}

export interface ReadinessResult {
  httpStatus: number;
  data: ReadinessResponse;
}

const DEFAULT_TIMEOUT_MS = 10000;

function normalizeBaseUrl(baseUrl?: string): string {
  const raw = baseUrl ?? clientEnv.NEXT_PUBLIC_API_BASE_URL;
  return raw.replace(/\/+$/, "");
}

async function fetchWithTimeout(
  url: string,
  options: RequestInit,
  externalSignal?: AbortSignal
): Promise<Response> {
  if (externalSignal?.aborted) {
    throw new ApiClientError("Backend request was cancelled", null, "aborted");
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  const onAbort = () => controller.abort();
  externalSignal?.addEventListener("abort", onAbort);

  try {
    return await fetch(url, {
      ...options,
      credentials: "include",
      cache: "no-store",
      signal: controller.signal,
    });
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") {
      if (externalSignal?.aborted) {
        throw new ApiClientError("Backend request was cancelled", null, "aborted");
      }
      throw new ApiClientError("Backend request timed out", null, "timeout");
    }
    throw new ApiClientError("Unable to reach backend API", null, "network_error");
  } finally {
    clearTimeout(timer);
    externalSignal?.removeEventListener("abort", onAbort);
  }
}

async function parseErrorMessage(response: Response): Promise<{ code: string; message: string }> {
  try {
    const body = (await response.json()) as Partial<ErrorResponse>;
    if (body.error?.message) {
      return {
        code: body.error.code ?? `http_${response.status}`,
        message: body.error.message,
      };
    }
  } catch {
    // Fall back to HTTP status text when response body is not JSON.
  }
  return {
    code: `http_${response.status}`,
    message: `Backend returned HTTP ${response.status}`,
  };
}

function validateWithSchema<T>(raw: unknown, schema: z.ZodTypeAny): T {
  const parsed = schema.safeParse(raw);
  if (!parsed.success) {
    throw new ApiClientError("Backend returned an unexpected response schema", 502, "schema_mismatch");
  }
  return raw as T;
}

export async function getJson<T>(
  path: string,
  baseUrl?: string,
  signal?: AbortSignal,
  schema?: z.ZodTypeAny
): Promise<T> {
  const url = `${normalizeBaseUrl(baseUrl)}${path}`;
  const response = await fetchWithTimeout(
    url,
    {
      method: "GET",
      headers: { Accept: "application/json" },
    },
    signal
  );
  if (!response.ok) {
    const err = await parseErrorMessage(response);
    throw new ApiClientError(err.message, response.status, err.code);
  }
  const json: unknown = await response.json();
  return schema ? validateWithSchema<T>(json, schema) : (json as T);
}

let memoryCsrfToken: string | null = null;

export function setMemoryCsrfToken(token: string | null): void {
  memoryCsrfToken = token;
}

function getCsrfTokenHeader(): Record<string, string> {
  if (typeof document !== "undefined" && document.cookie) {
    const match = document.cookie
      .split("; ")
      .find((row) => row.startsWith("sentinelai_csrf="));
    if (match) {
      const val = decodeURIComponent(match.split("=").slice(1).join("="));
      if (val) return { "X-CSRF-Token": val };
    }
  }
  return memoryCsrfToken ? { "X-CSRF-Token": memoryCsrfToken } : {};
}

async function mutateJson<TReq, TRes>(
  method: "POST" | "PATCH",
  path: string,
  payload: TReq,
  baseUrl?: string,
  signal?: AbortSignal,
  schema?: z.ZodTypeAny
): Promise<TRes> {
  const url = `${normalizeBaseUrl(baseUrl)}${path}`;
  const response = await fetchWithTimeout(
    url,
    {
      method,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...getCsrfTokenHeader(),
      },
      body: JSON.stringify(payload),
    },
    signal
  );
  if (!response.ok) {
    const err = await parseErrorMessage(response);
    throw new ApiClientError(err.message, response.status, err.code);
  }
  const json: unknown = await response.json();
  return schema ? validateWithSchema<TRes>(json, schema) : (json as TRes);
}

export async function postJson<TReq, TRes>(
  path: string,
  payload: TReq,
  baseUrl?: string,
  signal?: AbortSignal,
  schema?: z.ZodTypeAny
): Promise<TRes> {
  return mutateJson<TReq, TRes>("POST", path, payload, baseUrl, signal, schema);
}

async function patchJson<TReq, TRes>(
  path: string,
  payload: TReq,
  baseUrl?: string,
  signal?: AbortSignal,
  schema?: z.ZodTypeAny
): Promise<TRes> {
  return mutateJson<TReq, TRes>("PATCH", path, payload, baseUrl, signal, schema);
}

export async function fetchSystemHealth(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<HealthResponse> {
  return getJson<HealthResponse>("/api/v1/health", baseUrl, signal, healthResponseSchema);
}

export async function fetchSystemReadiness(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<ReadinessResult> {
  const url = `${normalizeBaseUrl(baseUrl)}/api/v1/ready`;
  const response = await fetchWithTimeout(
    url,
    {
      method: "GET",
      headers: { Accept: "application/json" },
    },
    signal
  );

  // Readiness intentionally returns HTTP 503 with a structured ReadinessResponse when dependencies are down.
  if (response.status === 200 || response.status === 503) {
    const body = validateWithSchema<ReadinessResponse>(await response.json(), readinessResponseSchema);
    return { httpStatus: response.status, data: body };
  }

  const err = await parseErrorMessage(response);
  throw new ApiClientError(err.message, response.status, err.code);
}

export async function fetchDistricts(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse> {
  return getJson<GeoJsonFeatureCollectionResponse>(
    "/api/v1/geography/districts?limit=10&simplify_m=50",
    baseUrl,
    signal,
    geoJsonFeatureCollectionSchema
  );
}

export async function fetchLocalities(
  params?: { limit?: number; offset?: number; search?: string; bbox?: string; simplify_m?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse<LocalitySummaryProperties>> {
  const query = new URLSearchParams();
  query.set("limit", String(params?.limit ?? 2000));
  query.set("offset", String(params?.offset ?? 0));
  query.set("simplify_m", String(params?.simplify_m ?? 40));
  if (params?.search) query.set("search", params.search);
  if (params?.bbox) query.set("bbox", params.bbox);
  return getJson<GeoJsonFeatureCollectionResponse<LocalitySummaryProperties>>(
    `/api/v1/geography/localities?${query.toString()}`,
    baseUrl,
    signal,
    geoJsonFeatureCollectionSchema
  );
}

export async function fetchLocalityDetail(
  localityId: number,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<LocalityDetailResponse> {
  return getJson<LocalityDetailResponse>(
    `/api/v1/geography/localities/${localityId}`,
    baseUrl,
    signal,
    localityDetailSchema
  );
}

export async function fetchRivers(
  params?: {
    limit?: number;
    min_order?: number;
    river_system?: string;
    river_role?: string;
    hydrological_scope?: string;
    bbox?: string;
  },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse<RiverSegmentProperties>> {
  const query = new URLSearchParams();
  query.set("limit", String(params?.limit ?? 2500));
  if (params?.min_order) query.set("min_order", String(params.min_order));
  if (params?.river_system) query.set("river_system", params.river_system);
  if (params?.river_role) query.set("river_role", params.river_role);
  if (params?.hydrological_scope) query.set("hydrological_scope", params.hydrological_scope);
  if (params?.bbox) query.set("bbox", params.bbox);
  return getJson<GeoJsonFeatureCollectionResponse<RiverSegmentProperties>>(
    `/api/v1/geography/rivers?${query.toString()}`,
    baseUrl,
    signal,
    geoJsonFeatureCollectionSchema
  );
}

export async function fetchStations(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse<StationProperties>> {
  return getJson<GeoJsonFeatureCollectionResponse<StationProperties>>(
    "/api/v1/geography/stations?limit=100",
    baseUrl,
    signal,
    geoJsonFeatureCollectionSchema
  );
}

export async function fetchDataSources(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<DataSourceSummary[]> {
  return getJson<DataSourceSummary[]>("/api/v1/geography/data-sources", baseUrl, signal);
}

export async function fetchRasters(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<RasterDatasetSummary[]> {
  return getJson<RasterDatasetSummary[]>("/api/v1/geography/rasters", baseUrl, signal);
}

export async function fetchReconciliationSummary(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<LgdReconciliationSummaryResponse> {
  return getJson<LgdReconciliationSummaryResponse>(
    "/api/v1/geography/reconciliation/summary",
    baseUrl,
    signal,
    lgdReconciliationSummarySchema
  );
}

export async function fetchReconciliationDecisions(
  params?: { limit?: number; offset?: number; match_category?: string; decision_status?: string },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<LgdDecisionListResponse> {
  const query = new URLSearchParams();
  query.set("limit", String(params?.limit ?? 25));
  query.set("offset", String(params?.offset ?? 0));
  if (params?.match_category) query.set("match_category", params.match_category);
  if (params?.decision_status) query.set("decision_status", params.decision_status);
  return getJson<LgdDecisionListResponse>(
    `/api/v1/geography/reconciliation/decisions?${query.toString()}`,
    baseUrl,
    signal,
    lgdDecisionListSchema
  );
}

export async function uploadLgdCsv(
  payload: LgdCsvImportRequest,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<LgdReconciliationSummaryResponse> {
  return postJson<LgdCsvImportRequest, LgdReconciliationSummaryResponse>(
    "/api/v1/geography/reconciliation/lgd-csv",
    payload,
    baseUrl,
    signal,
    lgdReconciliationSummarySchema
  );
}

export async function submitReconciliationDecision(
  decisionId: number,
  payload: LgdDecisionActionRequest,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<LgdDecisionSummary> {
  return postJson<LgdDecisionActionRequest, LgdDecisionSummary>(
    `/api/v1/geography/reconciliation/decisions/${decisionId}`,
    payload,
    baseUrl,
    signal
  );
}

export function getReconciliationReportUrl(
  format: "json" | "csv",
  baseUrl?: string
): string {
  return `${normalizeBaseUrl(baseUrl)}/api/v1/geography/reconciliation/report?format=${format}`;
}

export async function fetchHydrometeorologyAvailability(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<HydrometeorologyAvailabilityResponse> {
  return getJson<HydrometeorologyAvailabilityResponse>(
    "/api/v1/hydrometeorology/data-availability",
    baseUrl,
    signal,
    hydrometeorologyAvailabilitySchema
  );
}

export async function fetchRainfallObservations(
  params?: {
    locality_id?: number;
    start_date?: string;
    end_date?: string;
    limit?: number;
    offset?: number;
  },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<WeatherObservationItem>> {
  const query = new URLSearchParams();
  query.set("limit", String(params?.limit ?? 100));
  query.set("offset", String(params?.offset ?? 0));
  if (params?.locality_id !== undefined) query.set("locality_id", String(params.locality_id));
  if (params?.start_date) query.set("start_date", params.start_date);
  if (params?.end_date) query.set("end_date", params.end_date);
  return getJson<PaginatedListResponse<WeatherObservationItem>>(
    `/api/v1/hydrometeorology/rainfall?${query.toString()}`,
    baseUrl,
    signal,
    rainfallListResponseSchema
  );
}

export async function fetchFloodEvents(
  params?: { limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<FloodEventItem>> {
  const query = new URLSearchParams();
  query.set("limit", String(params?.limit ?? 50));
  query.set("offset", String(params?.offset ?? 0));
  return getJson<PaginatedListResponse<FloodEventItem>>(
    `/api/v1/hydrometeorology/flood-events?${query.toString()}`,
    baseUrl,
    signal,
    floodEventListSchema
  );
}

export async function fetchPredictionReadiness(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<TrainingReadinessResponse> {
  return getJson<TrainingReadinessResponse>(
    "/api/v1/predictions/readiness",
    baseUrl,
    signal,
    trainingReadinessSchema
  );
}

export async function fetchPredictionModelRuns(
  datasetKind?: string,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PredictionModelRunListResponse> {
  const suffix = datasetKind ? `?dataset_kind=${encodeURIComponent(datasetKind)}` : "";
  return getJson<PredictionModelRunListResponse>(
    `/api/v1/predictions/runs${suffix}`,
    baseUrl,
    signal,
    predictionModelRunListSchema
  );
}

export async function fetchEventPredictions(
  eventId: string,
  params?: { risk_category?: string; taluka_id?: number; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<EventPredictionsResponse> {
  const query = new URLSearchParams();
  query.set("limit", String(params?.limit ?? 50));
  query.set("offset", String(params?.offset ?? 0));
  if (params?.risk_category) query.set("risk_category", params.risk_category);
  if (params?.taluka_id !== undefined) query.set("taluka_id", String(params.taluka_id));
  return getJson<EventPredictionsResponse>(
    `/api/v1/predictions/events/${encodeURIComponent(eventId)}?${query.toString()}`,
    baseUrl,
    signal,
    eventPredictionsSchema
  );
}

export async function fetchLocalityPredictionDetail(
  eventId: string,
  localityId: number,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<EventLocalityPredictionItem> {
  return getJson<EventLocalityPredictionItem>(
    `/api/v1/predictions/events/${encodeURIComponent(eventId)}/localities/${localityId}`,
    baseUrl,
    signal
  );
}

export async function fetchDigitalTwinState(
  eventId?: string,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<DigitalTwinStateResponse> {
  const suffix = eventId ? `?event_id=${encodeURIComponent(eventId)}` : "";
  return getJson<DigitalTwinStateResponse>(
    `/api/v1/digital-twin/state${suffix}`,
    baseUrl,
    signal,
    digitalTwinStateSchema
  );
}

export async function fetchDigitalTwinOverlay(
  params?: { simplify_m?: number; event_id?: string; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<DigitalTwinLocalityOverlayResponse> {
  const query = new URLSearchParams();
  query.set("simplify_m", String(params?.simplify_m ?? 150));
  query.set("limit", String(params?.limit ?? 2000));
  query.set("offset", String(params?.offset ?? 0));
  if (params?.event_id) query.set("event_id", params.event_id);
  return getJson<DigitalTwinLocalityOverlayResponse>(
    `/api/v1/digital-twin/localities/overlay?${query.toString()}`,
    baseUrl,
    signal,
    digitalTwinOverlaySchema
  );
}

export async function fetchDigitalTwinLocalityDossier(
  localityId: number,
  eventId?: string,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<DigitalTwinLocalityDossierResponse> {
  const suffix = eventId ? `?event_id=${encodeURIComponent(eventId)}` : "";
  return getJson<DigitalTwinLocalityDossierResponse>(
    `/api/v1/digital-twin/localities/${localityId}${suffix}`,
    baseUrl,
    signal,
    digitalTwinLocalityDossierSchema
  );
}

export async function fetchDigitalTwinTimeline(
  eventId: string,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<DigitalTwinTimelineResponse> {
  return getJson<DigitalTwinTimelineResponse>(
    `/api/v1/digital-twin/events/${encodeURIComponent(eventId)}/timeline`,
    baseUrl,
    signal,
    digitalTwinTimelineSchema
  );
}

function buildQuery(params?: Record<string, string | number | boolean | undefined>): string {
  if (!params) return "";
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== "") sp.set(k, String(v));
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

export async function loginOps(
  payload: { username: string; password: string },
  baseUrl?: string
): Promise<SessionActorResponse> {
  const res = await postJson<{ username: string; password: string }, SessionActorResponse>(
    "/api/v1/auth/login",
    payload,
    baseUrl
  );
  if (res.csrf_token) setMemoryCsrfToken(res.csrf_token);
  return res;
}

export async function logoutOps(baseUrl?: string): Promise<void> {
  await postJson<Record<string, never>, { status: string }>("/api/v1/auth/logout", {}, baseUrl);
  setMemoryCsrfToken(null);
}

export async function fetchSessionActor(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<SessionActorResponse> {
  const res = await getJson<SessionActorResponse>("/api/v1/auth/session", baseUrl, signal);
  if (res.csrf_token) setMemoryCsrfToken(res.csrf_token);
  return res;
}

export async function fetchStaffUsers(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<UserAccountItem[]> {
  return getJson<UserAccountItem[]>("/api/v1/auth/users", baseUrl, signal);
}

export async function createStaffUser(
  payload: {
    username: string;
    email: string;
    full_name: string;
    role: string;
    organization?: string;
    password: string;
  },
  baseUrl?: string
): Promise<UserAccountItem> {
  return postJson("/api/v1/auth/users", payload, baseUrl);
}

export async function fetchOperationsOverview(
  baseUrl?: string,
  signal?: AbortSignal,
  stateCode?: string
): Promise<OperationsOverviewResponse> {
  const qs = stateCode ? `?state_code=${encodeURIComponent(stateCode)}` : "";
  return getJson<OperationsOverviewResponse>(`/api/v1/operations/overview${qs}`, baseUrl, signal);
}

export async function fetchAuditEvents(
  params?: { action?: string; entity_type?: string; actor_id?: string; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<AuditEventItem>> {
  return getJson(`/api/v1/audit${buildQuery(params)}`, baseUrl, signal);
}

export async function fetchIncidents(
  params?: {
    status?: string;
    severity?: string;
    category?: string;
    verification_status?: string;
    search?: string;
    limit?: number;
    offset?: number;
  },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<IncidentItem>> {
  return getJson(`/api/v1/incidents${buildQuery(params)}`, baseUrl, signal);
}

export async function fetchIncidentDetail(
  incidentId: string,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<IncidentDetailResponse> {
  return getJson(`/api/v1/incidents/${encodeURIComponent(incidentId)}`, baseUrl, signal);
}

export async function createIncident(
  payload: {
    title: string;
    description: string;
    category: string;
    hazard_type?: string;
    severity: string;
    lon?: number;
    lat?: number;
    reporter_name?: string;
    reporter_contact?: string;
    evidence_references?: string[];
  },
  baseUrl?: string
): Promise<IncidentDetailResponse> {
  return postJson("/api/v1/incidents", payload, baseUrl);
}

export async function submitPublicCitizenReport(
  payload: {
    title: string;
    description: string;
    category: string;
    hazard_type?: string;
    severity?: "low" | "moderate" | "high";
    lon?: number;
    lat?: number;
    evidence_references?: string[];
  },
  baseUrl?: string
): Promise<IncidentDetailResponse> {
  return postJson("/api/v1/incidents/public-report", payload, baseUrl);
}

export async function updateIncident(
  incidentId: string,
  payload: { title?: string; description?: string; severity?: string; expected_version: number },
  baseUrl?: string
): Promise<IncidentDetailResponse> {
  return patchJson(`/api/v1/incidents/${encodeURIComponent(incidentId)}`, payload, baseUrl);
}

export async function verifyIncident(
  incidentId: string,
  payload: { note?: string; expected_version: number },
  baseUrl?: string
): Promise<IncidentDetailResponse> {
  return postJson(`/api/v1/incidents/${encodeURIComponent(incidentId)}/verify`, payload, baseUrl);
}

export async function rejectIncident(
  incidentId: string,
  payload: { reason: string; expected_version: number },
  baseUrl?: string
): Promise<IncidentDetailResponse> {
  return postJson(`/api/v1/incidents/${encodeURIComponent(incidentId)}/reject`, payload, baseUrl);
}

export async function assignIncidentOfficer(
  incidentId: string,
  payload: { officer_id: string; note?: string; expected_version: number },
  baseUrl?: string
): Promise<IncidentDetailResponse> {
  return postJson(`/api/v1/incidents/${encodeURIComponent(incidentId)}/assign`, payload, baseUrl);
}

export async function transitionIncident(
  incidentId: string,
  payload: { to_status: string; note?: string; expected_version: number },
  baseUrl?: string
): Promise<IncidentDetailResponse> {
  return postJson(`/api/v1/incidents/${encodeURIComponent(incidentId)}/transition`, payload, baseUrl);
}

export async function addIncidentNote(
  incidentId: string,
  payload: { note: string; evidence_references?: string[] },
  baseUrl?: string
): Promise<IncidentDetailResponse> {
  return postJson(`/api/v1/incidents/${encodeURIComponent(incidentId)}/notes`, payload, baseUrl);
}

export async function fetchShelters(
  params?: { operational_status?: string; verification_status?: string; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<ShelterItem>> {
  return getJson(`/api/v1/shelters${buildQuery(params)}`, baseUrl, signal);
}

export async function createShelter(
  payload: {
    name: string;
    address: string;
    capacity: number;
    current_occupancy?: number;
    facility_type: string;
    lon?: number;
    lat?: number;
    has_medical?: boolean;
    has_water?: boolean;
    has_food?: boolean;
    has_electricity?: boolean;
  },
  baseUrl?: string
): Promise<ShelterItem> {
  return postJson("/api/v1/shelters", payload, baseUrl);
}

export async function verifyShelter(
  shelterId: string,
  payload: { operational_status: string; expected_version: number },
  baseUrl?: string
): Promise<ShelterItem> {
  return postJson(`/api/v1/shelters/${encodeURIComponent(shelterId)}/verify`, payload, baseUrl);
}

export async function updateShelterOccupancy(
  shelterId: string,
  payload: { current_occupancy: number; capacity?: number; expected_version: number },
  baseUrl?: string
): Promise<ShelterItem> {
  return postJson(`/api/v1/shelters/${encodeURIComponent(shelterId)}/occupancy`, payload, baseUrl);
}

export async function fetchResources(
  params?: { availability_status?: string; category?: string; search?: string; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<ResourceItem>> {
  return getJson(`/api/v1/resources${buildQuery(params)}`, baseUrl, signal);
}

export async function createResource(
  payload: {
    name: string;
    category: string;
    quantity: number;
    unit: string;
    responsible_organization: string;
    current_location_text?: string;
    lon?: number;
    lat?: number;
  },
  baseUrl?: string
): Promise<ResourceDetailResponse> {
  return postJson("/api/v1/resources", payload, baseUrl);
}

export async function assignResource(
  resourceId: string,
  payload: { incident_id: string; responder_id?: string; note?: string; expected_version: number },
  baseUrl?: string
): Promise<ResourceDetailResponse> {
  return postJson(`/api/v1/resources/${encodeURIComponent(resourceId)}/assign`, payload, baseUrl);
}

export async function releaseResource(
  resourceId: string,
  payload: { note?: string; expected_version: number },
  baseUrl?: string
): Promise<ResourceDetailResponse> {
  return postJson(`/api/v1/resources/${encodeURIComponent(resourceId)}/release`, payload, baseUrl);
}

export async function fetchAssignments(
  params?: { status?: string; incident_id?: string; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<AssignmentItem>> {
  return getJson(`/api/v1/assignments${buildQuery(params)}`, baseUrl, signal);
}

export async function createAssignment(
  payload: {
    incident_id: string;
    responder_id?: string;
    resource_ids?: string[];
    priority: string;
    operational_notes?: string;
  },
  baseUrl?: string
): Promise<AssignmentItem> {
  return postJson("/api/v1/assignments", payload, baseUrl);
}

export async function acceptAssignment(
  assignmentId: string,
  payload: { reason?: string; expected_version: number },
  baseUrl?: string
): Promise<AssignmentItem> {
  return postJson(`/api/v1/assignments/${encodeURIComponent(assignmentId)}/accept`, payload, baseUrl);
}

export async function declineAssignment(
  assignmentId: string,
  payload: { reason: string; expected_version: number },
  baseUrl?: string
): Promise<AssignmentItem> {
  return postJson(`/api/v1/assignments/${encodeURIComponent(assignmentId)}/decline`, payload, baseUrl);
}

export async function progressAssignment(
  assignmentId: string,
  payload: { to_status: string; operational_notes?: string; expected_version: number },
  baseUrl?: string
): Promise<AssignmentItem> {
  return postJson(`/api/v1/assignments/${encodeURIComponent(assignmentId)}/progress`, payload, baseUrl);
}

export async function completeAssignment(
  assignmentId: string,
  payload: { reason?: string; expected_version: number },
  baseUrl?: string
): Promise<AssignmentItem> {
  return postJson(`/api/v1/assignments/${encodeURIComponent(assignmentId)}/complete`, payload, baseUrl);
}

export async function cancelAssignment(
  assignmentId: string,
  payload: { reason?: string; expected_version: number },
  baseUrl?: string
): Promise<AssignmentItem> {
  return postJson(`/api/v1/assignments/${encodeURIComponent(assignmentId)}/cancel`, payload, baseUrl);
}

export async function fetchRoadClosures(
  params?: { status?: string; verification_status?: string; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<RoadClosureItem>> {
  return getJson(`/api/v1/road-closures${buildQuery(params)}`, baseUrl, signal);
}

export async function createRoadClosure(
  payload: {
    road_identifier: string;
    reason: string;
    lon?: number;
    lat?: number;
    evidence_references?: string[];
  },
  baseUrl?: string
): Promise<RoadClosureItem> {
  return postJson("/api/v1/road-closures", payload, baseUrl);
}

export async function verifyRoadClosure(
  closureId: string,
  payload: { status: string; note?: string; expected_version: number },
  baseUrl?: string
): Promise<RoadClosureItem> {
  return postJson(`/api/v1/road-closures/${encodeURIComponent(closureId)}/verify`, payload, baseUrl);
}

export async function reopenRoadClosure(
  closureId: string,
  payload: { note?: string; expected_version: number },
  baseUrl?: string
): Promise<RoadClosureItem> {
  return postJson(`/api/v1/road-closures/${encodeURIComponent(closureId)}/reopen`, payload, baseUrl);
}

export async function fetchIncidentsGeoJson(
  verifiedOnly = false,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse<Record<string, unknown>>> {
  return getJson(`/api/v1/incidents/geojson?verified_only=${verifiedOnly}`, baseUrl, signal);
}

export async function fetchSheltersGeoJson(
  verifiedOnly = true,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse<Record<string, unknown>>> {
  return getJson(`/api/v1/shelters/geojson?verified_only=${verifiedOnly}`, baseUrl, signal);
}

export async function fetchResourcesGeoJson(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse<Record<string, unknown>>> {
  return getJson("/api/v1/resources/geojson", baseUrl, signal);
}

export async function fetchRoadClosuresGeoJson(
  verifiedOnly = true,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse<Record<string, unknown>>> {
  return getJson(`/api/v1/road-closures/geojson?verified_only=${verifiedOnly}`, baseUrl, signal);
}

export async function fetchResponderRoster(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<ResponderRosterItem[]> {
  return getJson<ResponderRosterItem[]>("/api/v1/auth/responders", baseUrl, signal);
}

export async function changeOwnPassword(
  payload: { current_password: string; new_password: string },
  baseUrl?: string
): Promise<{ status: string; revoked_other_sessions: string }> {
  return postJson("/api/v1/auth/change-password", payload, baseUrl);
}

export async function fetchImportBatches(
  params?: { category?: string; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<OperationalImportBatchItem>> {
  return getJson(`/api/v1/operations/imports${buildQuery(params)}`, baseUrl, signal);
}

export async function previewOperationalImport(
  payload: {
    category: string;
    source_format: "csv" | "geojson";
    filename: string;
    source_organization: string;
    input_crs: "EPSG:4326" | "EPSG:32644";
    last_verified_at?: string;
    is_test_data?: boolean;
    content: string;
  },
  baseUrl?: string
): Promise<OperationalImportBatchItem> {
  return postJson("/api/v1/operations/imports/preview", payload, baseUrl);
}

export async function approveOperationalImport(
  batchId: string,
  payload: { approval_note?: string },
  baseUrl?: string
): Promise<OperationalImportBatchItem> {
  return postJson(
    `/api/v1/operations/imports/${encodeURIComponent(batchId)}/approve`,
    payload,
    baseUrl
  );
}

export async function fetchContacts(
  params?: { include_test_data?: boolean; limit?: number; offset?: number },
  baseUrl?: string,
  signal?: AbortSignal
): Promise<PaginatedListResponse<ControlRoomContactItem>> {
  return getJson(`/api/v1/operations/contacts${buildQuery(params)}`, baseUrl, signal);
}

export async function createContact(
  payload: {
    organization: string;
    role_title: string;
    contact_name?: string;
    phone_number?: string;
    alternate_phone?: string;
    email?: string;
    taluka_scope?: string;
    source_dataset?: string;
    last_verified_at?: string;
    is_test_data?: boolean;
  },
  baseUrl?: string
): Promise<ControlRoomContactItem> {
  return postJson("/api/v1/operations/contacts", payload, baseUrl);
}
