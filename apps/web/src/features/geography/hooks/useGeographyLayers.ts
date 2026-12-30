"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiClientError,
  fetchDataSources,
  fetchDistricts,
  fetchLocalities,
  fetchRasters,
  fetchReconciliationDecisions,
  fetchReconciliationSummary,
  fetchRivers,
  fetchStations,
} from "@/lib/api-client";
import type {
  DataSourceSummary,
  GeoJsonFeatureCollectionResponse,
  LgdDecisionSummary,
  LgdReconciliationSummaryResponse,
  LocalitySummaryProperties,
  RasterDatasetSummary,
  RiverSegmentProperties,
  StationProperties,
} from "@/types/api";

export interface GeographyLayersState {
  loading: boolean;
  spatialError: string | null;
  secondaryWarnings: string[];
  lastSyncedUtc: string | null;
  districts: GeoJsonFeatureCollectionResponse | null;
  localities: GeoJsonFeatureCollectionResponse<LocalitySummaryProperties> | null;
  rivers: GeoJsonFeatureCollectionResponse<RiverSegmentProperties> | null;
  stations: GeoJsonFeatureCollectionResponse<StationProperties> | null;
  dataSources: DataSourceSummary[];
  rasters: RasterDatasetSummary[];
  reconciliationSummary: LgdReconciliationSummaryResponse | null;
  reviewQueue: LgdDecisionSummary[];
}

function getErrorMessage(reason: unknown, fallback: string): string {
  if (reason instanceof ApiClientError) return reason.message;
  if (reason instanceof Error) return reason.message;
  return fallback;
}

export function useGeographyLayers() {
  const [state, setState] = useState<GeographyLayersState>({
    loading: true,
    spatialError: null,
    secondaryWarnings: [],
    lastSyncedUtc: null,
    districts: null,
    localities: null,
    rivers: null,
    stations: null,
    dataSources: [],
    rasters: [],
    reconciliationSummary: null,
    reviewQueue: [],
  });

  const controllerRef = useRef<AbortController | null>(null);

  const loadGeography = useCallback(async () => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    const { signal } = controller;

    setState((prev) => ({
      ...prev,
      loading: true,
      spatialError: null,
      secondaryWarnings: [],
    }));

    const [
      distRes,
      locRes,
      rivRes,
      staRes,
      srcRes,
      rasRes,
      recRes,
      decRes,
    ] = await Promise.allSettled([
      fetchDistricts(undefined, signal),
      fetchLocalities({ limit: 2000, simplify_m: 40 }, undefined, signal),
      fetchRivers({ limit: 2500, hydrological_scope: "chandrapur_local" }, undefined, signal),
      fetchStations(undefined, signal),
      fetchDataSources(undefined, signal),
      fetchRasters(undefined, signal),
      fetchReconciliationSummary(undefined, signal),
      fetchReconciliationDecisions(
        { limit: 15, decision_status: "pending_review" },
        undefined,
        signal
      ),
    ]);

    if (signal.aborted) return;

    const criticalFailures = [distRes, locRes, rivRes, staRes].filter(
      (r): r is PromiseRejectedResult => r.status === "rejected"
    );

    const allSpatialFailed = criticalFailures.length === 4;
    const spatialError = allSpatialFailed
      ? getErrorMessage(
          criticalFailures[0]?.reason,
          "Failed to load Chandrapur geographical data from backend API."
        )
      : null;

    const secondaryWarnings: string[] = [];
    if (!allSpatialFailed) {
      if (distRes.status === "rejected") {
        secondaryWarnings.push(`District boundary unavailable: ${getErrorMessage(distRes.reason, "error")}`);
      }
      if (locRes.status === "rejected") {
        secondaryWarnings.push(`Locality polygons unavailable: ${getErrorMessage(locRes.reason, "error")}`);
      }
      if (rivRes.status === "rejected") {
        secondaryWarnings.push(`River network unavailable: ${getErrorMessage(rivRes.reason, "error")}`);
      }
      if (staRes.status === "rejected") {
        secondaryWarnings.push(`Stations unavailable: ${getErrorMessage(staRes.reason, "error")}`);
      }
    }
    if (srcRes.status === "rejected") {
      secondaryWarnings.push(`Data sources unavailable: ${getErrorMessage(srcRes.reason, "error")}`);
    }
    if (rasRes.status === "rejected") {
      secondaryWarnings.push(`Raster catalog unavailable: ${getErrorMessage(rasRes.reason, "error")}`);
    }
    if (recRes.status === "rejected") {
      secondaryWarnings.push(`Reconciliation summary unavailable: ${getErrorMessage(recRes.reason, "error")}`);
    }
    if (decRes.status === "rejected") {
      secondaryWarnings.push(`Review queue unavailable: ${getErrorMessage(decRes.reason, "error")}`);
    }

    setState((prev) => ({
      loading: false,
      spatialError,
      secondaryWarnings,
      lastSyncedUtc: allSpatialFailed ? prev.lastSyncedUtc : new Date().toISOString(),
      districts: distRes.status === "fulfilled" ? distRes.value : prev.districts,
      localities: locRes.status === "fulfilled" ? locRes.value : prev.localities,
      rivers: rivRes.status === "fulfilled" ? rivRes.value : prev.rivers,
      stations: staRes.status === "fulfilled" ? staRes.value : prev.stations,
      dataSources: srcRes.status === "fulfilled" ? srcRes.value : prev.dataSources,
      rasters: rasRes.status === "fulfilled" ? rasRes.value : prev.rasters,
      reconciliationSummary:
        recRes.status === "fulfilled" ? recRes.value : prev.reconciliationSummary,
      reviewQueue: decRes.status === "fulfilled" ? decRes.value.items : prev.reviewQueue,
    }));
  }, []);

  useEffect(() => {
    void loadGeography();
    return () => {
      controllerRef.current?.abort();
    };
  }, [loadGeography]);

  const updateReconciliationState = useCallback(
    (summary: LgdReconciliationSummaryResponse, queue?: LgdDecisionSummary[]) => {
      setState((prev) => ({
        ...prev,
        reconciliationSummary: summary,
        reviewQueue: queue ?? prev.reviewQueue,
      }));
    },
    []
  );

  return {
    ...state,
    reload: loadGeography,
    updateReconciliationState,
  };
}

