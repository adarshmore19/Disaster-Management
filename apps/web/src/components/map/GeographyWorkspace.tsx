"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { DownloadIcon, RefreshIcon } from "@/components/Icons";
import {
  ChandrapurMapCanvas,
  type MapLayerVisibility,
} from "@/components/map/ChandrapurMapCanvas";
import {
  ApiClientError,
  fetchDataSources,
  fetchDistricts,
  fetchLocalities,
  fetchLocalityDetail,
  fetchRasters,
  fetchReconciliationDecisions,
  fetchReconciliationSummary,
  fetchRivers,
  fetchStations,
  getReconciliationReportUrl,
  submitReconciliationDecision,
  uploadLgdCsv,
} from "@/lib/api-client";
import type {
  DataSourceSummary,
  GeoJsonFeatureCollectionResponse,
  LgdDecisionSummary,
  LgdReconciliationSummaryResponse,
  LocalityDetailResponse,
  LocalityFeatureItem,
  LocalitySummaryProperties,
  RasterDatasetSummary,
  RiverSegmentProperties,
  StationProperties,
} from "@/types/api";

const LANDCOVER_LABELS: Array<[string, string]> = [
  ["landcover_cropland_frac", "Cropland (40)"],
  ["landcover_tree_cover_frac", "Tree Cover (10)"],
  ["landcover_grassland_frac", "Grassland (30)"],
  ["landcover_shrubland_frac", "Shrubland (20)"],
  ["landcover_water_frac", "Permanent Water (80)"],
  ["landcover_builtup_frac", "Built-up (50)"],
  ["landcover_bare_sparse_frac", "Bare / Sparse (60)"],
  ["landcover_wetland_frac", "Wetland (90)"],
];

function findFeature(
  features: LocalityFeatureItem[] | undefined,
  name: string
): LocalityFeatureItem | undefined {
  return features?.find((f) => f.feature_name === name);
}

