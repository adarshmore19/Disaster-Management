"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "motion/react";
import { ActivityIcon, DatabaseIcon, RefreshIcon } from "@/components/Icons";
import {
  ApiClientError,
  fetchHydrometeorologyAvailability,
  fetchPredictionReadiness,
  fetchSystemHealth,
  fetchSystemReadiness,
} from "@/lib/api-client";
import { clientEnv } from "@/lib/env";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type {
  DependencyCheck,
  HealthResponse,
  HydrometeorologyAvailabilityResponse,
  ReadinessResponse,
  TrainingReadinessResponse,
} from "@/types/api";

interface StatusState {
  loading: boolean;
  health: HealthResponse | null;
  healthError: string | null;
  readiness: ReadinessResponse | null;
  readinessHttpStatus: number | null;
  readinessError: string | null;
  availability: HydrometeorologyAvailabilityResponse | null;
  mlReadiness: TrainingReadinessResponse | null;
  lastCheckedUtc: string | null;
}

function statusBadgeStyle(
  state: "ok" | "ready" | "degraded" | "unavailable" | "loading"
): string {
  switch (state) {
    case "ok":
    case "ready":
      return "border-ok-border bg-ok-bg text-ok-fg";
    case "degraded":
      return "border-warn-border bg-warn-bg text-warn-fg";
    case "unavailable":
      return "border-danger-border bg-danger-bg text-danger-fg";
    case "loading":
    default:
      return "border-line bg-surface-muted text-ink-muted";
  }
}

