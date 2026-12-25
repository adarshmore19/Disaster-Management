import { clientEnv } from "@/lib/env";
import type {
  DataSourceSummary,
  ErrorResponse,
  GeoJsonFeatureCollectionResponse,
  HealthResponse,
  LgdCsvImportRequest,
  LgdDecisionActionRequest,
  LgdDecisionListResponse,
  LgdDecisionSummary,
  LgdReconciliationSummaryResponse,
  LocalityDetailResponse,
  LocalitySummaryProperties,
  RasterDatasetSummary,
  ReadinessResponse,
  RiverSegmentProperties,
  StationProperties,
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
  externalSignal?: AbortSignal
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  const onAbort = () => controller.abort();
  externalSignal?.addEventListener("abort", onAbort);

  try {
    return await fetch(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal: controller.signal,
    });
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") {
      throw new ApiClientError("Backend request timed out or was cancelled", null, "timeout");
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

async function getJson<T>(path: string, baseUrl?: string, signal?: AbortSignal): Promise<T> {
  const url = `${normalizeBaseUrl(baseUrl)}${path}`;
  const response = await fetchWithTimeout(url, signal);
  if (!response.ok) {
    const err = await parseErrorMessage(response);
    throw new ApiClientError(err.message, response.status, err.code);
  }
  return (await response.json()) as T;
}

export async function fetchSystemHealth(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<HealthResponse> {
  return getJson<HealthResponse>("/api/v1/health", baseUrl, signal);
}

export async function fetchSystemReadiness(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<ReadinessResult> {
  const url = `${normalizeBaseUrl(baseUrl)}/api/v1/ready`;
  const response = await fetchWithTimeout(url, signal);

  // Readiness intentionally returns HTTP 503 with a structured ReadinessResponse when dependencies are down.
  if (response.status === 200 || response.status === 503) {
    const body = (await response.json()) as ReadinessResponse;
    if (body && typeof body.status === "string" && body.checks) {
      return { httpStatus: response.status, data: body };
    }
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
    signal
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
    signal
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
    signal
  );
}

async function postJson<TReq, TRes>(
  path: string,
  payload: TReq,
  baseUrl?: string
): Promise<TRes> {
  const url = `${normalizeBaseUrl(baseUrl)}${path}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      cache: "no-store",
      signal: controller.signal,
    });
    if (!response.ok) {
      const err = await parseErrorMessage(response);
      throw new ApiClientError(err.message, response.status, err.code);
    }
    return (await response.json()) as TRes;
  } catch (error) {
    if (error instanceof ApiClientError) throw error;
    if (error instanceof Error && error.name === "AbortError") {
      throw new ApiClientError("Backend request timed out or was cancelled", null, "timeout");
    }
    throw new ApiClientError("Unable to reach backend API", null, "network_error");
  } finally {
    clearTimeout(timer);
  }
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
    signal
  );
}

export async function fetchStations(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<GeoJsonFeatureCollectionResponse<StationProperties>> {
  return getJson<GeoJsonFeatureCollectionResponse<StationProperties>>(
    "/api/v1/geography/stations?limit=100",
    baseUrl,
    signal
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
    signal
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
    signal
  );
}

export async function uploadLgdCsv(
  payload: LgdCsvImportRequest,
  baseUrl?: string
): Promise<LgdReconciliationSummaryResponse> {
  return postJson<LgdCsvImportRequest, LgdReconciliationSummaryResponse>(
    "/api/v1/geography/reconciliation/lgd-csv",
    payload,
    baseUrl
  );
}

export async function submitReconciliationDecision(
  decisionId: number,
  payload: LgdDecisionActionRequest,
  baseUrl?: string
): Promise<LgdDecisionSummary> {
  return postJson<LgdDecisionActionRequest, LgdDecisionSummary>(
    `/api/v1/geography/reconciliation/decisions/${decisionId}`,
    payload,
    baseUrl
  );
}

export function getReconciliationReportUrl(
  format: "json" | "csv",
  baseUrl?: string
): string {
  return `${normalizeBaseUrl(baseUrl)}/api/v1/geography/reconciliation/report?format=${format}`;
}
