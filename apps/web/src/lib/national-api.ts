import { getJson, postJson } from "@/lib/api-client";
import { clientEnv } from "@/lib/env";
import type {
  AdminUnitDetailResponse,
  AdminUnitListResponse,
  DisasterTimelineResponse,
  HazardModelReadinessItem,
  HazardTaxonomyItem,
  HistoricalDisasterDetailResponse,
  HistoricalDisasterImageItem,
  HistoricalDisasterListResponse,
  HistoricalDisasterSummary,
  HistoricalIngestionJobResponse,
  NationalDataQualityResponse,
  NationalDatasetItem,
  NationalDigitalTwinLayerItem,
  NationalGeoJsonCollection,
  NationalOverviewResponse,
} from "@/types/national";

function toQuery(params: Record<string, string | number | boolean | undefined | null>): string {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") {
      qs.set(k, String(v));
    }
  }
  const s = qs.toString();
  return s ? `?${s}` : "";
}

export async function fetchNationalOverview(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<NationalOverviewResponse> {
  return getJson<NationalOverviewResponse>("/api/v1/national/overview", baseUrl, signal);
}

export async function fetchNationalAdminUnits(
  params: {
    q?: string;
    level?: string;
    parent_id?: number;
    state_name?: string;
    limit?: number;
    offset?: number;
  } = {},
  baseUrl?: string,
  signal?: AbortSignal
): Promise<AdminUnitListResponse> {
  return getJson<AdminUnitListResponse>(
    `/api/v1/national/geography/units${toQuery(params)}`,
    baseUrl,
    signal
  );
}

export async function fetchNationalAdminUnitDetail(
  unitId: number,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<AdminUnitDetailResponse> {
  return getJson<AdminUnitDetailResponse>(
    `/api/v1/national/geography/units/${unitId}`,
    baseUrl,
    signal
  );
}

export async function fetchNationalBoundaries(
  params: {
    level?: string;
    bbox?: string;
    parent_id?: number;
    state_name?: string;
    simplify_deg?: number;
    limit?: number;
  } = {},
  baseUrl?: string,
  signal?: AbortSignal
): Promise<NationalGeoJsonCollection> {
  return getJson<NationalGeoJsonCollection>(
    `/api/v1/national/geography/boundaries${toQuery(params)}`,
    baseUrl,
    signal
  );
}

export function buildNationalMvtTileUrl(level: "state" | "district", baseUrl?: string): string {
  const raw = (baseUrl ?? clientEnv.NEXT_PUBLIC_API_BASE_URL).replace(/\/+$/, "");
  return `${raw}/api/v1/national/geography/tiles/${level}/{z}/{x}/{y}.mvt`;
}

export async function fetchNationalHazards(
  category?: string,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<HazardTaxonomyItem[]> {
  return getJson<HazardTaxonomyItem[]>(
    `/api/v1/national/hazards${toQuery({ category })}`,
    baseUrl,
    signal
  );
}

export async function fetchNationalPredictionReadiness(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<HazardModelReadinessItem[]> {
  return getJson<HazardModelReadinessItem[]>(
    "/api/v1/national/predictions/readiness",
    baseUrl,
    signal
  );
}

export interface DisasterFilterParams {
  hazard_category?: string;
  hazard_id?: string;
  state_name?: string;
  district_name?: string;
  year_from?: number;
  year_to?: number;
  severity?: string;
  verification_status?: string;
  source_org?: string;
  q?: string;
  bbox?: string;
  has_images?: boolean;
  verified_images_only?: boolean;
  limit?: number;
  offset?: number;
}

export async function fetchHistoricalDisasters(
  params: DisasterFilterParams = {},
  baseUrl?: string,
  signal?: AbortSignal
): Promise<HistoricalDisasterListResponse> {
  return getJson<HistoricalDisasterListResponse>(
    `/api/v1/national/disasters${toQuery(params as Record<string, string | number>)}`,
    baseUrl,
    signal
  );
}

export async function fetchHistoricalDisastersGeoJson(
  params: DisasterFilterParams & { include_tracks?: boolean } = {},
  baseUrl?: string,
  signal?: AbortSignal
): Promise<NationalGeoJsonCollection> {
  return getJson<NationalGeoJsonCollection>(
    `/api/v1/national/disasters/geojson${toQuery(params as Record<string, string | number | boolean>)}`,
    baseUrl,
    signal
  );
}

export async function fetchDisasterTimeline(
  params: { hazard_category?: string; state_name?: string } = {},
  baseUrl?: string,
  signal?: AbortSignal
): Promise<DisasterTimelineResponse> {
  return getJson<DisasterTimelineResponse>(
    `/api/v1/national/disasters/timeline${toQuery(params)}`,
    baseUrl,
    signal
  );
}

export async function fetchHistoricalDisasterDetail(
  disasterId: string,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<HistoricalDisasterDetailResponse> {
  return getJson<HistoricalDisasterDetailResponse>(
    `/api/v1/national/disasters/${disasterId}`,
    baseUrl,
    signal
  );
}

export async function reviewHistoricalDisaster(
  disasterId: string,
  payload: { verification_status: string; confidence_level?: string; reason: string },
  baseUrl?: string
): Promise<HistoricalDisasterSummary> {
  return postJson<typeof payload, HistoricalDisasterSummary>(
    `/api/v1/national/disasters/${disasterId}/review`,
    payload,
    baseUrl
  );
}

export async function fetchNationalMapLayer(
  layerName: "rivers" | "lakes" | "roads" | "railroads" | "populated_places",
  bbox?: string,
  limit = 2000,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<NationalGeoJsonCollection> {
  return getJson<NationalGeoJsonCollection>(
    `/api/v1/national/map/layers/${layerName}${toQuery({ bbox, limit })}`,
    baseUrl,
    signal
  );
}

export async function stageDisasterImage(
  disasterId: string,
  payload: {
    filename: string;
    source_url: string;
    source_page_url?: string;
    original_source: string;
    publisher: string;
    caption: string;
    description?: string;
    image_type?: string;
    license: string;
    attribution: string;
  },
  baseUrl?: string
): Promise<HistoricalDisasterImageItem> {
  return postJson<typeof payload, HistoricalDisasterImageItem>(
    `/api/v1/national/disasters/${disasterId}/images`,
    payload,
    baseUrl
  );
}

export async function verifyDisasterImage(
  disasterId: string,
  imageId: string,
  payload: {
    verification_status: string;
    evidence_classification: string;
    evidence_confidence?: string;
    reason: string;
  },
  baseUrl?: string
): Promise<HistoricalDisasterImageItem> {
  return postJson<typeof payload, HistoricalDisasterImageItem>(
    `/api/v1/national/disasters/${disasterId}/images/${imageId}/verify`,
    payload,
    baseUrl
  );
}

export async function fetchNationalDataSources(
  params: { scope?: string; integration_status?: string } = {},
  baseUrl?: string,
  signal?: AbortSignal
): Promise<NationalDatasetItem[]> {
  return getJson<NationalDatasetItem[]>(
    `/api/v1/national/data-sources${toQuery(params)}`,
    baseUrl,
    signal
  );
}

export async function fetchNationalDataQuality(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<NationalDataQualityResponse> {
  return getJson<NationalDataQualityResponse>("/api/v1/national/data-quality", baseUrl, signal);
}

export async function fetchNationalDigitalTwinLayers(
  layerGroup?: string,
  baseUrl?: string,
  signal?: AbortSignal
): Promise<NationalDigitalTwinLayerItem[]> {
  return getJson<NationalDigitalTwinLayerItem[]>(
    `/api/v1/national/digital-twin/layers${toQuery({ layer_group: layerGroup })}`,
    baseUrl,
    signal
  );
}

export async function fetchIngestionJobs(
  baseUrl?: string,
  signal?: AbortSignal
): Promise<HistoricalIngestionJobResponse[]> {
  return getJson<HistoricalIngestionJobResponse[]>(
    "/api/v1/national/ingestion/jobs",
    baseUrl,
    signal
  );
}

export async function stageIngestionJob(
  payload: {
    source_name: string;
    filename: string;
    content_text: string;
    is_test_data?: boolean;
  },
  baseUrl?: string
): Promise<HistoricalIngestionJobResponse> {
  return postJson<typeof payload, HistoricalIngestionJobResponse>(
    "/api/v1/national/ingestion/jobs/stage",
    payload,
    baseUrl
  );
}

export async function publishIngestionJob(
  jobId: string,
  baseUrl?: string
): Promise<HistoricalIngestionJobResponse> {
  return postJson<Record<string, never>, HistoricalIngestionJobResponse>(
    `/api/v1/national/ingestion/jobs/${jobId}/publish`,
    {},
    baseUrl
  );
}

export async function rollbackIngestionJob(
  jobId: string,
  reason: string,
  baseUrl?: string
): Promise<HistoricalIngestionJobResponse> {
  return postJson<{ reason: string }, HistoricalIngestionJobResponse>(
    `/api/v1/national/ingestion/jobs/${jobId}/rollback`,
    { reason },
    baseUrl
  );
}

