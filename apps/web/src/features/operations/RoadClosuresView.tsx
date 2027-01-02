"use client";

import React, { useCallback, useEffect, useState } from "react";
import { motion } from "motion/react";
import { useOpsSession } from "@/components/OpsSessionProvider";
import { EmptyState, PageHeading, Skeleton } from "@/components/ui/Primitives";
import { AccessModeBanner, formatUtcTimestamp, statusBadgeClass } from "@/features/operations/ops-ui";
import {
  createRoadClosure,
  fetchRoadClosures,
  reopenRoadClosure,
  verifyRoadClosure,
} from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { RoadClosureItem } from "@/types/api";

export function RoadClosuresView() {
  const { hasPermission } = useOpsSession();
  const [items, setItems] = useState<RoadClosureItem[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [roadIdentifier, setRoadIdentifier] = useState("");
  const [reason, setReason] = useState("");
  const [lon, setLon] = useState("79.35");
  const [lat, setLat] = useState("19.84");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchRoadClosures({ status: statusFilter || undefined, limit: 100 });
      setItems(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load road closures.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const canReport = hasPermission("closures:report");
  const canVerify = hasPermission("closures:verify");

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-5"
    >
      <PageHeading
        title="Road Closures"
        eyebrow="SentinelAI India · Emergency Operations / Corridors"
        description="Published road closures reported or verified by officers. Absence of a closure record never implies a road is passable or flood-free."
        actions={
          <select
            aria-label="Filter road closures by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="min-h-[36px] rounded-[4px] border border-line-strong bg-surface-raised px-2.5 text-xs text-ink"
          >
            <option value="">All statuses</option>
            <option value="reported">Reported</option>
            <option value="verified_closed">Verified Closed</option>
            <option value="partially_closed">Partially Closed</option>
            <option value="reopened">Reopened</option>
          </select>
        }
      />

      <AccessModeBanner
        canMutate={canReport || canVerify}
        publicNotice="Viewing published verified road closures (reporter attribution & unverified rumors redacted)."
        restrictedNotice="Authorized officer session · Closure reporting and verification active."
      />

      {error && (
        <div role="alert" className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg">
          {error}
        </div>
      )}

      {canReport && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setError(null);
            setSubmitting(true);
            try {
              await createRoadClosure({
                road_identifier: roadIdentifier,
                reason,
                lon: lon ? Number(lon) : undefined,
                lat: lat ? Number(lat) : undefined,
              });
              setRoadIdentifier("");
              setReason("");
              await load();
            } catch (err) {
              setError(err instanceof Error ? err.message : "Failed to report closure.");
            } finally {
              setSubmitting(false);
            }
          }}
          className="rounded-[6px] border border-line bg-surface p-4 space-y-3"
        >
          <h3 className="text-sm font-semibold text-ink">Report Road Closure (Initially Unverified)</h3>
          <div className="grid gap-3 sm:grid-cols-4">
            <input
              type="text"
              required
              value={roadIdentifier}
              onChange={(e) => setRoadIdentifier(e.target.value)}
              placeholder="Road / Bridge ID (e.g. SH-264)"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="text"
              required
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Closure reason"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="number"
              step="any"
              value={lon}
              onChange={(e) => setLon(e.target.value)}
              placeholder="Longitude"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <div className="flex gap-2">
              <input
                type="number"
                step="any"
                value={lat}
                onChange={(e) => setLat(e.target.value)}
                placeholder="Latitude"
                className="w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
              <button
                type="submit"
                disabled={submitting}
                className="shrink-0 rounded-[4px] border border-accent bg-accent px-3 text-xs font-medium text-accent-fg disabled:opacity-60"
              >
                {submitting ? "Saving..." : "Report"}
              </button>
            </div>
          </div>
        </form>
      )}

      <section className="rounded-[6px] border border-line bg-surface p-4">
        {loading ? (
          <div aria-busy="true" aria-label="Loading road closures" className="space-y-2">
            <Skeleton className="h-12" />
            <Skeleton className="h-12" />
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            title="No road closures reported"
            description="Unlogged corridors remain unknown and are never assumed passable during flooding."
          />
        ) : (
          <div className="space-y-2.5">
            {items.map((rc) => (
              <div
                key={rc.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-[4px] border border-line bg-surface-raised p-3 text-xs"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="font-semibold text-ink">{rc.road_identifier}</span>
                    <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(rc.status)}`}>
                      {rc.status}
                    </span>
                    <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(rc.verification_status)}`}>
                      {rc.verification_status}
                    </span>
                  </div>
                  <p className="mt-1 text-ink-muted">
                    {rc.reason} · Start: {formatUtcTimestamp(rc.start_time)}
                  </p>
                </div>
                <div className="flex gap-2">
                  {canVerify && rc.verification_status === "unverified" && (
                    <button
                      type="button"
                      disabled={busyId === rc.id}
                      onClick={async () => {
                        setError(null);
                        setBusyId(rc.id);
                        try {
                          await verifyRoadClosure(rc.id, {
                            status: "verified_closed",
                            expected_version: rc.version,
                          });
                          await load();
                        } catch (err) {
                          setError(err instanceof Error ? err.message : "Road closure verification failed.");
                        } finally {
                          setBusyId(null);
                        }
                      }}
                      className="rounded-[3px] border border-danger-border bg-danger-bg px-2.5 py-1 font-medium text-danger-fg disabled:opacity-60"
                    >
                      {busyId === rc.id ? "Updating..." : "Verify Closed"}
                    </button>
                  )}
                  {canVerify &&
                    ["verified_closed", "partially_closed"].includes(rc.status) && (
                      <button
                        type="button"
                        disabled={busyId === rc.id}
                        onClick={async () => {
                          setError(null);
                          setBusyId(rc.id);
                          try {
                            await reopenRoadClosure(rc.id, {
                              note: "Reopened after field inspection",
                              expected_version: rc.version,
                            });
                            await load();
                          } catch (err) {
                            setError(err instanceof Error ? err.message : "Road closure reopen failed.");
                          } finally {
                            setBusyId(null);
                          }
                        }}
                        className="rounded-[3px] border border-ok-border bg-ok-bg px-2.5 py-1 font-medium text-ok-fg disabled:opacity-60"
                      >
                        {busyId === rc.id ? "Updating..." : "Mark Reopened"}
                      </button>
                    )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </motion.div>
  );
}

