"use client";

import React, { useCallback, useEffect, useState } from "react";
import { motion } from "motion/react";
import {
  ActivityIcon,
  AlertTriangleIcon,
  DatabaseIcon,
  RefreshIcon,
} from "@/components/Icons";
import {
  fetchEventPredictions,
  fetchFloodEvents,
  fetchPredictionModelRuns,
  fetchPredictionReadiness,
} from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type {
  EventLocalityPredictionItem,
  EventPredictionsResponse,
  FloodEventItem,
  PredictionModelRunItem,
  TrainingReadinessResponse,
} from "@/types/api";

function riskBadgeClasses(category: string): string {
  switch (category) {
    case "critical":
      return "border-danger-border bg-danger-bg text-danger-fg";
    case "high":
      return "border-warn-border bg-warn-bg text-warn-fg";
    case "moderate":
      return "border-info-border bg-info-bg text-info-fg";
    default:
      return "border-line-strong bg-surface-muted text-ink";
  }
}

function confidenceBadgeClasses(tier: string): string {
  switch (tier) {
    case "high":
      return "border-ok-border bg-ok-bg text-ok-fg";
    case "moderate":
      return "border-info-border bg-info-bg text-info-fg";
    case "low":
      return "border-warn-border bg-warn-bg text-warn-fg";
    default:
      return "border-line bg-surface-muted text-ink-muted";
  }
}

