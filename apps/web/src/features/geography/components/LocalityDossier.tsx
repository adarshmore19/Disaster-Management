"use client";

import React, { useMemo } from "react";
import { motion } from "motion/react";
import { CrosshairIcon } from "@/components/Icons";
import { LANDCOVER_META } from "@/features/geography/constants/landcover";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type {
  LgdReconciliationSummaryResponse,
  LocalityDetailResponse,
  LocalityFeatureItem,
} from "@/types/api";

interface LocalityDossierProps {
  selectedDetail: LocalityDetailResponse | null;
  detailLoading: boolean;
  detailError: string | null;
  reconciliationSummary: LgdReconciliationSummaryResponse | null;
  onFocusLocality?: (detail: LocalityDetailResponse) => void;
}

function findFeature(
  features: LocalityFeatureItem[] | undefined,
  name: string
): LocalityFeatureItem | undefined {
  return features?.find((f) => f.feature_name === name);
}

function formatReconciliationLabel(status: string): string {
  switch (status) {
    case "confirmed":
      return "LGD Confirmed";
    case "unreconciled_no_lgd":
      return "Unreconciled — LGD Pending";
    case "pending_review":
      return "Pending Operator Review";
    case "rejected":
      return "Match Rejected";
    default:
      return status.replace(/_/g, " ");
  }
}