export function SystemStatusPanel() {
  const [state, setState] = useState<StatusState>({
    loading: true,
    health: null,
    healthError: null,
    readiness: null,
    readinessHttpStatus: null,
    readinessError: null,
    availability: null,
    mlReadiness: null,
    lastCheckedUtc: null,
  });

  const refreshStatus = useCallback(async (signal?: AbortSignal) => {
    setState((prev) => ({ ...prev, loading: true }));

    const [healthResult, readinessResult, availResult, mlResult] = await Promise.allSettled([
      fetchSystemHealth(undefined, signal),
      fetchSystemReadiness(undefined, signal),
      fetchHydrometeorologyAvailability(undefined, signal),
      fetchPredictionReadiness(undefined, signal),
    ]);

    if (signal?.aborted) {
      return;
    }

    const nextHealth = healthResult.status === "fulfilled" ? healthResult.value : null;
    const nextHealthError =
      healthResult.status === "rejected"
        ? healthResult.reason instanceof ApiClientError
          ? healthResult.reason.message
          : "Backend health check failed"
        : null;

    const nextReadiness = readinessResult.status === "fulfilled" ? readinessResult.value.data : null;
    const nextReadinessStatus =
      readinessResult.status === "fulfilled" ? readinessResult.value.httpStatus : null;
    const nextReadinessError =
      readinessResult.status === "rejected"
        ? readinessResult.reason instanceof ApiClientError
          ? readinessResult.reason.message
          : "Readiness check failed"
        : null;

    setState({
      loading: false,
      health: nextHealth,
      healthError: nextHealthError,
      readiness: nextReadiness,
      readinessHttpStatus: nextReadinessStatus,
      readinessError: nextReadinessError,
      availability: availResult.status === "fulfilled" ? availResult.value : null,
      mlReadiness: mlResult.status === "fulfilled" ? mlResult.value : null,
      lastCheckedUtc: new Date().toISOString(),
    });
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void refreshStatus(controller.signal);
    return () => controller.abort();
  }, [refreshStatus]);

  const dbCheck: DependencyCheck | undefined = state.readiness?.checks?.database;
  const backendState = state.loading
    ? "loading"
    : state.health
      ? "ok"
      : "unavailable";
  const readinessState = state.loading
    ? "loading"
    : state.readiness
      ? state.readiness.status
      : "unavailable";

  return (
    <motion.section
      aria-labelledby="system-status-heading"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, delay: 0.06, ease: MOTION_EASE_OUT_EXPO }}
      className="rounded-[6px] border border-line bg-surface px-4 py-4 sm:px-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-3">
        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 id="system-status-heading" className="font-display text-[17px] font-semibold text-ink">
            02 / Live Dependency Ledger
          </h2>
          <p className="font-mono text-[11px] text-ink-muted">
            Target:{" "}
            <code className="rounded-[2px] border border-line bg-surface-muted px-1.5 py-0.5 text-ink">
              {clientEnv.NEXT_PUBLIC_API_BASE_URL}
            </code>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <span className="hidden font-mono text-[11px] tabular-nums text-ink-muted md:inline">
            Last check (UTC): {state.lastCheckedUtc ?? "Pending"}
          </span>
          <motion.button
            type="button"
            whileTap={{ scale: 0.985 }}
            onClick={() => void refreshStatus()}
            disabled={state.loading}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-[4px] border border-line-strong bg-surface-raised px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover hover:border-accent disabled:cursor-not-allowed disabled:opacity-60 sm:min-h-[36px]"
          >
            <RefreshIcon className={`h-3.5 w-3.5 ${state.loading ? "animate-spin" : ""}`} />
            <span>{state.loading ? "Checking..." : "Refresh Status"}</span>
          </motion.button>
        </div>
      </div>

      <div className="mt-3 grid grid-cols-1 divide-y divide-line md:grid-cols-2 md:divide-x md:divide-y-0">
        <div className="pb-3 md:pb-0 md:pr-5">
          <div className="flex items-center justify-between gap-2">
            <h3 className="inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              <ActivityIcon className="h-3.5 w-3.5 text-accent" />
              <span>Backend API Service</span>
            </h3>
            <span
              className={`rounded-[2px] border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase ${statusBadgeStyle(
                backendState
              )}`}
            >
              {state.loading ? "Checking" : state.health ? "Operational" : "Unavailable"}
            </span>
          </div>
          {state.health ? (
            <dl className="mt-2.5 grid grid-cols-1 gap-2 text-xs sm:grid-cols-3">
              <div>
                <dt className="text-[11px] text-ink-muted">Version</dt>
                <dd className="font-mono font-medium tabular-nums text-ink">{state.health.version}</dd>
              </div>
              <div>
                <dt className="text-[11px] text-ink-muted">Mode</dt>
                <dd className="font-mono font-medium text-ink">{state.health.operational_mode}</dd>
              </div>
              <div>
                <dt className="text-[11px] text-ink-muted">Reported UTC</dt>
                <dd className="truncate font-mono tabular-nums text-ink">{state.health.timestamp_utc}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-2 text-xs text-danger-fg">
              {state.loading
                ? "Querying /api/v1/health..."
                : state.healthError ?? "No response from backend health endpoint."}
            </p>
          )}
        </div>

        <div className="pt-3 md:pl-5 md:pt-0">
          <div className="flex items-center justify-between gap-2">
            <h3 className="inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              <DatabaseIcon className="h-3.5 w-3.5 text-accent" />
              <span>PostgreSQL + PostGIS</span>
            </h3>
            <span
              className={`rounded-[2px] border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase ${statusBadgeStyle(
                readinessState
              )}`}
            >
              {state.loading
                ? "Checking"
                : state.readiness
                  ? state.readiness.status
                  : "Unavailable"}
            </span>
          </div>
          {state.readiness && dbCheck ? (
            <dl className="mt-2.5 grid grid-cols-1 gap-2 text-xs sm:grid-cols-3">
              <div>
                <dt className="text-[11px] text-ink-muted">HTTP Status</dt>
                <dd className="font-mono font-medium tabular-nums text-ink">
                  {state.readinessHttpStatus}
                </dd>
              </div>
              <div>
                <dt className="text-[11px] text-ink-muted">PostGIS</dt>
                <dd className="truncate font-mono tabular-nums text-ink">
                  {dbCheck.postgis_version ?? "Unavailable"}
                </dd>
              </div>
              <div>
                <dt className="text-[11px] text-ink-muted">Detail</dt>
                <dd className="truncate text-ink" title={dbCheck.detail ?? ""}>
                  {dbCheck.detail ?? "No detail provided"}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="mt-2 text-xs text-danger-fg">
              {state.loading
                ? "Querying /api/v1/ready..."
                : state.readinessError ?? "Database readiness could not be verified."}
            </p>
          )}
        </div>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3 border-t border-line pt-3 text-xs sm:grid-cols-3 lg:grid-cols-5">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
            Stations (With Data)
          </p>
          <p className="mt-0.5 font-mono font-semibold tabular-nums text-ink">
            {state.availability
              ? `${state.availability.hydrological.stations_with_observations} / ${state.availability.hydrological.total_stations}`
              : state.loading
                ? "..."
                : "Unavailable"}
          </p>
        </div>
        <div>
          <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
            Rainfall Rows (Localities)
          </p>
          <p className="mt-0.5 font-mono font-semibold tabular-nums text-ink">
            {state.availability
              ? `${state.availability.rainfall.total_observations} (${state.availability.rainfall.localities_with_data})`
              : state.loading
                ? "..."
                : "Unavailable"}
          </p>
        </div>
        <div>
          <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
            Flood Events / SAR
          </p>
          <p className="mt-0.5 font-mono font-semibold tabular-nums text-ink">
            {state.availability
              ? `${state.availability.flood_events.total_events} / ${state.availability.satellite.scenes_available}`
              : state.loading
                ? "..."
                : "Unavailable"}
          </p>
        </div>
        <div>
          <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
            ML Pipeline Readiness
          </p>
          <p className="mt-0.5 font-mono text-[11px] font-semibold text-ink">
            {state.mlReadiness
              ? state.mlReadiness.can_train_supervised_model
                ? "Ready for Training"
                : "Blocked (0 Labels)"
              : state.loading
                ? "..."
                : "Unavailable"}
          </p>
        </div>
        <div className="col-span-2 flex flex-wrap items-center gap-2 sm:col-span-3 lg:col-span-1 lg:justify-end">
          <Link
            href="/digital-twin"
            className="rounded-[3px] border border-line bg-surface-raised px-2 py-1 font-mono text-[11px] text-ink hover:border-line-strong"
          >
            Digital Twin →
          </Link>
          <Link
            href="/predictions"
            className="rounded-[3px] border border-line bg-surface-raised px-2 py-1 font-mono text-[11px] text-ink hover:border-line-strong"
          >
            Predictions →
          </Link>
        </div>
      </div>
    </motion.section>
  );
}
