"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ActivityIcon, DatabaseIcon, RefreshIcon } from "@/components/Icons";
import { ApiClientError, fetchSystemHealth, fetchSystemReadiness } from "@/lib/api-client";
import { clientEnv } from "@/lib/env";
import type { DependencyCheck, HealthResponse, ReadinessResponse } from "@/types/api";

interface StatusState {
  loading: boolean;
  health: HealthResponse | null;
  healthError: string | null;
  readiness: ReadinessResponse | null;
  readinessHttpStatus: number | null;
  readinessError: string | null;
  lastCheckedUtc: string | null;
}

function statusBadgeStyle(
  state: "ok" | "ready" | "degraded" | "unavailable" | "loading"
): string {
  switch (state) {
    case "ok":
    case "ready":
      return "border-[var(--ok-border)] bg-[var(--ok-bg)] text-[var(--ok-fg)]";
    case "degraded":
      return "border-[var(--warn-border)] bg-[var(--warn-bg)] text-[var(--warn-fg)]";
    case "unavailable":
      return "border-[var(--danger-border)] bg-[var(--danger-bg)] text-[var(--danger-fg)]";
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
    lastCheckedUtc: null,
  });

  const refreshStatus = useCallback(async (signal?: AbortSignal) => {
    setState((prev) => ({ ...prev, loading: true }));

    const [healthResult, readinessResult] = await Promise.allSettled([
      fetchSystemHealth(undefined, signal),
      fetchSystemReadiness(undefined, signal),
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
    <section
      aria-labelledby="system-status-heading"
      className="animate-panel-reveal rounded border border-line bg-surface p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-3">
        <div>
          <h2 id="system-status-heading" className="text-sm font-semibold text-ink">
            System &amp; Dependency Telemetry
          </h2>
          <p className="mt-0.5 text-xs text-ink-muted">
            Live checks against{" "}
            <code className="rounded-[2px] border border-line bg-surface-muted px-1 py-0.5 font-mono text-[11px] text-ink">
              {clientEnv.NEXT_PUBLIC_API_BASE_URL}
            </code>
          </p>
        </div>
        <button
          type="button"
          onClick={() => void refreshStatus()}
          disabled={state.loading}
          className="control-press inline-flex min-h-[34px] items-center gap-1.5 rounded border border-line-strong bg-surface-raised px-3 py-1 text-xs font-medium text-ink hover:border-accent disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshIcon className={`h-3.5 w-3.5 ${state.loading ? "animate-spin" : ""}`} />
          <span>{state.loading ? "Checking..." : "Refresh Status"}</span>
        </button>
      </div>

      <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
        <div className="rounded border border-line bg-surface-raised p-3.5">
          <div className="flex items-center justify-between gap-2">
            <h3 className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-ink-muted">
              <ActivityIcon className="h-3.5 w-3.5 text-accent" />
              <span>Backend API Service</span>
            </h3>
            <span
              className={`rounded-[3px] border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase ${statusBadgeStyle(
                backendState
              )}`}
            >
              {state.loading ? "Checking" : state.health ? "Operational" : "Unavailable"}
            </span>
          </div>
          {state.health ? (
            <dl className="mt-2.5 space-y-1 text-xs">
              <div className="flex justify-between gap-2">
                <dt className="text-ink-muted">Version</dt>
                <dd className="font-mono tabular-nums text-ink">{state.health.version}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-ink-muted">Mode</dt>
                <dd className="font-mono text-ink">{state.health.operational_mode}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-ink-muted">Reported UTC</dt>
                <dd className="font-mono tabular-nums text-ink">{state.health.timestamp_utc}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-2.5 text-xs text-[var(--danger-fg)]">
              {state.loading
                ? "Querying /api/v1/health..."
                : state.healthError ?? "No response from backend health endpoint."}
            </p>
          )}
        </div>

        <div className="rounded border border-line bg-surface-raised p-3.5">
          <div className="flex items-center justify-between gap-2">
            <h3 className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-ink-muted">
              <DatabaseIcon className="h-3.5 w-3.5 text-accent" />
              <span>PostgreSQL + PostGIS</span>
            </h3>
            <span
              className={`rounded-[3px] border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase ${statusBadgeStyle(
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
            <dl className="mt-2.5 space-y-1 text-xs">
              <div className="flex justify-between gap-2">
                <dt className="text-ink-muted">HTTP Status</dt>
                <dd className="font-mono tabular-nums text-ink">{state.readinessHttpStatus}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-ink-muted">PostGIS</dt>
                <dd className="font-mono tabular-nums text-ink">
                  {dbCheck.postgis_version ?? "Unavailable"}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-ink-muted">Detail</dt>
                <dd className="text-right text-ink">{dbCheck.detail ?? "No detail provided"}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-2.5 text-xs text-[var(--danger-fg)]">
              {state.loading
                ? "Querying /api/v1/ready..."
                : state.readinessError ?? "Database readiness could not be verified."}
            </p>
          )}
        </div>
      </div>

      <p className="mt-2.5 font-mono text-[11px] tabular-nums text-ink-muted">
        Last client check (UTC): {state.lastCheckedUtc ?? "Pending"}
      </p>
    </section>
  );
}