export function LocalityDossier({
  selectedDetail,
  detailLoading,
  detailError,
  reconciliationSummary,
  onFocusLocality,
}: LocalityDossierProps) {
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
    return LANDCOVER_META.map((meta) => ({
      ...meta,
      metric: findFeature(selectedDetail.features, meta.key),
    })).filter((item) => item.metric !== undefined && item.metric.feature_value > 0);
  }, [selectedDetail]);

  const worldcoverSum = useMemo(() => {
    if (!selectedDetail?.features) return 0;
    return LANDCOVER_META.reduce((acc, meta) => {
      const m = findFeature(selectedDetail.features, meta.key);
      return acc + (m?.feature_value ?? 0);
    }, 0);
  }, [selectedDetail]);

  // Map elevation values cleanly across Chandrapur's observed 80m-600m terrain span.
  const elevScale = useMemo(() => {
    if (!elevMin || !elevMax || !elevMean) return null;
    const minRef = 80;
    const maxRef = 600;
    const span = maxRef - minRef;
    const toPct = (v: number) => Math.max(0, Math.min(100, ((v - minRef) / span) * 100));
    const startPct = toPct(elevMin.feature_value);
    const endPct = toPct(elevMax.feature_value);
    return {
      startPct,
      widthPct: Math.max(2, endPct - startPct),
      meanPct: toPct(elevMean.feature_value),
      band190Pct: toPct(190),
    };
  }, [elevMin, elevMax, elevMean]);

  return (
    <div className="rounded-[6px] border border-line bg-surface-raised p-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2.5">
        <h3 id="village-info-heading" className="font-display text-[15px] font-semibold text-ink">
          Locality Polygon Dossier
        </h3>
        {reconciliationSummary && (
          <span className="rounded-[2px] border border-warn-border bg-warn-bg px-1.5 py-0.5 font-mono text-[10px] tabular-nums text-warn-fg">
            {reconciliationSummary.confirmed_lgd_count}/
            {reconciliationSummary.total_locality_polygons} LGD confirmed
          </span>
        )}
      </div>

      {detailLoading && (
        <div aria-busy="true" className="mt-3 space-y-2">
          <p className="text-xs text-ink-muted">Loading locality attributes...</p>
          <div className="h-16 rounded-[4px] bg-surface-muted" />
        </div>
      )}
      {detailError && (
        <p role="alert" className="mt-3 text-xs text-danger-fg">
          {detailError}
        </p>
      )}
      {!detailLoading && !detailError && !selectedDetail && (
        <p className="mt-3 text-xs leading-relaxed text-ink-muted">
          Select any locality polygon on the map or directory below to inspect Census/LGD status,
          elevation spread, river distance, and ESA WorldCover composition.
        </p>
      )}

      {selectedDetail && !detailLoading && (
        <motion.div
          key={selectedDetail.id}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: MOTION_DURATION.fast, ease: MOTION_EASE_OUT_EXPO }}
          className="mt-3 space-y-3 text-xs"
        >
          <div className="flex flex-wrap items-start justify-between gap-2 border-b border-line pb-2.5">
            <div>
              <h4 className="font-display text-lg font-semibold leading-tight text-ink">
                {selectedDetail.name}
              </h4>
              <p className="mt-0.5 font-mono text-[11px] text-ink-muted">
                Taluka: {selectedDetail.sub_district_name ?? "Unknown"} · Area:{" "}
                <span className="tabular-nums text-ink">
                  {selectedDetail.area_sq_km.toFixed(3)} km²
                </span>
              </p>
            </div>
            {onFocusLocality && (
              <button
                type="button"
                onClick={() => onFocusLocality(selectedDetail)}
                className="inline-flex min-h-[36px] items-center gap-1 rounded-[4px] border border-line-strong bg-surface px-2.5 py-1 font-mono text-[11px] text-ink transition-colors hover:bg-surface-hover"
              >
                <CrosshairIcon className="h-3.5 w-3.5 text-accent" />
                <span>Locate</span>
              </button>
            )}
          </div>

          <dl className="grid grid-cols-2 gap-x-3 gap-y-2 text-[11px]">
            <div>
              <dt className="text-ink-muted">Census 2011</dt>
              <dd className="font-mono tabular-nums text-ink">
                {selectedDetail.census_2011_code ?? "None"}
              </dd>
            </div>
            <div>
              <dt className="text-ink-muted">LGD Code</dt>
              <dd className="font-mono tabular-nums text-ink">
                {selectedDetail.lgd_code ?? "Unreconciled (NULL)"}
              </dd>
            </div>
            <div>
              <dt className="text-ink-muted">Polygon Class</dt>
              <dd className="font-mono text-ink">{selectedDetail.locality_type}</dd>
            </div>
            <div>
              <dt className="text-ink-muted">Reconciliation</dt>
              <dd className="text-warn-fg">
                <span className="font-medium">
                  {formatReconciliationLabel(selectedDetail.reconciliation_status)}
                </span>
                <span className="block font-mono text-[10px] text-ink-muted">
                  {selectedDetail.reconciliation_status}
                </span>
              </dd>
            </div>
          </dl>

          {/* Terrain & GPU-Composited Elevation Profile Bar */}
          <div className="rounded-[4px] border border-line bg-surface p-2.5">
            <div className="flex items-center justify-between border-b border-line pb-1">
              <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink">
                Terrain &amp; River Proximity
              </span>
              <span className="font-mono text-[10px] text-ink-muted">
                {demCoverage ? demCoverage.validity_status : "uncomputed"}
              </span>
            </div>
            {elevMean ? (
              <div className="mt-2 space-y-2 tabular-nums">
                {elevScale && (
                  <div>
                    <div className="relative h-2.5 w-full rounded-[2px] border border-line bg-surface-muted">
                      {/* 190m MSL physical threshold marker */}
                      <div
                        title="190 m MSL physical reference band"
                        style={{ left: `${elevScale.band190Pct}%` }}
                        className="absolute inset-y-0 z-10 w-[1.5px] bg-warn-border"
                      />
                      {/* Min..Max elevation spread bar */}
                      <motion.div
                        initial={{ scaleX: 0 }}
                        animate={{ scaleX: 1 }}
                        transition={{ duration: MOTION_DURATION.data, ease: MOTION_EASE_OUT_EXPO }}
                        style={{
                          left: `${elevScale.startPct}%`,
                          width: `${elevScale.widthPct}%`,
                          transformOrigin: "left",
                        }}
                        className="absolute inset-y-0 bg-accent/65"
                      />
                      {/* Mean marker */}
                      <div
                        style={{ left: `${elevScale.meanPct}%` }}
                        className="absolute -top-0.5 h-3.5 w-1 -translate-x-1/2 rounded-[1px] bg-accent"
                      />
                    </div>
                    <div className="mt-1 flex justify-between font-mono text-[10px] text-ink-muted">
                      <span>80m</span>
                      <span className="text-warn-fg">190m ref</span>
                      <span>600m MSL</span>
                    </div>
                  </div>
                )}

                <dl className="space-y-1 text-xs">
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
                      {lowElevFrac ? `${(lowElevFrac.feature_value * 100).toFixed(1)}%` : "—"}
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
                </dl>
                <p className="text-[11px] leading-snug text-ink-muted">
                  Physical elevation &amp; planar distance only; not a flood-risk score. DEM
                  coverage:{" "}
                  {demCoverage ? `${(demCoverage.feature_value * 100).toFixed(1)}%` : "—"}.
                </p>
              </div>
            ) : (
              <p className="mt-1.5 text-[11px] text-ink-muted">
                No valid DEM pixels inside polygon.
              </p>
            )}
          </div>

          {/* ESA WorldCover GPU-Composited Stacked Swatch Bar */}
          <div className="rounded-[4px] border border-line bg-surface p-2.5">
            <div className="flex items-center justify-between border-b border-line pb-1">
              <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink">
                ESA WorldCover 2021 (10m)
              </span>
              <span className="font-mono text-[10px] tabular-nums text-ink-muted">
                {wcCoverage
                  ? `${(wcCoverage.feature_value * 100).toFixed(1)}% (${wcCoverage.validity_status})`
                  : "uncomputed"}
              </span>
            </div>
            {worldcoverItems.length > 0 ? (
              <div className="mt-2 space-y-2 tabular-nums">
                <div className="flex h-2.5 w-full overflow-hidden rounded-[2px] border border-line bg-surface-muted">
                  {worldcoverItems.map((item) => (
                    <motion.div
                      key={item.key}
                      initial={{ scaleX: 0 }}
                      animate={{ scaleX: 1 }}
                      transition={{ duration: MOTION_DURATION.data, ease: MOTION_EASE_OUT_EXPO }}
                      style={{
                        width: `${(item.metric?.feature_value ?? 0) * 100}%`,
                        transformOrigin: "left",
                        backgroundColor: item.color,
                      }}
                      title={item.label}
                    />
                  ))}
                </div>
                <dl className="space-y-1 text-xs">
                  {worldcoverItems.map((item) => (
                    <div key={item.key} className="flex justify-between gap-2">
                      <dt className="inline-flex items-center gap-1.5 text-ink-muted">
                        <span
                          className="inline-block h-2 w-2 rounded-[1px]"
                          style={{ backgroundColor: item.color }}
                        />
                        <span>{item.label}</span>
                      </dt>
                      <dd className="font-mono text-ink">
                        {((item.metric?.feature_value ?? 0) * 100).toFixed(1)}%
                      </dd>
                    </div>
                  ))}
                  <div className="flex justify-between border-t border-line pt-1 text-[11px] text-ink-muted">
                    <span>Valid-pixel class sum</span>
                    <span className="font-mono">{(worldcoverSum * 100).toFixed(1)}%</span>
                  </div>
                </dl>
              </div>
            ) : (
              <p className="mt-1.5 text-[11px] text-ink-muted">
                Land-cover proportions unavailable.
              </p>
            )}
          </div>

          {selectedDetail.is_duplicate_name_in_taluka && (
            <div className="rounded-[4px] border border-warn-border bg-warn-bg p-2 text-[11px] text-warn-fg">
              Duplicate name detected in same taluka; preserved separately without merging.
            </div>
          )}
          {selectedDetail.geometry_repair_note && (
            <div className="rounded-[4px] border border-warn-border bg-warn-bg p-2 text-[11px] text-warn-fg">
              {selectedDetail.geometry_repair_note}
            </div>
          )}
          <p className="border-t border-line pt-2 text-[11px] text-ink-muted">
            Boundary: {selectedDetail.source.provider} ({selectedDetail.source.license})
          </p>
        </motion.div>
      )}
    </div>
  );
}

