"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "motion/react";
import { ActivityIcon, ChevronRightIcon, DatabaseIcon, RefreshIcon } from "@/components/Icons";
import { ScrollRevealSection } from "@/components/MotionPrimitives";
import {
  ApiClientError,
  fetchHydrometeorologyAvailability,
  fetchPredictionReadiness,
  fetchSystemHealth,
  fetchSystemReadiness,
} from "@/lib/api-client";
import { clientEnv } from "@/lib/env";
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
  const backendState = state.loading ? "loading" : state.health ? "ok" : "unavailable";
  const readinessState = state.loading
    ? "loading"
    : state.readiness
      ? state.readiness.status
      : "unavailable";

  return (
    <ScrollRevealSection
      aria-labelledby="system-status-heading"
      className="border-t border-line pt-10 sm:pt-12"
    >
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-line pb-5">
        <div>
          <p className="text-xs font-medium text-ink-muted">Infrastructure &amp; Dataset Health</p>
          <div className="mt-1.5 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <h2
              id="system-status-heading"
              className="font-display text-2xl font-semibold tracking-[-0.03em] text-ink"
            >
              Live Dependency Ledger
            </h2>
            <code className="rounded-md border border-line bg-surface-muted px-2 py-0.5 font-mono text-xs text-ink-muted">
              {clientEnv.NEXT_PUBLIC_API_BASE_URL}
            </code>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <span className="hidden font-mono text-xs tabular-nums text-ink-muted md:inline">
            Last check {state.lastCheckedUtc ?? "Pending"}
          </span>
          <motion.button
            type="button"
            whileTap={{ scale: 0.985 }}
            onClick={() => void refreshStatus()}
            disabled={state.loading}
            className="inline-flex min-h-[40px] items-center gap-2 rounded-lg border border-line-strong bg-surface-raised px-3.5 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover disabled:cursor-not-allowed disabled:opacity-60"
          >
            <RefreshIcon className={`h-3.5 w-3.5 ${state.loading ? "animate-spin" : ""}`} />
            <span>{state.loading ? "Checking..." : "Refresh Status"}</span>
          </motion.button>
        </div>
      </div>

      {/* Spacious split service readout */}
      <div className="mt-6 grid grid-cols-1 gap-8 border-b border-line pb-8 md:grid-cols-2 md:gap-12">
        <div className="space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="inline-flex items-center gap-2 text-sm font-medium text-ink">
              <ActivityIcon className="h-4 w-4 text-accent" />
              <span>Backend API Service</span>
            </h3>
            <span
              className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${statusBadgeStyle(
                backendState
              )}`}
            >
              {state.loading ? "Checking" : state.health ? "Operational" : "Unavailable"}
            </span>
          </div>
          {state.health ? (
            <dl className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div>
                <dt className="text-xs text-ink-muted">Version</dt>
                <dd className="mt-1 font-mono text-base font-semibold tabular-nums text-ink">
                  {state.health.version}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-ink-muted">Mode</dt>
                <dd className="mt-1 font-mono text-base font-medium text-ink">
                  {state.health.operational_mode}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-ink-muted">Reported UTC</dt>
                <dd className="mt-1 truncate font-mono text-xs tabular-nums text-ink-muted">
                  {state.health.timestamp_utc}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="text-sm text-danger-fg">
              {state.loading
                ? "Querying /api/v1/health..."
                : state.healthError ?? "No response from backend health endpoint."}
            </p>
          )}
        </div>

        <div className="space-y-4 md:border-l md:border-line md:pl-12">
          <div className="flex items-center justify-between gap-2">
            <h3 className="inline-flex items-center gap-2 text-sm font-medium text-ink">
              <DatabaseIcon className="h-4 w-4 text-accent" />
              <span>PostgreSQL + PostGIS</span>
            </h3>
            <span
              className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium capitalize ${statusBadgeStyle(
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
            <dl className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div>
                <dt className="text-xs text-ink-muted">HTTP Status</dt>
                <dd className="mt-1 font-mono text-base font-semibold tabular-nums text-ink">
                  {state.readinessHttpStatus}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-ink-muted">PostGIS</dt>
                <dd className="mt-1 truncate font-mono text-xs font-medium tabular-nums text-ink">
                  {dbCheck.postgis_version ?? "Unavailable"}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-ink-muted">Detail</dt>
                <dd className="mt-1 truncate text-xs text-ink-muted" title={dbCheck.detail ?? ""}>
                  {dbCheck.detail ?? "No detail provided"}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="text-sm text-danger-fg">
              {state.loading
                ? "Querying /api/v1/ready..."
                : state.readinessError ?? "Database readiness could not be verified."}
            </p>
          )}
        </div>
      </div>

      {/* Airy operational inventory counters */}
      <div className="mt-6 grid grid-cols-2 items-end gap-6 sm:grid-cols-3 lg:grid-cols-5">
        <div>
          <p className="text-xs font-medium text-ink-muted">Stations (With Data)</p>
          <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
            {state.availability
              ? `${state.availability.hydrological.stations_with_observations} / ${state.availability.hydrological.total_stations}`
              : state.loading
                ? "..."
                : "Unavailable"}
          </p>
        </div>
        <div>
          <p className="text-xs font-medium text-ink-muted">Rainfall Rows (Localities)</p>
          <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
            {state.availability
              ? `${state.availability.rainfall.total_observations} (${state.availability.rainfall.localities_with_data})`
              : state.loading
                ? "..."
                : "Unavailable"}
          </p>
        </div>
        <div>
          <p className="text-xs font-medium text-ink-muted">Flood Events / SAR</p>
          <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
            {state.availability
              ? `${state.availability.flood_events.total_events} / ${state.availability.satellite.scenes_available}`
              : state.loading
                ? "..."
                : "Unavailable"}
          </p>
        </div>
        <div>
          <p className="text-xs font-medium text-ink-muted">ML Pipeline Readiness</p>
          <p className="mt-1 text-sm font-semibold text-ink">
            {state.mlReadiness
              ? state.mlReadiness.can_train_supervised_model
                ? "Ready for Training"
                : "Blocked (0 Labels)"
              : state.loading
                ? "..."
                : "Unavailable"}
          </p>
        </div>
        <div className="col-span-2 flex flex-wrap items-center gap-3 sm:col-span-3 lg:col-span-1 lg:justify-end">
          <Link
            href="/digital-twin"
            className="group inline-flex items-center gap-1 rounded-lg border border-line bg-surface-raised px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
          >
            <span>Digital Twin</span>
            <ChevronRightIcon className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
          </Link>
          <Link
            href="/predictions"
            className="group inline-flex items-center gap-1 rounded-lg border border-line bg-surface-raised px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
          >
            <span>Predictions</span>
            <ChevronRightIcon className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
          </Link>
        </div>
      </div>
    </ScrollRevealSection>
  );
}
