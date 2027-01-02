"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "motion/react";
import { useOpsSession } from "@/components/OpsSessionProvider";
import { EmptyState, PageHeading, Skeleton } from "@/components/ui/Primitives";
import {
  AccessModeBanner,
  formatUtcTimestamp,
  severityBadgeClass,
  statusBadgeClass,
} from "@/features/operations/ops-ui";
import {
  createIncident,
  fetchIncidents,
  rejectIncident,
  submitPublicCitizenReport,
  verifyIncident,
} from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { IncidentItem } from "@/types/api";

export function IncidentsWorkspaceView() {
  const { hasPermission } = useOpsSession();
  const [items, setItems] = useState<IncidentItem[]>([]);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("flooding");
  const [severity, setSeverity] = useState("high");
  const [lon, setLon] = useState("79.35");
  const [lat, setLat] = useState("19.85");
  const [submitting, setSubmitting] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [rejectTarget, setRejectTarget] = useState<IncidentItem | null>(null);
  const [rejectReason, setRejectReason] = useState("");

  const loadIncidents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchIncidents({
        status: statusFilter || undefined,
        severity: severityFilter || undefined,
        search: search || undefined,
        limit: 100,
      });
      setItems(res.items);
      setTotal(res.pagination.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load incidents.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, severityFilter, search]);

  useEffect(() => {
    void loadIncidents();
  }, [loadIncidents]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      if (hasPermission("incidents:create")) {
        await createIncident({
          title,
          description,
          category,
          severity,
          lon: lon ? Number(lon) : undefined,
          lat: lat ? Number(lat) : undefined,
        });
      } else {
        await submitPublicCitizenReport({
          title,
          description,
          category,
          severity: severity === "critical" ? "high" : (severity as "low" | "moderate" | "high"),
          lon: lon ? Number(lon) : undefined,
          lat: lat ? Number(lat) : undefined,
        });
      }
      setTitle("");
      setDescription("");
      setShowForm(false);
      await loadIncidents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to submit incident report.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerify = async (inc: IncidentItem) => {
    setError(null);
    setBusyId(inc.id);
    try {
      await verifyIncident(inc.id, { note: "Verified in incident queue", expected_version: inc.version });
      await loadIncidents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
    } finally {
      setBusyId(null);
    }
  };

  const submitReject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rejectTarget || rejectReason.trim().length < 3) return;
    setError(null);
    setBusyId(rejectTarget.id);
    try {
      await rejectIncident(rejectTarget.id, {
        reason: rejectReason.trim(),
        expected_version: rejectTarget.version,
      });
      setRejectTarget(null);
      setRejectReason("");
      await loadIncidents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rejection failed.");
    } finally {
      setBusyId(null);
    }
  };

  const canCreate = hasPermission("incidents:create");
  const canVerify = hasPermission("incidents:verify");

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-5"
    >
      <PageHeading
        title="Incident Command Queue"
        eyebrow="SentinelAI India · Emergency Operations / Triage"
        description="Public visitors may inspect published reports and submit unverified citizen alerts. Reporter PII, verification, rejection, and officer dispatch require authenticated officer credentials."
        actions={
          <button
            type="button"
            onClick={() => setShowForm((v) => !v)}
            className="min-h-[36px] rounded-[4px] border border-accent bg-accent px-3 text-xs font-medium text-accent-fg hover:bg-accent-strong"
          >
            {showForm
              ? "Close Form"
              : canCreate
                ? "+ Report Incident"
                : "+ Submit Citizen Report"}
          </button>
        }
      />

      <AccessModeBanner
        canMutate={canCreate || canVerify}
        publicNotice="Viewing public-safe incident summaries (drafts and reporter PII redacted)."
        restrictedNotice="Authorized officer session · PII and verification actions active."
      />

      <section className="rounded-[6px] border border-line bg-surface p-4 space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search incident title or description..."
            className="min-h-[34px] flex-1 rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs text-ink"
          />
          <select
            aria-label="Filter by incident status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="min-h-[34px] rounded-[4px] border border-line bg-surface-raised px-2 text-xs text-ink"
          >
            <option value="">All statuses</option>
            <option value="reported">Reported</option>
            <option value="under_review">Under Review</option>
            <option value="verified">Verified</option>
            <option value="active">Active</option>
            <option value="assigned">Assigned</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="closed">Closed</option>
            <option value="rejected">Rejected</option>
          </select>
          <select
            aria-label="Filter by incident severity"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="min-h-[34px] rounded-[4px] border border-line bg-surface-raised px-2 text-xs text-ink"
          >
            <option value="">All severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="moderate">Moderate</option>
            <option value="low">Low</option>
          </select>
        </div>

        {error && (
          <div role="alert" className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg">
            {error}
          </div>
        )}
      </section>

      {showForm && (
        <form
          onSubmit={(e) => void handleCreate(e)}
          className="rounded-[6px] border border-line bg-surface p-5 space-y-3"
        >
          <h3 className="text-sm font-semibold text-ink">New Incident Report (Marked Unverified)</h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="inc-title" className="block font-mono text-[10px] text-ink-muted">
                Title
              </label>
              <input
                id="inc-title"
                type="text"
                required
                minLength={3}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Wardha embankment seepage near Bamni"
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label htmlFor="inc-category" className="block font-mono text-[10px] text-ink-muted">
                  Category
                </label>
                <select
                  id="inc-category"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
                >
                  <option value="flooding">Flooding</option>
                  <option value="waterlogging">Waterlogging</option>
                  <option value="infrastructure_damage">Infrastructure damage</option>
                  <option value="road_obstruction">Road obstruction</option>
                  <option value="shelter_request">Shelter request</option>
                  <option value="medical_assistance">Medical assistance</option>
                  <option value="other_emergency">Other emergency</option>
                </select>
              </div>
              <div>
                <label htmlFor="inc-severity" className="block font-mono text-[10px] text-ink-muted">
                  Severity
                </label>
                <select
                  id="inc-severity"
                  value={severity}
                  onChange={(e) => setSeverity(e.target.value)}
                  className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
                >
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="moderate">Moderate</option>
                  <option value="low">Low</option>
                </select>
              </div>
            </div>
            <div className="sm:col-span-2">
              <label htmlFor="inc-description" className="block font-mono text-[10px] text-ink-muted">
                Description
              </label>
              <textarea
                id="inc-description"
                required
                minLength={5}
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
            </div>
            <div>
              <label className="block font-mono text-[10px] text-ink-muted">Longitude (WGS84)</label>
              <input
                type="number"
                step="any"
                value={lon}
                onChange={(e) => setLon(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
            </div>
            <div>
              <label className="block font-mono text-[10px] text-ink-muted">Latitude (WGS84)</label>
              <input
                type="number"
                step="any"
                value={lat}
                onChange={(e) => setLat(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="min-h-[36px] rounded-[4px] border border-accent bg-accent px-4 text-xs font-medium text-accent-fg"
          >
            {submitting ? "Submitting..." : "Submit Incident Report"}
          </button>
        </form>
      )}

      <section className="rounded-[6px] border border-line bg-surface p-4">
        <p className="mb-3 font-mono text-[11px] text-ink-muted tabular-nums">
          Showing {items.length} of {total} incident records
        </p>
        {loading ? (
          <div aria-busy="true" aria-label="Loading incident queue" className="space-y-2">
            <Skeleton className="h-10" />
            <Skeleton className="h-10" />
            <Skeleton className="h-10" />
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            title="No incidents recorded"
            description="No incidents match your current filter. SentinelAI never invents or simulates unverified incidents."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table w-full text-left text-xs">
              <thead className="border-b border-line font-mono text-[11px] uppercase text-ink-muted">
                <tr>
                  <th className="py-2 pr-3">Incident</th>
                  <th className="py-2 pr-3">Severity</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Verification</th>
                  <th className="py-2 pr-3">Updated</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {items.map((inc) => (
                  <tr key={inc.id}>
                    <td className="py-2.5 pr-3">
                      <Link href={`/incidents/${inc.id}`} className="font-semibold text-ink hover:text-accent hover:underline">
                        {inc.title}
                      </Link>
                      <p className="text-[11px] text-ink-muted">{inc.category}</p>
                    </td>
                    <td className="py-2.5 pr-3">
                      <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${severityBadgeClass(inc.severity)}`}>
                        {inc.severity}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3">
                      <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(inc.status)}`}>
                        {inc.status}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3">
                      <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(inc.verification_status)}`}>
                        {inc.verification_status}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-[11px] text-ink-muted">
                      {formatUtcTimestamp(inc.updated_at)}
                    </td>
                    <td className="py-2.5 text-right space-x-1.5">
                      <Link
                        href={`/incidents/${inc.id}`}
                        className="inline-block rounded-[3px] border border-line bg-surface-raised px-2 py-1 text-[11px] text-ink hover:border-line-strong"
                      >
                        Inspect
                      </Link>
                      {canVerify && inc.verification_status === "unverified" && (
                        <>
                          <button
                            type="button"
                            disabled={busyId === inc.id}
                            onClick={() => void handleVerify(inc)}
                            className="rounded-[3px] border border-ok-border bg-ok-bg px-2 py-1 text-[11px] font-medium text-ok-fg disabled:opacity-60"
                          >
                            {busyId === inc.id ? "Verifying..." : "Verify"}
                          </button>
                          <button
                            type="button"
                            disabled={busyId === inc.id}
                            onClick={() => {
                              setRejectTarget(inc);
                              setRejectReason("");
                            }}
                            className="rounded-[3px] border border-danger-border bg-danger-bg px-2 py-1 text-[11px] font-medium text-danger-fg disabled:opacity-60"
                          >
                            Reject
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {rejectTarget && (
          <form
            onSubmit={(e) => void submitReject(e)}
            className="mt-4 flex flex-wrap items-center gap-2 rounded-[4px] border border-danger-border bg-danger-bg/40 p-3 text-xs"
          >
            <span className="font-medium text-danger-fg">
              Reject &quot;{rejectTarget.title}&quot;:
            </span>
            <input
              type="text"
              required
              minLength={3}
              aria-label="Mandatory rejection reason"
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="Enter mandatory audit reason..."
              className="min-w-[220px] flex-1 rounded-[4px] border border-line bg-surface-raised px-2.5 py-1 text-xs text-ink"
            />
            <button
              type="submit"
              className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-1 font-medium text-danger-fg"
            >
              Confirm Reject
            </button>
            <button
              type="button"
              onClick={() => setRejectTarget(null)}
              className="rounded-[4px] border border-line px-2.5 py-1 text-ink-muted"
            >
              Cancel
            </button>
          </form>
        )}
      </section>
    </motion.div>
  );
}