export function PredictionConsoleView() {
  const [readiness, setReadiness] = useState<TrainingReadinessResponse | null>(null);
  const [runs, setRuns] = useState<PredictionModelRunItem[]>([]);
  const [supportedFamilies, setSupportedFamilies] = useState<string[]>([]);
  const [events, setEvents] = useState<FloodEventItem[]>([]);
  const [selectedEventId, setSelectedEventId] = useState<string>("");
  const [riskFilter, setRiskFilter] = useState<string>("");
  const [eventPredictions, setEventPredictions] = useState<EventPredictionsResponse | null>(null);
  const [selectedPrediction, setSelectedPrediction] =
    useState<EventLocalityPredictionItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [predictionsLoading, setPredictionsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const [readyData, runsData, eventsData] = await Promise.all([
        fetchPredictionReadiness(undefined, signal),
        fetchPredictionModelRuns(undefined, undefined, signal),
        fetchFloodEvents({ limit: 50 }, undefined, signal),
      ]);
      setReadiness(readyData);
      setRuns(runsData.items);
      setSupportedFamilies(runsData.supported_model_families);
      setEvents(eventsData.items);
      const firstEvent = eventsData.items[0];
      if (firstEvent && !selectedEventId) {
        setSelectedEventId(firstEvent.id);
      }
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") return;
      setError(err instanceof Error ? err.message : "Failed to load prediction status.");
    } finally {
      setLoading(false);
    }
  }, [selectedEventId]);

  useEffect(() => {
    const controller = new AbortController();
    void loadOverview(controller.signal);
    return () => controller.abort();
  }, [loadOverview]);

  useEffect(() => {
    if (!selectedEventId) {
      setEventPredictions(null);
      setSelectedPrediction(null);
      return;
    }
    const controller = new AbortController();
    setPredictionsLoading(true);
    fetchEventPredictions(
      selectedEventId,
      { risk_category: riskFilter || undefined, limit: 100 },
      undefined,
      controller.signal
    )
      .then((res) => {
        setEventPredictions(res);
        setSelectedPrediction(res.items[0] ?? null);
      })
      .catch((err) => {
        if (err instanceof Error && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Unable to load event predictions.");
      })
      .finally(() => setPredictionsLoading(false));
    return () => controller.abort();
  }, [selectedEventId, riskFilter]);

  const latestCompletedRun = runs.find((r) => r.status === "completed") ?? null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-6"
    >
      {/* Header & Operational Guardrail Strip */}
      <section className="rounded-[6px] border border-line bg-surface p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] uppercase tracking-[0.1em] text-ink-muted">
              <span>Event-Specific Flood Impact Prediction</span>
              <span aria-hidden="true">·</span>
              <span>Schema: {readiness?.feature_schema_version ?? "phase_b_v1"}</span>
            </div>
            <h2 className="font-display text-xl font-semibold tracking-tight text-ink">
              Predictive ML Readiness, Calibration & Locality Impact Triage
            </h2>
            <p className="max-w-3xl text-xs leading-relaxed text-ink-muted">
              Estimates relative event-specific impact scores from pre-cutoff hydrometeorological
              observations, Rust-computed D8 HAND terrain metrics, and ESA WorldCover exposure.
              Requires human officer review; scores never issue autonomous evacuation orders.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void loadOverview()}
            disabled={loading}
            className="inline-flex min-h-[38px] items-center gap-2 rounded-[4px] border border-line bg-surface-raised px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:border-line-strong disabled:opacity-60"
          >
            <RefreshIcon className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh Audit
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-[4px] border border-danger-border bg-danger-bg px-3.5 py-2.5 text-xs text-danger-fg"
          >
            {error}
          </div>
        )}
      </section>

      {/* Live Empirical Readiness KPI Strip */}
      {loading && !readiness ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-busy="true">
          {[0, 1, 2, 3].map((idx) => (
            <div
              key={idx}
              className="h-28 animate-pulse rounded-[6px] border border-line bg-surface p-4"
            />
          ))}
        </div>
      ) : readiness ? (
        <section aria-label="ML Dataset Readiness Metrics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-[6px] border border-line bg-surface p-4">
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              ML Training Status
            </p>
            <div className="mt-2 flex items-center gap-2">
              <span
                className={`rounded-[2px] border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase ${
                  readiness.can_train_supervised_model
                    ? "border-ok-border bg-ok-bg text-ok-fg"
                    : "border-warn-border bg-warn-bg text-warn-fg"
                }`}
              >
                {readiness.status}
              </span>
            </div>
            <p className="mt-2 text-xs text-ink-muted">
              Supervised ML trains only on verified village-level labels.
            </p>
          </div>

          <div className="rounded-[6px] border border-line bg-surface p-4">
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Terrain & Rust D8 HAND
            </p>
            <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-ink">
              {readiness.localities_with_hand.toLocaleString()}
              <span className="ml-1 text-xs font-normal text-ink-muted">
                / {readiness.localities_total.toLocaleString()}
              </span>
            </p>
            <p className="mt-1 text-xs text-ink-muted">
              Chandrapur localities with DEM, HAND, slope & WorldCover features
            </p>
          </div>

          <div className="rounded-[6px] border border-line bg-surface p-4">
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Verified Labels & Events
            </p>
            <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-ink">
              {(
                (readiness.label_counts.confirmed_affected ?? 0) +
                (readiness.label_counts.confirmed_unaffected ?? 0)
              ).toLocaleString()}
            </p>
            <p className="mt-1 font-mono text-[11px] text-ink-muted tabular-nums">
              Aff: {readiness.label_counts.confirmed_affected ?? 0} · Unaff:{" "}
              {readiness.label_counts.confirmed_unaffected ?? 0} · Unk:{" "}
              {readiness.label_counts.unknown ?? 0}
            </p>
          </div>

          <div className="rounded-[6px] border border-line bg-surface p-4">
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Pre-Cutoff Hydromet Feeds
            </p>
            <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-ink">
              {(
                readiness.weather_observations_total + readiness.hydrological_observations_total
              ).toLocaleString()}
            </p>
            <p className="mt-1 font-mono text-[11px] text-ink-muted tabular-nums">
              Rain: {readiness.weather_observations_total} · Gauge:{" "}
              {readiness.hydrological_observations_total} · SAR: {readiness.satellite_scenes_total}
            </p>
          </div>
        </section>
      ) : null}

      {/* Blockers vs Available Foundation */}
      {readiness && (
        <section className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-[6px] border border-line bg-surface p-4">
            <div className="flex items-center gap-2">
              <AlertTriangleIcon className="h-4 w-4 text-warn-fg" />
              <h3 className="text-sm font-semibold text-ink">
                {readiness.can_train_supervised_model
                  ? "Data Quality Checks Clear"
                  : "Active Data Blockers Preventing Live Training"}
              </h3>
            </div>
            {readiness.blockers.length === 0 ? (
              <p className="mt-3 text-xs text-ok-fg">
                Verified flood events, village labels, rainfall, and gauge minimums satisfied.
              </p>
            ) : (
              <ul className="mt-3 space-y-2 text-xs text-ink-muted">
                {readiness.blockers.map((blocker) => (
                  <li
                    key={blocker}
                    className="rounded-[4px] border border-warn-border/40 bg-warn-bg/50 px-3 py-2 text-ink"
                  >
                    {blocker}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded-[6px] border border-line bg-surface p-4">
            <div className="flex items-center gap-2">
              <DatabaseIcon className="h-4 w-4 text-accent" />
              <h3 className="text-sm font-semibold text-ink">
                Ready Pipeline Capabilities ({supportedFamilies.join(", ") || "4 model families"})
              </h3>
            </div>
            <ul className="mt-3 space-y-2 text-xs text-ink-muted">
              {readiness.available_capabilities.map((cap) => (
                <li
                  key={cap}
                  className="rounded-[4px] border border-line bg-surface-muted/60 px-3 py-2 text-ink"
                >
                  {cap}
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

      {/* Event Selector & Risk Table + Explainability Inspector */}
      <section className="rounded-[6px] border border-line bg-surface p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-4">
          <div>
            <h3 className="text-sm font-semibold text-ink">Event Prediction Explorer</h3>
            <p className="text-xs text-ink-muted">
              Select a recorded flood event to inspect locality risk rankings and local feature
              attributions.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <label htmlFor="prediction-event-select" className="font-mono text-[11px] text-ink-muted">
              Event:
            </label>
            <select
              id="prediction-event-select"
              value={selectedEventId}
              onChange={(e) => setSelectedEventId(e.target.value)}
              className="min-h-[36px] rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs text-ink"
            >
              {events.length === 0 ? (
                <option value="">No flood events ingested (0 records)</option>
              ) : (
                events.map((ev) => (
                  <option key={ev.id} value={ev.id}>
                    {ev.event_name} ({ev.start_date ? ev.start_date.slice(0, 10) : "undated"})
                  </option>
                ))
              )}
            </select>

            <label htmlFor="prediction-risk-filter" className="font-mono text-[11px] text-ink-muted">
              Band:
            </label>
            <select
              id="prediction-risk-filter"
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="min-h-[36px] rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs text-ink"
            >
              <option value="">All bands</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="moderate">Moderate</option>
              <option value="low">Low</option>
            </select>
          </div>
        </div>

        {events.length === 0 || !eventPredictions || eventPredictions.items.length === 0 ? (
          <div className="rounded-[4px] border border-dashed border-line-strong bg-surface-muted/40 p-6 text-center">
            <ActivityIcon className="mx-auto h-6 w-6 text-ink-muted" />
            <p className="mt-2 text-sm font-medium text-ink">
              No calibrated event predictions generated yet
            </p>
            <p className="mx-auto mt-1 max-w-xl text-xs text-ink-muted">
              SentinelAI refuses to display fabricated flood predictions. Once verified
              village-level flood labels and historical IMD/GPM/CWC event observations are ingested,
              model training and event locality scoring will populate this view automatically.
            </p>
          </div>
        ) : (
          <>
            {/* Risk Distribution Strip */}
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {(["critical", "high", "moderate", "low"] as const).map((band) => (
                <div key={band} className="rounded-[4px] border border-line bg-surface-raised p-3">
                  <span
                    className={`inline-block rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase ${riskBadgeClasses(
                      band
                    )}`}
                  >
                    {band}
                  </span>
                  <p className="mt-1.5 font-mono text-xl font-semibold tabular-nums text-ink">
                    {eventPredictions.risk_distribution[band] ?? 0}
                  </p>
                </div>
              ))}
            </div>

            <div className="grid gap-4 lg:grid-cols-12">
              {/* Ranked Locality Risk Table */}
              <div className="overflow-x-auto rounded-[4px] border border-line lg:col-span-7">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-line bg-surface-muted font-mono text-[11px] uppercase text-ink-muted">
                    <tr>
                      <th className="px-3 py-2">Locality</th>
                      <th className="px-3 py-2">Taluka</th>
                      <th className="px-3 py-2 text-right">Impact Score</th>
                      <th className="px-3 py-2">Band</th>
                      <th className="px-3 py-2">Confidence</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {predictionsLoading ? (
                      <tr>
                        <td colSpan={5} className="px-3 py-6 text-center text-ink-muted">
                          Loading predictions...
                        </td>
                      </tr>
                    ) : (
                      eventPredictions.items.map((item) => {
                        const isSelected = selectedPrediction?.id === item.id;
                        return (
                          <tr
                            key={item.id}
                            onClick={() => setSelectedPrediction(item)}
                            className={`cursor-pointer transition-colors ${
                              isSelected ? "bg-accent/10" : "hover:bg-surface-hover/50"
                            }`}
                          >
                            <td className="px-3 py-2 font-medium text-ink">{item.locality_name}</td>
                            <td className="px-3 py-2 text-ink-muted">
                              {item.taluka_name ?? "—"}
                            </td>
                            <td className="px-3 py-2 text-right font-mono tabular-nums text-ink">
                              {item.risk_score.toFixed(2)}
                            </td>
                            <td className="px-3 py-2">
                              <span
                                className={`inline-block rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase ${riskBadgeClasses(
                                  item.risk_category
                                )}`}
                              >
                                {item.risk_category}
                              </span>
                            </td>
                            <td className="px-3 py-2">
                              <span
                                className={`inline-block rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${confidenceBadgeClasses(
                                  item.confidence_tier
                                )}`}
                              >
                                {item.confidence_tier}
                              </span>
                            </td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>

              {/* Locality Driver Explanation Panel */}
              <div className="rounded-[4px] border border-line bg-surface-raised p-4 lg:col-span-5">
                {selectedPrediction ? (
                  <div className="space-y-3">
                    <div className="flex items-start justify-between gap-2 border-b border-line pb-2.5">
                      <div>
                        <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                          Driver Explanation · Locality #{selectedPrediction.locality_id}
                        </p>
                        <h4 className="text-sm font-semibold text-ink">
                          {selectedPrediction.locality_name}
                        </h4>
                      </div>
                      <span className="font-mono text-lg font-semibold tabular-nums text-ink">
                        {selectedPrediction.risk_score.toFixed(2)}
                      </span>
                    </div>

                    <p className="text-xs leading-relaxed text-ink">
                      {selectedPrediction.explanation_summary}
                    </p>

                    {selectedPrediction.uncertainty_interval && (
                      <p className="font-mono text-[11px] text-ink-muted tabular-nums">
                        Sensitivity Band: {selectedPrediction.uncertainty_interval.lower.toFixed(2)}{" "}
                        – {selectedPrediction.uncertainty_interval.upper.toFixed(2)}
                      </p>
                    )}

                    <div>
                      <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                        Top Feature Drivers
                      </p>
                      <ul className="mt-2 space-y-1.5">
                        {selectedPrediction.top_drivers.map((drv) => (
                          <li
                            key={drv.feature}
                            className="flex items-center justify-between gap-2 rounded-[3px] border border-line bg-surface px-2.5 py-1.5 text-xs"
                          >
                            <span className="truncate text-ink">{drv.label}</span>
                            <span className="shrink-0 font-mono text-[11px] tabular-nums text-ink-muted">
                              {drv.value.toFixed(2)} ({drv.contribution >= 0 ? "+" : ""}
                              {drv.contribution.toFixed(2)})
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    {selectedPrediction.missing_data_warnings.length > 0 && (
                      <div className="rounded-[4px] border border-warn-border/40 bg-warn-bg/50 p-2.5 text-[11px] text-ink">
                        <p className="font-semibold">Missing Data Warnings</p>
                        <ul className="mt-1 list-disc pl-4 space-y-0.5">
                          {selectedPrediction.missing_data_warnings.map((w) => (
                            <li key={w}>{w}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-xs text-ink-muted">
                    Select a locality row to inspect top model drivers and data warnings.
                  </p>
                )}
              </div>
            </div>
          </>
        )}
      </section>

      {/* Model Evaluation & Audit History */}
      <section className="rounded-[6px] border border-line bg-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-3">
          <div>
            <h3 className="text-sm font-semibold text-ink">Model Evaluation & Audit Runs</h3>
            <p className="text-xs text-ink-muted">
              Latest completed model:{" "}
              {latestCompletedRun
                ? `${latestCompletedRun.model_family} (${latestCompletedRun.model_version})`
                : "None yet"}
            </p>
          </div>
        </div>
        {runs.length === 0 ? (
          <p className="mt-3 text-xs text-ink-muted">
            No training or blocked-readiness runs recorded yet.
          </p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-line font-mono text-[11px] uppercase text-ink-muted">
                <tr>
                  <th className="py-2 pr-3">Model Family</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Dataset Kind</th>
                  <th className="py-2 pr-3">Split</th>
                  <th className="py-2 pr-3 text-right">PR-AUC</th>
                  <th className="py-2 pr-3 text-right">Recall</th>
                  <th className="py-2 text-right">Rows</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {runs.map((run) => (
                  <tr key={run.id}>
                    <td className="py-2 pr-3 font-medium text-ink">{run.model_family}</td>
                    <td className="py-2 pr-3 font-mono text-[11px] text-ink-muted">{run.status}</td>
                    <td className="py-2 pr-3 font-mono text-[11px] text-ink-muted">
                      {run.dataset_kind}
                    </td>
                    <td className="py-2 pr-3 text-ink-muted">{run.split_strategy}</td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-ink">
                      {typeof run.metrics.pr_auc === "number"
                        ? run.metrics.pr_auc.toFixed(3)
                        : "—"}
                    </td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-ink">
                      {typeof run.metrics.recall === "number"
                        ? run.metrics.recall.toFixed(3)
                        : "—"}
                    </td>
                    <td className="py-2 text-right font-mono tabular-nums text-ink">
                      {run.training_rows_count}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </motion.div>
  );
}