export function GeographyWorkspace() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [districts, setDistricts] = useState<GeoJsonFeatureCollectionResponse | null>(null);
  const [localities, setLocalities] =
    useState<GeoJsonFeatureCollectionResponse<LocalitySummaryProperties> | null>(null);
  const [rivers, setRivers] =
    useState<GeoJsonFeatureCollectionResponse<RiverSegmentProperties> | null>(null);
  const [stations, setStations] =
    useState<GeoJsonFeatureCollectionResponse<StationProperties> | null>(null);
  const [dataSources, setDataSources] = useState<DataSourceSummary[]>([]);
  const [rasters, setRasters] = useState<RasterDatasetSummary[]>([]);
  const [reconciliationSummary, setReconciliationSummary] =
    useState<LgdReconciliationSummaryResponse | null>(null);
  const [reviewQueue, setReviewQueue] = useState<LgdDecisionSummary[]>([]);

  const [visibility, setVisibility] = useState<MapLayerVisibility>({
    osmBasemap: false,
    district: true,
    localities: true,
    unassignedHighlight: true,
    riversAttributed: true,
    riversUnclassified: true,
    stations: true,
  });

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedLocalityId, setSelectedLocalityId] = useState<number | null>(null);
  const [selectedDetail, setSelectedDetail] = useState<LocalityDetailResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);

  const [lgdUploadStatus, setLgdUploadStatus] = useState<string | null>(null);
  const [lgdUploading, setLgdUploading] = useState(false);
  const [decisionBusyId, setDecisionBusyId] = useState<number | null>(null);

  const loadGeography = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const [distRes, locRes, rivRes, staRes, srcRes, rasRes, recRes, decRes] = await Promise.all([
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
      if (signal?.aborted) return;
      setDistricts(distRes);
      setLocalities(locRes);
      setRivers(rivRes);
      setStations(staRes);
      setDataSources(srcRes);
      setRasters(rasRes);
      setReconciliationSummary(recRes);
      setReviewQueue(decRes.items);
    } catch (err) {
      if (signal?.aborted) return;
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load Chandrapur geographical data from backend API."
      );
    } finally {
      if (!signal?.aborted) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadGeography(controller.signal);
    return () => controller.abort();
  }, [loadGeography]);

  const handleSelectLocality = useCallback(async (localityId: number) => {
    setSelectedLocalityId(localityId);
    setDetailLoading(true);
    setDetailError(null);
    try {
      const detail = await fetchLocalityDetail(localityId);
      setSelectedDetail(detail);
    } catch (err) {
      setDetailError(
        err instanceof ApiClientError
          ? err.message
          : "Unable to load selected locality polygon details."
      );
      setSelectedDetail(null);
    } finally {
      setDetailLoading(false);
    }
  }, []);

  const handleLgdFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLgdUploading(true);
    setLgdUploadStatus(null);
    try {
      const text = await file.text();
      const updated = await uploadLgdCsv({
        file_name: file.name,
        csv_content: text,
        apply_exact_matches: false,
        created_by: "console_operator",
      });
      setReconciliationSummary(updated);
      const decRes = await fetchReconciliationDecisions({
        limit: 15,
        decision_status: "pending_review",
      });
      setReviewQueue(decRes.items);
      setLgdUploadStatus(
        `Validated ${file.name}: ${updated.exact_matches} exact, ${updated.probable_matches} probable, ${updated.ambiguous_matches} ambiguous, ${updated.unmatched_localities} unmatched.`
      );
    } catch (err) {
      setLgdUploadStatus(
        err instanceof ApiClientError ? `Validation failed: ${err.message}` : "LGD upload failed."
      );
    } finally {
      setLgdUploading(false);
      e.target.value = "";
    }
  };

  const handleDecisionAction = async (
    decision: LgdDecisionSummary,
    action: "confirm" | "reject"
  ) => {
    setDecisionBusyId(decision.id);
    try {
      await submitReconciliationDecision(decision.id, {
        action,
        decided_by: "console_operator",
        lgd_code: action === "confirm" ? decision.candidate_lgd_code : null,
        note: `Operator ${action} via console review`,
      });
      const [recRes, decRes] = await Promise.all([
        fetchReconciliationSummary(),
        fetchReconciliationDecisions({ limit: 15, decision_status: "pending_review" }),
      ]);
      setReconciliationSummary(recRes);
      setReviewQueue(decRes.items);
      if (selectedLocalityId === decision.locality_id) {
        void handleSelectLocality(decision.locality_id);
      }
    } catch (err) {
      setLgdUploadStatus(
        err instanceof ApiClientError ? err.message : "Failed to save manual decision."
      );
    } finally {
      setDecisionBusyId(null);
    }
  };

  const filteredLocalities = useMemo(() => {
    const items = localities?.features ?? [];
    const q = searchQuery.trim().toLowerCase();
    if (!q) return items.slice(0, 60);
    return items
      .filter((f) => {
        const p = f.properties;
        return (
          p.name.toLowerCase().includes(q) ||
          (p.sub_district_name?.toLowerCase().includes(q) ?? false) ||
          (p.census_2011_code?.includes(q) ?? false)
        );
      })
      .slice(0, 60);
  }, [localities, searchQuery]);

  const riverStats = useMemo(() => {
    const feats = rivers?.features ?? [];
    let attributed = 0;
    let unclassified = 0;
    for (const f of feats) {
      if (f.properties.river_system) attributed += 1;
      else unclassified += 1;
    }
    return { total: feats.length, attributed, unclassified };
  }, [rivers]);

  const isFullyReconciled =
    reconciliationSummary !== null &&
    reconciliationSummary.unreconciled_count === 0 &&
    reconciliationSummary.confirmed_lgd_count > 0;
  const localityPluralLabel = isFullyReconciled ? "Reconciled Villages" : "Locality polygons";

  const toggleLayer = (key: keyof MapLayerVisibility) => {
    setVisibility((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const demCoverage = findFeature(selectedDetail?.features, "dem_valid_pixel_ratio");
  const elevMean = findFeature(selectedDetail?.features, "elevation_mean_m");
  const elevMin = findFeature(selectedDetail?.features, "elevation_min_m");
  const elevMax = findFeature(selectedDetail?.features, "elevation_max_m");
  const elevRange = findFeature(selectedDetail?.features, "elevation_range_m");
  const slopeMean = findFeature(selectedDetail?.features, "slope_mean_deg");
  const lowElevFrac = findFeature(selectedDetail?.features, "low_elevation_fraction");
  const distClassifiedRiver = findFeature(
    selectedDetail?.features,
    "dist_nearest_classified_river_m"
  );
  const distMainstemRiver = findFeature(selectedDetail?.features, "dist_nearest_mainstem_river_m");
  const wcCoverage = findFeature(selectedDetail?.features, "worldcover_valid_pixel_ratio");

  const worldcoverItems = useMemo(() => {
    if (!selectedDetail?.features) return [];
    return LANDCOVER_LABELS.map(([key, label]) => ({
      key,
      label,
      metric: findFeature(selectedDetail.features, key),
    })).filter((item) => item.metric !== undefined && item.metric.feature_value > 0);
  }, [selectedDetail]);

  const worldcoverSum = useMemo(() => {
    if (!selectedDetail?.features) return 0;
    return LANDCOVER_LABELS.reduce((acc, [key]) => {
      const m = findFeature(selectedDetail.features, key);
      return acc + (m?.feature_value ?? 0);
    }, 0);
  }, [selectedDetail]);

  return (
    <div className="space-y-5">
      <section
        aria-labelledby="gis-map-heading"
        className="animate-panel-reveal rounded border border-line bg-surface p-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-3">
          <div>
            <h2 id="gis-map-heading" className="text-sm font-semibold text-ink">
              Chandrapur GIS Operations Map (Phase 1.2 Data Quality &amp; Features)
            </h2>
            <p className="mt-0.5 text-xs text-ink-muted">
              Storage CRS: <code className="font-mono text-ink">EPSG:32644</code> · GeoJSON
              output: <code className="font-mono text-ink">EPSG:4326</code> · No flood-risk scores
              or ML predictions displayed.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void loadGeography()}
            disabled={loading}
            className="control-press inline-flex min-h-[34px] items-center gap-1.5 rounded border border-line-strong bg-surface-raised px-3 py-1 text-xs font-medium text-ink hover:border-accent disabled:opacity-60"
          >
            <RefreshIcon className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            <span>{loading ? "Loading..." : "Reload GIS Layers"}</span>
          </button>
        </div>

        {error ? (
          <div
            role="alert"
            className="mt-3 rounded border border-[var(--danger-border)] bg-[var(--danger-bg)] p-3.5 text-sm text-[var(--danger-fg)]"
          >
            {error}
          </div>
        ) : (
          <>
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-[3px] border border-line bg-surface-muted px-3 py-2 text-xs">
              <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                Layers
              </span>
              {(
                [
                  ["district", "District Boundary"],
                  ["localities", `${localityPluralLabel} (${localities?.pagination.total ?? 0})`],
                  [
                    "unassignedHighlight",
                    `Highlight Unnamed/Unassigned (${reconciliationSummary?.unnamed_polygons_count ?? 0})`,
                  ],
                  ["riversAttributed", `Attributed Rivers (${riverStats.attributed})`],
                  ["riversUnclassified", `Unclassified Rivers (${riverStats.unclassified})`],
                  ["stations", "Verified Stations"],
                  ["osmBasemap", "OSM Reference Tiles (External)"],
                ] as Array<[keyof MapLayerVisibility, string]>
              ).map(([key, label]) => (
                <label
                  key={key}
                  className="inline-flex min-h-[28px] cursor-pointer items-center gap-1.5 select-none"
                >
                  <input
                    type="checkbox"
                    checked={visibility[key]}
                    onChange={() => toggleLayer(key)}
                    className="h-3.5 w-3.5 rounded-[2px] border-line-strong accent-[var(--accent)]"
                  />
                  <span className="text-ink">{label}</span>
                </label>
              ))}
            </div>

            <div className="mt-3 grid grid-cols-1 gap-4 xl:grid-cols-12">
              <div className="xl:col-span-8 space-y-2.5">
                {loading && !localities ? (
                  <div className="flex h-[420px] items-center justify-center rounded border border-line bg-surface-muted text-sm text-ink-muted sm:h-[540px]">
                    Loading Chandrapur vector layers from PostGIS...
                  </div>
                ) : (
                  <ChandrapurMapCanvas
                    districts={districts}
                    localities={localities}
                    rivers={rivers}
                    stations={stations}
                    visibility={visibility}
                    selectedLocalityId={selectedLocalityId}
                    onSelectLocality={(id) => void handleSelectLocality(id)}
                  />
                )}

                <div
                  aria-label="Map legend"
                  className="flex flex-wrap items-center gap-x-4 gap-y-1.5 rounded-[3px] border border-line bg-surface-raised px-3 py-2 text-[11px] text-ink-muted"
                >
                  <span className="font-mono font-semibold uppercase tracking-wider text-ink">
                    Legend
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-3 w-3 border-2 border-ink bg-transparent" />
                    District
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-3 w-3 border border-line-strong bg-surface-muted" />
                    Locality polygon (neutral)
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-3 w-3 border border-[var(--warn-border)] bg-[var(--warn-bg)]" />
                    Unnamed / unassigned
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-1 w-4 bg-[#1d4ed8] dark:bg-[#60a5fa]" />
                    Wardha
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-1 w-4 bg-[#0f766e] dark:bg-[#2dd4bf]" />
                    Wainganga
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-1 w-4 bg-[#4338ca] dark:bg-[#818cf8]" />
                    Pranhita
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-0.5 w-4 border-b-2 border-dashed border-ink-muted" />
                    Unclassified HydroRIVERS (name unverified)
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-2.5 w-2.5 rounded-full bg-[var(--danger-border)]" />
                    Verified CWC station
                  </span>
                </div>
              </div>

              <aside
                aria-labelledby="village-info-heading"
                className="xl:col-span-4 flex flex-col gap-3"
              >
                <div className="rounded border border-line bg-surface-raised p-3.5">
                  <div className="flex items-center justify-between gap-2 border-b border-line pb-2">
                    <h3 id="village-info-heading" className="text-xs font-semibold uppercase tracking-wide text-ink">
                      Locality Polygon Inspector
                    </h3>
                    {reconciliationSummary && (
                      <span className="rounded-[2px] border border-[var(--warn-border)] bg-[var(--warn-bg)] px-1.5 py-0.5 font-mono text-[10px] tabular-nums text-[var(--warn-fg)]">
                        {reconciliationSummary.confirmed_lgd_count}/
                        {reconciliationSummary.total_locality_polygons} LGD confirmed
                      </span>
                    )}
                  </div>

                  {detailLoading && (
                    <p className="mt-2.5 text-xs text-ink-muted">Loading locality attributes...</p>
                  )}
                  {detailError && (
                    <p role="alert" className="mt-2.5 text-xs text-[var(--danger-fg)]">
                      {detailError}
                    </p>
                  )}
                  {!detailLoading && !detailError && !selectedDetail && (
                    <p className="mt-2.5 text-xs leading-relaxed text-ink-muted">
                      Select a locality polygon on the map or directory below to inspect Census/LGD
                      reconciliation status, Copernicus DEM terrain, river proximity, and ESA
                      WorldCover features.
                    </p>
                  )}

                  {selectedDetail && (
                    <div className="animate-panel-reveal mt-2.5 space-y-2.5 text-xs">
                      <dl className="space-y-1">
                        <div className="flex justify-between gap-2">
                          <dt className="text-ink-muted">Polygon Name</dt>
                          <dd className="text-right font-semibold text-ink">
                            {selectedDetail.name}
                          </dd>
                        </div>
                        <div className="flex justify-between gap-2">
                          <dt className="text-ink-muted">Taluka</dt>
                          <dd className="text-ink">
                            {selectedDetail.sub_district_name ?? "Unknown"}
                          </dd>
                        </div>
                        <div className="flex justify-between gap-2">
                          <dt className="text-ink-muted">Polygon Class</dt>
                          <dd className="font-mono text-ink">{selectedDetail.locality_type}</dd>
                        </div>
                        <div className="flex justify-between gap-2">
                          <dt className="text-ink-muted">Census 2011</dt>
                          <dd className="font-mono tabular-nums text-ink">
                            {selectedDetail.census_2011_code ?? "None"}
                          </dd>
                        </div>
                        <div className="flex justify-between gap-2">
                          <dt className="text-ink-muted">LGD Code</dt>
                          <dd className="font-mono tabular-nums text-ink">
                            {selectedDetail.lgd_code ?? "Unreconciled (NULL)"}
                          </dd>
                        </div>
                        <div className="flex justify-between gap-2">
                          <dt className="text-ink-muted">Reconciliation</dt>
                          <dd className="font-mono text-[var(--warn-fg)]">
                            {selectedDetail.reconciliation_status}
                          </dd>
                        </div>
                        <div className="flex justify-between gap-2">
                          <dt className="text-ink-muted">Area (EPSG:32644)</dt>
                          <dd className="font-mono tabular-nums text-ink">
                            {selectedDetail.area_sq_km.toFixed(3)} km²
                          </dd>
                        </div>
                      </dl>

                      <div className="rounded-[3px] border border-line bg-surface p-2.5">
                        <div className="flex items-center justify-between border-b border-line pb-1">
                          <h4 className="font-semibold text-ink">Terrain &amp; River Proximity</h4>
                          <span className="font-mono text-[10px] text-ink-muted">
                            {demCoverage ? demCoverage.validity_status : "uncomputed"}
                          </span>
                        </div>
                        {elevMean ? (
                          <dl className="mt-1.5 space-y-1 tabular-nums">
                            <div className="flex justify-between">
                              <dt className="text-ink-muted">Elevation Mean / Range</dt>
                              <dd className="font-mono text-ink">
                                {elevMean.feature_value.toFixed(1)} m (
                                {elevMin?.feature_value.toFixed(0)}–
                                {elevMax?.feature_value.toFixed(0)} m, Δ
                                {elevRange?.feature_value.toFixed(1)} m)
                              </dd>
                            </div>
                            <div className="flex justify-between">
                              <dt className="text-ink-muted">Mean Slope (30m DEM)</dt>
                              <dd className="font-mono text-ink">
                                {slopeMean?.feature_value.toFixed(2) ?? "—"}°
                              </dd>
                            </div>
                            <div className="flex justify-between">
                              <dt className="text-ink-muted">Band ≤190 m MSL</dt>
                              <dd className="font-mono text-ink">
                                {lowElevFrac
                                  ? `${(lowElevFrac.feature_value * 100).toFixed(1)}%`
                                  : "—"}
                              </dd>
                            </div>
                            <div className="flex justify-between">
                              <dt className="text-ink-muted">Dist. Attributed River</dt>
                              <dd className="font-mono text-ink">
                                {distClassifiedRiver
                                  ? `${(distClassifiedRiver.feature_value / 1000).toFixed(2)} km`
                                  : "—"}
                              </dd>
                            </div>
                            <div className="flex justify-between">
                              <dt className="text-ink-muted">Dist. Mainstem</dt>
                              <dd className="font-mono text-ink">
                                {distMainstemRiver
                                  ? `${(distMainstemRiver.feature_value / 1000).toFixed(2)} km`
                                  : "—"}
                              </dd>
                            </div>
                            <p className="pt-1 text-[10px] text-ink-muted">
                              Physical elevation &amp; planar distance only; not a flood-risk
                              score. DEM coverage:{" "}
                              {demCoverage ? `${(demCoverage.feature_value * 100).toFixed(1)}%` : "—"}.
                            </p>
                          </dl>
                        ) : (
                          <p className="mt-1 text-[11px] text-ink-muted">
                            No valid DEM pixels inside polygon.
                          </p>
                        )}
                      </div>

                      <div className="rounded-[3px] border border-line bg-surface p-2.5">
                        <div className="flex items-center justify-between border-b border-line pb-1">
                          <h4 className="font-semibold text-ink">ESA WorldCover 2021 (10m)</h4>
                          <span className="font-mono text-[10px] tabular-nums text-ink-muted">
                            {wcCoverage
                              ? `${(wcCoverage.feature_value * 100).toFixed(1)}% (${wcCoverage.validity_status})`
                              : "uncomputed"}
                          </span>
                        </div>
                        {worldcoverItems.length > 0 ? (
                          <dl className="mt-1.5 space-y-1 tabular-nums">
                            {worldcoverItems.map((item) => (
                              <div key={item.key} className="flex justify-between">
                                <dt className="text-ink-muted">{item.label}</dt>
                                <dd className="font-mono text-ink">
                                  {((item.metric?.feature_value ?? 0) * 100).toFixed(1)}%
                                </dd>
                              </div>
                            ))}
                            <div className="flex justify-between border-t border-line pt-1 text-[10px] text-ink-muted">
                              <span>Valid-pixel class sum</span>
                              <span className="font-mono">{(worldcoverSum * 100).toFixed(1)}%</span>
                            </div>
                          </dl>
                        ) : (
                          <p className="mt-1 text-[11px] text-ink-muted">
                            Land-cover proportions unavailable.
                          </p>
                        )}
                      </div>

                      {selectedDetail.is_duplicate_name_in_taluka && (
                        <div className="rounded-[3px] border border-[var(--warn-border)] bg-[var(--warn-bg)] p-2 text-[11px] text-[var(--warn-fg)]">
                          Duplicate name detected in same taluka; preserved separately without
                          merging.
                        </div>
                      )}
                      {selectedDetail.geometry_repair_note && (
                        <div className="rounded-[3px] border border-[var(--warn-border)] bg-[var(--warn-bg)] p-2 text-[11px] text-[var(--warn-fg)]">
                          {selectedDetail.geometry_repair_note}
                        </div>
                      )}
                      <div className="border-t border-line pt-2 text-[11px] text-ink-muted">
                        Boundary: {selectedDetail.source.provider} ({selectedDetail.source.license})
                      </div>
                    </div>
                  )}
                </div>

                <div className="rounded border border-line bg-surface-raised p-3.5">
                  <label
                    htmlFor="village-search"
                    className="block text-xs font-semibold uppercase tracking-wide text-ink"
                  >
                    Search {localityPluralLabel} ({localities?.pagination.total ?? 0})
                  </label>
                  <input
                    id="village-search"
                    type="search"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Filter by polygon name, taluka, or Census code..."
                    className="mt-2 w-full rounded-[3px] border border-line-strong bg-surface px-2.5 py-1.5 text-xs text-ink placeholder:text-ink-muted"
                  />
                  <ul
                    aria-label="Chandrapur locality polygon directory"
                    className="mt-2 max-h-56 divide-y divide-line overflow-y-auto rounded-[3px] border border-line bg-surface"
                  >
                    {filteredLocalities.map((loc) => {
                      const isSelected = loc.properties.id === selectedLocalityId;
                      return (
                        <li key={loc.properties.id}>
                          <button
                            type="button"
                            onClick={() => void handleSelectLocality(loc.properties.id)}
                            className={`control-press flex min-h-[36px] w-full items-center justify-between px-2.5 py-1.5 text-left text-xs ${
                              isSelected
                                ? "border-l-2 border-l-accent bg-[var(--info-bg)] font-semibold text-ink"
                                : "text-ink hover:bg-surface-muted"
                            }`}
                          >
                            <span className="truncate pr-2">
                              {loc.properties.name}{" "}
                              <span className="text-[11px] font-normal text-ink-muted">
                                ({loc.properties.sub_district_name ?? "Unknown"})
                              </span>
                            </span>
                            <span className="shrink-0 font-mono text-[11px] tabular-nums text-ink-muted">
                              {loc.properties.census_2011_code ?? "—"}
                            </span>
                          </button>
                        </li>
                      );
                    })}
                    {filteredLocalities.length === 0 && (
                      <li className="px-3 py-3 text-center text-xs text-ink-muted">
                        No matching locality polygons loaded.
                      </li>
                    )}
                  </ul>
                </div>
              </aside>
            </div>
          </>
        )}
      </section>

      <section
        aria-labelledby="reconciliation-heading"
        className="rounded border border-line bg-surface p-4"
      >
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-3">
          <div>
            <h2 id="reconciliation-heading" className="text-sm font-semibold text-ink">
              Administrative LGD Reconciliation Desk
            </h2>
            <p className="mt-0.5 text-xs text-ink-muted">
              Not every DataMeet polygon is a confirmed Census/LGD village (73 unnamed polygons, 7
              duplicate Census codes, 45 duplicate name/taluka groups). Official LGD download is
              CAPTCHA-gated; upload an operator-exported LGD CSV below.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <a
              href={getReconciliationReportUrl("json")}
              download="chandrapur_reconciliation_report.json"
              className="control-press inline-flex min-h-[34px] items-center gap-1.5 rounded border border-line-strong bg-surface-raised px-2.5 py-1 text-xs font-medium text-ink hover:border-accent"
            >
              <DownloadIcon className="h-3.5 w-3.5 text-accent" />
              <span>Download Report (JSON)</span>
            </a>
            <a
              href={getReconciliationReportUrl("csv")}
              download="chandrapur_reconciliation_report.csv"
              className="control-press inline-flex min-h-[34px] items-center gap-1.5 rounded border border-line-strong bg-surface-raised px-2.5 py-1 text-xs font-medium text-ink hover:border-accent"
            >
              <DownloadIcon className="h-3.5 w-3.5 text-accent" />
              <span>Download Report (CSV)</span>
            </a>
          </div>
        </div>

        {reconciliationSummary && (
          <div className="mt-3 grid grid-cols-2 gap-2.5 text-xs sm:grid-cols-3 lg:grid-cols-6">
            <div className="rounded-[3px] border border-line border-l-2 border-l-[var(--warn-border)] bg-surface-raised p-2.5">
              <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                Reference State
              </div>
              <div className="mt-0.5 break-all font-mono text-[11px] font-semibold text-[var(--warn-fg)]">
                {reconciliationSummary.lgd_reference_status}
              </div>
            </div>
            <div className="rounded-[3px] border border-line bg-surface-raised p-2.5">
              <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                Locality Polygons
              </div>
              <div className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-ink">
                {reconciliationSummary.total_locality_polygons}
              </div>
            </div>
            <div className="rounded-[3px] border border-line bg-surface-raised p-2.5">
              <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                Confirmed LGD
              </div>
              <div className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-ink">
                {reconciliationSummary.confirmed_lgd_count}
              </div>
            </div>
            <div className="rounded-[3px] border border-line bg-surface-raised p-2.5">
              <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                Unreconciled
              </div>
              <div className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-[var(--warn-fg)]">
                {reconciliationSummary.unreconciled_count}
              </div>
            </div>
            <div className="rounded-[3px] border border-line bg-surface-raised p-2.5">
              <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                Unnamed Polygons
              </div>
              <div className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-ink">
                {reconciliationSummary.unnamed_polygons_count}
              </div>
            </div>
            <div className="rounded-[3px] border border-line bg-surface-raised p-2.5">
              <div className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                Dup Census / Name
              </div>
              <div className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-ink">
                {reconciliationSummary.duplicate_census_code_count} /{" "}
                {reconciliationSummary.duplicate_name_in_taluka_count}
              </div>
            </div>
          </div>
        )}

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-[3px] border border-line bg-surface-raised p-3 text-xs">
          <div>
            <label htmlFor="lgd-csv-input" className="font-semibold text-ink">
              Upload Official LGD Village CSV (UTF-8)
            </label>
            <p className="text-[11px] text-ink-muted">
              Validates headers &amp; classifies matches into exact / probable / ambiguous /
              unmatched queues without silent merges.
            </p>
          </div>
          <input
            id="lgd-csv-input"
            type="file"
            accept=".csv,text/csv"
            disabled={lgdUploading}
            onChange={(e) => void handleLgdFileUpload(e)}
            className="text-xs text-ink-muted file:mr-2 file:rounded-[3px] file:border file:border-line-strong file:bg-surface-muted file:px-2.5 file:py-1 file:text-xs file:font-medium file:text-ink"
          />
        </div>
        {lgdUploadStatus && (
          <p className="mt-2 text-xs font-medium text-ink">{lgdUploadStatus}</p>
        )}

        {reviewQueue.some((d) => d.candidate_lgd_code !== null) && (
          <div className="mt-3 overflow-x-auto rounded-[3px] border border-line bg-surface-raised">
            <h3 className="border-b border-line bg-surface-muted px-3 py-2 text-xs font-semibold uppercase tracking-wide text-ink">
              Pending Operator Confirmation Candidates
            </h3>
            <table className="min-w-full divide-y divide-line text-xs">
              <thead className="bg-surface text-left font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                <tr>
                  <th className="px-3 py-2">Locality</th>
                  <th className="px-3 py-2">Category / Rule</th>
                  <th className="px-3 py-2">Candidate LGD</th>
                  <th className="px-3 py-2">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {reviewQueue
                  .filter((d) => d.candidate_lgd_code !== null)
                  .map((dec) => (
                    <tr key={dec.id} className="hover:bg-surface">
                      <td className="px-3 py-2 text-ink">
                        {dec.locality_name} ({dec.sub_district_name ?? "—"})
                      </td>
                      <td className="px-3 py-2 font-mono text-[11px] text-ink-muted">
                        {dec.match_category} · {dec.matching_rule}
                      </td>
                      <td className="px-3 py-2 font-mono tabular-nums text-ink">
                        {dec.candidate_lgd_code} ({dec.candidate_village_name ?? ""})
                      </td>
                      <td className="px-3 py-2 space-x-2">
                        <button
                          type="button"
                          disabled={decisionBusyId === dec.id}
                          onClick={() => void handleDecisionAction(dec, "confirm")}
                          className="control-press rounded-[3px] border border-[var(--ok-border)] bg-[var(--ok-bg)] px-2.5 py-1 text-[11px] font-medium text-[var(--ok-fg)]"
                        >
                          Confirm
                        </button>
                        <button
                          type="button"
                          disabled={decisionBusyId === dec.id}
                          onClick={() => void handleDecisionAction(dec, "reject")}
                          className="control-press rounded-[3px] border border-[var(--danger-border)] bg-[var(--danger-bg)] px-2.5 py-1 text-[11px] font-medium text-[var(--danger-fg)]"
                        >
                          Reject
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section
          aria-labelledby="stations-heading"
          className="rounded border border-line bg-surface p-4"
        >
          <h2 id="stations-heading" className="text-sm font-semibold text-ink">
            Monitoring Station Quality &amp; Provenance
          </h2>
          <p className="mt-1 text-xs text-ink-muted">
            Unverified stations retain <code className="font-mono text-ink">NULL</code> coordinates
            and are intentionally omitted from map markers. Live telemetry not yet ingested.
          </p>
          <div className="mt-3 space-y-2">
            {(stations?.features ?? []).map((st) => {
              const p = st.properties;
              const verified = p.verification_status === "verified_cwc";
              return (
                <div
                  key={p.station_code}
                  className={`rounded-[3px] border border-line border-l-2 bg-surface-raised p-3 text-xs ${
                    verified
                      ? "border-l-[var(--ok-border)]"
                      : "border-l-[var(--warn-border)]"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-ink">
                      {p.name} — {p.river_name}
                    </span>
                    <span
                      className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase ${
                        verified
                          ? "border-[var(--ok-border)] bg-[var(--ok-bg)] text-[var(--ok-fg)]"
                          : "border-[var(--warn-border)] bg-[var(--warn-bg)] text-[var(--warn-fg)]"
                      }`}
                    >
                      {verified ? "VERIFIED CWC" : "UNVERIFIED LOCATION"}
                    </span>
                  </div>
                  <p className="mt-1 font-mono text-[11px] tabular-nums text-ink-muted">
                    District: {p.admin_district ?? "Unknown"} · CRS: {p.source_crs ?? "NULL"} ·
                    Coords:{" "}
                    {p.latitude !== null && p.longitude !== null
                      ? `${p.latitude}, ${p.longitude}`
                      : "NULL (not plotted)"}
                  </p>
                  {p.warning_level_m !== null && (
                    <p className="mt-0.5 font-mono text-[11px] tabular-nums text-ink">
                      WL: {p.warning_level_m} m · DL: {p.danger_level_m} m · HFL:{" "}
                      {p.high_flood_level_m ?? "—"} m
                    </p>
                  )}
                  <p className="mt-1 text-[11px] text-ink-muted">
                    {p.historical_data_availability}
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        <section
          aria-labelledby="sources-rasters-heading"
          className="rounded border border-line bg-surface p-4"
        >
          <h2 id="sources-rasters-heading" className="text-sm font-semibold text-ink">
            Registered Data Sources &amp; Raster Derivatives
          </h2>
          <div className="mt-3 space-y-2 text-xs">
            {rasters.map((r) => (
              <div
                key={r.id}
                className="rounded-[3px] border border-line bg-surface-raised p-3"
              >
                <p className="font-semibold text-ink">
                  {r.dataset_kind} ({r.tile_id})
                </p>
                <p className="mt-0.5 font-mono text-[11px] tabular-nums text-ink-muted">
                  {r.source_crs} → {r.target_crs} · {r.resolution_m}m · NoData:{" "}
                  {r.nodata_value ?? "None"}
                </p>
                <p className="mt-1 text-[11px] text-ink-muted">{r.processing_history}</p>
              </div>
            ))}
            {dataSources.map((src) => (
              <div
                key={src.id}
                className="rounded-[3px] border border-line bg-surface-raised p-2.5"
              >
                <div className="flex justify-between gap-2">
                  <span className="font-medium text-ink">{src.dataset_name}</span>
                  <span className="font-mono text-[10px] uppercase text-ink-muted">
                    {src.validation_status}
                  </span>
                </div>
                <p className="mt-0.5 truncate font-mono text-[11px] text-ink-muted">
                  {src.provider} · {src.license} · {src.file_checksum.slice(0, 22)}...
                </p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
