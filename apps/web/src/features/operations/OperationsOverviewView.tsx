"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "motion/react";
import { RefreshIcon } from "@/components/Icons";
import {
  OperatorAuthPanel,
  formatUtcTimestamp,
  severityBadgeClass,
  statusBadgeClass,
} from "@/features/operations/ops-ui";
import { fetchOperationsOverview } from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { OperationsOverviewResponse } from "@/types/api";

export function OperationsOverviewView() {
  const [data, setData] = useState<OperationsOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchOperationsOverview(undefined, signal);
      setData(res);
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") return;
      setError(err instanceof Error ? err.message : "Failed to load operations overview.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const c = new AbortController();
    void load(c.signal);
    return () => c.abort();
  }, [load]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-6"
    >
      <OperatorAuthPanel onSignedIn={() => void load()} />

      <section className="rounded-[6px] border border-line bg-surface p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] uppercase tracking-[0.1em] text-ink-muted">
              <span>Chandrapur Emergency Operations Center</span>
              <span aria-hidden="true">·</span>
              <span>Last Updated: {formatUtcTimestamp(data?.generated_at)}</span>
            </div>
            <h2 className="font-display text-xl font-semibold tracking-tight text-ink">
              Live Operational Command Overview
            </h2>
            <p className="max-w-3xl text-xs text-ink-muted">
              {data?.data_freshness_note ??
                "Real-time operational counts from PostgreSQL/PostGIS; human officer approval required for verifications, assignments, and closures."}
            </p>
          </div>
          <button
            type="button"
            onClick={() => void load()}
            disabled={loading}
            className="inline-flex min-h-[38px] items-center gap-2 rounded-[4px] border border-line bg-surface-raised px-3 text-xs font-medium text-ink hover:border-line-strong"
          >
            <RefreshIcon className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh Overview
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg"
          >
            {error}
          </div>
        )}
      </section>

      {loading && !data ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-busy="true">
          {[0, 1, 2, 3].map((idx) => (
            <div key={idx} className="h-32 animate-pulse rounded-[6px] border border-line bg-surface" />
          ))}
        </div>
      ) : data ? (
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Link
            href="/incidents"
            className="rounded-[6px] border border-line bg-surface p-4 transition-colors hover:border-line-strong"
          >
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">Incidents</p>
            <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-ink">
              {data.incidents.total ?? 0}
              <span className="ml-2 text-xs font-normal text-ink-muted">
                Active: {data.incidents.active ?? 0}
              </span>
            </p>
            <p className="mt-1 font-mono text-[11px] text-ink-muted tabular-nums">
              Critical: {data.incidents.critical ?? 0} · Unverified: {data.incidents.unverified ?? 0} ·
              Resolved: {data.incidents.resolved ?? 0}
            </p>
          </Link>

          <Link
            href="/resources"
            className="rounded-[6px] border border-line bg-surface p-4 transition-colors hover:border-line-strong"
          >
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Resources & Assignments
            </p>
            <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-ink">
              {data.resources.available ?? 0}
              <span className="ml-2 text-xs font-normal text-ink-muted">Available</span>
            </p>
            <p className="mt-1 font-mono text-[11px] text-ink-muted tabular-nums">
              Deployed: {data.resources.deployed ?? 0} · Unavail: {data.resources.unavailable ?? 0} ·
              Active Tasks: {data.resources.pending_assignments ?? 0}
            </p>
          </Link>

          <Link
            href="/shelters"
            className="rounded-[6px] border border-line bg-surface p-4 transition-colors hover:border-line-strong"
          >
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Verified Shelters
            </p>
            <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-ink">
              {data.shelters.operational ?? 0}
              <span className="ml-2 text-xs font-normal text-ink-muted">
                / {data.shelters.verified ?? 0} Verified
              </span>
            </p>
            <p className="mt-1 font-mono text-[11px] text-ink-muted tabular-nums">
              Occ: {data.shelters.occupancy ?? 0} · Remaining Cap:{" "}
              {data.shelters.remaining_capacity ?? 0}
            </p>
          </Link>

          <Link
            href="/road-closures"
            className="rounded-[6px] border border-line bg-surface p-4 transition-colors hover:border-line-strong"
          >
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Road Closures
            </p>
            <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-ink">
              {data.road_closures.verified_closed ?? 0}
              <span className="ml-2 text-xs font-normal text-ink-muted">Verified Closed</span>
            </p>
            <p className="mt-1 font-mono text-[11px] text-ink-muted tabular-nums">
              Unverified reports: {data.road_closures.unverified ?? 0}
            </p>
          </Link>
        </section>
      ) : null}

      {data?.data_quality && (
        <section className="rounded-[6px] border border-warn-border/60 bg-warn-bg/30 p-4 text-xs space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-warn-fg">
              Operational Data Readiness & Epistemic Boundary
            </span>
            <Link href="/imports" className="font-mono text-[11px] font-medium text-accent hover:underline">
              Open CSV/GeoJSON Import & Contacts Console →
            </Link>
          </div>
          <div className="flex flex-wrap gap-4 font-mono text-[11px] text-ink">
            <span>
              Published Import Batches: {data.data_quality.published_import_batches ?? 0}
            </span>
            <span>
              Verified Contacts: {data.data_quality.verified_contacts ?? 0}
            </span>
            <span>
              Test Fixtures Isolated: {data.data_quality.excluded_test_incidents ?? 0}
            </span>
          </div>
          {data.data_quality.missing_datasets && data.data_quality.missing_datasets.length > 0 && (
            <p className="break-words text-[11px] text-ink-muted">
              Missing real district datasets (honest empty state):{" "}
              <strong className="break-all text-ink">
                {data.data_quality.missing_datasets.join(", ")}
              </strong>
              .
            </p>
          )}
          {data.data_quality.route_safety_disclaimer && (
            <p className="text-[11px] text-ink-muted">{data.data_quality.route_safety_disclaimer}</p>
          )}
        </section>
      )}

      {data && (
        <section className="grid gap-4 lg:grid-cols-2">
          {/* Recent Incidents */}
          <div className="min-w-0 rounded-[6px] border border-line bg-surface p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2">
              <h3 className="text-sm font-semibold text-ink">Recent Incidents</h3>
              <Link href="/incidents" className="font-mono text-[11px] text-accent hover:underline">
                Manage Incidents →
              </Link>
            </div>
            {data.recent_incidents.length === 0 ? (
              <p className="text-xs text-ink-muted">No incidents recorded in database.</p>
            ) : (
              <ul className="space-y-2 text-xs">
                {data.recent_incidents.map((inc) => (
                  <li
                    key={inc.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-[4px] border border-line bg-surface-raised px-3 py-2"
                  >
                    <Link href={`/incidents/${inc.id}`} className="min-w-0 break-words font-medium text-ink hover:underline">
                      {inc.title}
                    </Link>
                    <div className="flex items-center gap-1.5 shrink-0">
                      <span
                        className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${severityBadgeClass(
                          inc.severity
                        )}`}
                      >
                        {inc.severity}
                      </span>
                      <span
                        className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(
                          inc.status
                        )}`}
                      >
                        {inc.status}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Recent Assignments */}
          <div className="min-w-0 rounded-[6px] border border-line bg-surface p-4 space-y-3">
            <div className="flex items-center justify-between border-b border-line pb-2">
              <h3 className="text-sm font-semibold text-ink">Recent Assignments</h3>
              <Link href="/assignments" className="font-mono text-[11px] text-accent hover:underline">
                View Coordination →
              </Link>
            </div>
            {data.recent_assignments.length === 0 ? (
              <p className="text-xs text-ink-muted">No active or historical assignments recorded.</p>
            ) : (
              <ul className="space-y-2 text-xs">
                {data.recent_assignments.map((asgn) => (
                  <li
                    key={asgn.id}
                    className="flex items-center justify-between gap-2 rounded-[4px] border border-line bg-surface-raised px-3 py-2"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-medium text-ink">
                        {asgn.incident_title ?? asgn.incident_id}
                      </p>
                      <p className="font-mono text-[10px] text-ink-muted">
                        Responder: {asgn.responder_name ?? "Unassigned"} · Resources:{" "}
                        {asgn.resource_names.length}
                      </p>
                    </div>
                    <span
                      className={`shrink-0 rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(
                        asgn.status
                      )}`}
                    >
                      {asgn.status}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Recent Road Closures */}
          <div className="min-w-0 rounded-[6px] border border-line bg-surface p-4 space-y-3">
            <div className="flex items-center justify-between border-b border-line pb-2">
              <h3 className="text-sm font-semibold text-ink">Recent Road Closures</h3>
              <Link href="/road-closures" className="font-mono text-[11px] text-accent hover:underline">
                Manage Closures →
              </Link>
            </div>
            {data.recent_closures.length === 0 ? (
              <p className="text-xs text-ink-muted">
                No closure records logged (unlogged roads are NOT guaranteed passable).
              </p>
            ) : (
              <ul className="space-y-2 text-xs">
                {data.recent_closures.map((rc) => (
                  <li
                    key={rc.id}
                    className="flex items-center justify-between gap-2 rounded-[4px] border border-line bg-surface-raised px-3 py-2"
                  >
                    <span className="font-medium text-ink">{rc.road_identifier}</span>
                    <span
                      className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(
                        rc.status
                      )}`}
                    >
                      {rc.status}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Recent Officer & Audit Activity */}
          <div className="min-w-0 rounded-[6px] border border-line bg-surface p-4 space-y-3">
            <div className="flex items-center justify-between border-b border-line pb-2">
              <h3 className="text-sm font-semibold text-ink">Recent Audit Activity</h3>
              <Link href="/audit" className="font-mono text-[11px] text-accent hover:underline">
                Full Audit Log →
              </Link>
            </div>
            {data.recent_audit.length === 0 ? (
              <p className="text-xs text-ink-muted">No audit events recorded yet.</p>
            ) : (
              <ul className="space-y-1.5 text-xs">
                {data.recent_audit.map((ev) => (
                  <li
                    key={ev.id}
                    className="flex items-center justify-between gap-2 rounded-[4px] border border-line bg-surface-raised px-3 py-1.5"
                  >
                    <span className="font-mono text-[11px] text-ink">
                      {ev.action} · <span className="text-ink-muted">{ev.actor_id}</span>
                    </span>
                    <span className="font-mono text-[10px] text-ink-muted">
                      {formatUtcTimestamp(ev.created_at)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      )}
    </motion.div>
  );
}

