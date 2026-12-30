import { z } from "zod";

export const paginationMetaSchema = z.object({
  total: z.number(),
  limit: z.number(),
  offset: z.number(),
});

export const healthResponseSchema = z
  .object({
    status: z.literal("ok"),
    service: z.string(),
    version: z.string(),
    environment: z.string(),
    operational_mode: z.enum(["simulation", "pilot"]),
    emergency_number: z.string(),
    timestamp_utc: z.string(),
  })
  .passthrough();

export const dependencyCheckSchema = z
  .object({
    status: z.enum(["ok", "degraded", "unavailable"]),
    postgis_version: z.string().nullable(),
    detail: z.string().nullable(),
  })
  .passthrough();

export const readinessResponseSchema = z
  .object({
    status: z.enum(["ready", "degraded", "unavailable"]),
    service: z.string(),
    version: z.string(),
    timestamp_utc: z.string(),
    checks: z.record(dependencyCheckSchema),
  })
  .passthrough();

export const geoJsonFeatureCollectionSchema = z
  .object({
    type: z.literal("FeatureCollection"),
    features: z.array(z.unknown()),
    pagination: paginationMetaSchema,
    metadata: z.record(z.unknown()),
  })
  .passthrough();

export const lgdReconciliationSummarySchema = z
  .object({
    latest_run_id: z.string().nullable(),
    lgd_reference_status: z.string(),
    total_locality_polygons: z.number(),
    unnamed_polygons_count: z.number(),
    confirmed_lgd_count: z.number(),
    unreconciled_count: z.number(),
  })
  .passthrough();

export const lgdDecisionListSchema = z
  .object({
    items: z.array(z.unknown()),
    pagination: paginationMetaSchema,
  })
  .passthrough();

export const localityDetailSchema = z
  .object({
    id: z.number(),
    name: z.string(),
    locality_type: z.string(),
    reconciliation_status: z.string(),
    area_sq_km: z.number(),
    centroid_lat: z.number(),
    centroid_lon: z.number(),
    features: z.array(z.unknown()),
  })
  .passthrough();

export const weatherObservationItemSchema = z
  .object({
    id: z.string(),
    observation_date: z.string(),
    locality_id: z.number().nullable(),
    locality_name: z.string().nullable(),
    value_mm: z.number().nullable(),
    source_dataset: z.string(),
    grid_coverage_fraction: z.number().nullable(),
    validation_status: z.string(),
  })
  .passthrough();

export const rainfallListResponseSchema = z
  .object({
    items: z.array(weatherObservationItemSchema),
    pagination: paginationMetaSchema,
  })
  .passthrough();

export const hydrometeorologyAvailabilitySchema = z
  .object({
    rainfall: z.object({
      localities_with_data: z.number(),
      total_observations: z.number(),
    }),
    hydrological: z.object({
      total_stations: z.number(),
      stations_with_observations: z.number(),
    }),
    flood_events: z.object({
      total_events: z.number(),
      events_with_evidence: z.number(),
    }),
    satellite: z.object({
      scenes_available: z.number(),
      scenes_with_flood_extents: z.number(),
    }),
  })
  .passthrough();

export const trainingReadinessSchema = z
  .object({
    status: z.string(),
    can_train_supervised_model: z.boolean(),
    feature_schema_version: z.string(),
    localities_total: z.number(),
    localities_with_static_terrain: z.number(),
    localities_with_hand: z.number(),
    flood_events_total: z.number(),
    verified_events_with_dates: z.number(),
    weather_observations_total: z.number(),
    hydrological_observations_total: z.number(),
    satellite_scenes_total: z.number(),
    label_counts: z.record(z.number()),
    blockers: z.array(z.string()),
    available_capabilities: z.array(z.string()),
  })
  .passthrough();

export const predictionModelRunListSchema = z
  .object({
    items: z.array(z.unknown()),
    supported_model_families: z.array(z.string()),
  })
  .passthrough();

export const floodEventListSchema = z
  .object({
    items: z.array(z.unknown()),
    pagination: paginationMetaSchema,
  })
  .passthrough();

export const eventPredictionsSchema = z
  .object({
    flood_event_id: z.string().nullable(),
    event_name: z.string().nullable(),
    model_run: z.unknown().nullable(),
    risk_distribution: z.record(z.number()),
    readiness_status: z.string(),
    blockers: z.array(z.string()),
    items: z.array(z.unknown()),
    pagination: paginationMetaSchema,
  })
  .passthrough();

export const digitalTwinStateSchema = z
  .object({
    district_name: z.string(),
    storage_crs: z.string(),
    output_crs: z.string(),
    selected_event_id: z.string().nullable(),
    selected_event_name: z.string().nullable(),
    layers: z.array(z.unknown()),
    hydraulic_readiness: z.record(z.unknown()),
    recent_simulation_runs: z.array(z.unknown()),
  })
  .passthrough();

export const digitalTwinOverlaySchema = z
  .object({
    type: z.literal("FeatureCollection"),
    features: z.array(z.unknown()),
    pagination: paginationMetaSchema,
    metadata: z.record(z.unknown()),
  })
  .passthrough();

export const digitalTwinLocalityDossierSchema = z
  .object({
    locality_id: z.number(),
    name: z.string(),
    locality_type: z.string(),
    reconciliation_status: z.string(),
    is_identity_unverified: z.boolean(),
    terrain_metrics: z.record(z.number().nullable()),
    landcover_metrics: z.record(z.number().nullable()),
    river_proximity: z.record(z.number().nullable()),
    evidence_separation_notes: z.array(z.string()),
  })
  .passthrough();

export const digitalTwinTimelineSchema = z
  .object({
    flood_event_id: z.string(),
    event_name: z.string(),
    snapshot_count: z.number(),
    snapshots: z.array(z.unknown()),
    empty_reason: z.string().nullable(),
  })
  .passthrough();

