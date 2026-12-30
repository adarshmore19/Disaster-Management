"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useOpsSession } from "@/components/OpsSessionProvider";
import {
  formatUtcTimestamp,
  severityBadgeClass,
  statusBadgeClass,
} from "@/features/operations/ops-ui";
import {
  addIncidentNote,
  assignIncidentOfficer,
  fetchIncidentDetail,
  fetchResponderRoster,
  rejectIncident,
  transitionIncident,
  verifyIncident,
} from "@/lib/api-client";
import type { IncidentDetailResponse, ResponderRosterItem } from "@/types/api";

export function IncidentDetailView({ incidentId }: { incidentId: string }) {
  const { hasPermission } = useOpsSession();
  const [inc, setInc] = useState<IncidentDetailResponse | null>(null);
  const [staff, setStaff] = useState<ResponderRosterItem[]>([]);
  const [selectedOfficer, setSelectedOfficer] = useState("");
  const [nextStatus, setNextStatus] = useState("active");
  const [noteText, setNoteText] = useState("");
  const [showRejectForm, setShowRejectForm] = useState(false);
  const [rejectReason, setRejectReason] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [detail, users] = await Promise.all([
        fetchIncidentDetail(incidentId),
        fetchResponderRoster().catch(() => [] as ResponderRosterItem[]),
      ]);
      setInc(detail);
      setStaff(users);
      if (users[0] && !selectedOfficer) setSelectedOfficer(users[0].id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load incident detail.");
    } finally {
      setLoading(false);
    }
  }, [incidentId, selectedOfficer]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading && !inc) {
    return <div className="h-64 animate-pulse rounded-[6px] border border-line bg-surface" />;
  }

  if (!inc) {
    return (
      <div className="rounded-[6px] border border-danger-border bg-danger-bg p-5 text-xs text-danger-fg">
        {error ?? "Incident not found."}
      </div>
    );
  }

  const canVerify = hasPermission("incidents:verify");
  const canManage = hasPermission("incidents:manage");
  const canNote = hasPermission("incidents:create");

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <Link href="/incidents" className="font-mono text-xs text-accent hover:underline">
          ← Back to Incident Queue
        </Link>
        <span className="font-mono text-[11px] text-ink-muted">Version v{inc.version}</span>
      </div>

      {error && (
        <div role="alert" className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg">
          {error}
        </div>
      )}

      <section className="rounded-[6px] border border-line bg-surface p-5 space-y-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${severityBadgeClass(inc.severity)}`}>
                {inc.severity}
              </span>
              <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(inc.status)}`}>
                {inc.status}
              </span>
              <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(inc.verification_status)}`}>
                {inc.verification_status}
              </span>
            </div>
            <h2 className="mt-2 font-display text-xl font-semibold text-ink">{inc.title}</h2>
            <p className="mt-1 text-xs leading-relaxed text-ink-muted">{inc.description}</p>
          </div>
          {canVerify && inc.verification_status === "unverified" && (
            <div className="flex gap-2">
              <button
                type="button"
                onClick={async () => {
                  try {
                    const updated = await verifyIncident(inc.id, { expected_version: inc.version });
                    setInc(updated);
                  } catch (e) {
                    setError(e instanceof Error ? e.message : "Verify failed");
                  }
                }}
                className="min-h-[34px] rounded-[4px] border border-ok-border bg-ok-bg px-3 text-xs font-medium text-ok-fg"
              >
                Verify Incident
              </button>
              <button
                type="button"
                onClick={() => setShowRejectForm((v) => !v)}
                className="min-h-[34px] rounded-[4px] border border-danger-border bg-danger-bg px-3 text-xs font-medium text-danger-fg"
              >
                {showRejectForm ? "Cancel Reject" : "Reject"}
              </button>
            </div>
          )}
        </div>
        {canVerify && showRejectForm && inc.verification_status === "unverified" && (
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (rejectReason.trim().length < 3) return;
              try {
                const updated = await rejectIncident(inc.id, {
                  reason: rejectReason.trim(),
                  expected_version: inc.version,
                });
                setInc(updated);
                setShowRejectForm(false);
                setRejectReason("");
              } catch (err) {
                setError(err instanceof Error ? err.message : "Reject failed");
              }
            }}
            className="flex flex-wrap items-center gap-2 border-t border-line pt-3"
          >
            <input
              type="text"
              required
              minLength={3}
              aria-label="Rejection reason"
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="Enter mandatory audit reason for rejecting incident..."
              className="flex-1 rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <button
              type="submit"
              className="min-h-[32px] rounded-[4px] border border-danger-border bg-danger-bg px-3 text-xs font-medium text-danger-fg"
            >
              Confirm Rejection
            </button>
          </form>
        )}

        <div className="grid gap-3 border-t border-line pt-3 text-xs sm:grid-cols-3">
          <div>
            <span className="font-mono text-[10px] uppercase text-ink-muted">Assigned Officer</span>
            <p className="font-medium text-ink">{inc.assigned_officer_name ?? "Unassigned"}</p>
          </div>
          <div>
            <span className="font-mono text-[10px] uppercase text-ink-muted">Reporter (RBAC PII)</span>
            <p className="font-medium text-ink">
              {inc.reporter_name ?? "Redacted / Operator Reported"}
              {inc.reporter_contact ? ` (${inc.reporter_contact})` : ""}
            </p>
          </div>
          <div>
            <span className="font-mono text-[10px] uppercase text-ink-muted">Created</span>
            <p className="font-mono text-ink">{formatUtcTimestamp(inc.created_at)}</p>
          </div>
        </div>
      </section>

      {canManage && inc.verification_status === "verified" && (
        <section className="grid gap-4 rounded-[6px] border border-line bg-surface p-4 sm:grid-cols-2">
          <div className="space-y-2">
            <label className="block font-mono text-[10px] uppercase text-ink-muted">
              Assign Officer
            </label>
            <div className="flex gap-2">
              <select
                value={selectedOfficer}
                onChange={(e) => setSelectedOfficer(e.target.value)}
                className="flex-1 rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
              >
                {staff.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.role})
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={async () => {
                  if (!selectedOfficer) return;
                  try {
                    const updated = await assignIncidentOfficer(inc.id, {
                      officer_id: selectedOfficer,
                      expected_version: inc.version,
                    });
                    setInc(updated);
                  } catch (e) {
                    setError(e instanceof Error ? e.message : "Assign failed");
                  }
                }}
                className="rounded-[4px] border border-line-strong bg-surface-raised px-3 text-xs font-medium text-ink hover:bg-surface-hover"
              >
                Assign
              </button>
            </div>
          </div>

          <div className="space-y-2">
            <label className="block font-mono text-[10px] uppercase text-ink-muted">
              Transition Status
            </label>
            <div className="flex gap-2">
              <select
                value={nextStatus}
                onChange={(e) => setNextStatus(e.target.value)}
                className="flex-1 rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
              >
                <option value="active">Active</option>
                <option value="in_progress">In Progress</option>
                <option value="resolved">Resolved</option>
                <option value="closed">Closed</option>
              </select>
              <button
                type="button"
                onClick={async () => {
                  try {
                    const updated = await transitionIncident(inc.id, {
                      to_status: nextStatus,
                      expected_version: inc.version,
                    });
                    setInc(updated);
                  } catch (e) {
                    setError(e instanceof Error ? e.message : "Transition failed");
                  }
                }}
                className="rounded-[4px] border border-accent bg-accent px-3 text-xs font-medium text-accent-fg"
              >
                Apply
              </button>
            </div>
          </div>
        </section>
      )}

      {canNote && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!noteText.trim()) return;
            try {
              const updated = await addIncidentNote(inc.id, { note: noteText.trim() });
              setInc(updated);
              setNoteText("");
            } catch (err) {
              setError(err instanceof Error ? err.message : "Note failed");
            }
          }}
          className="flex gap-2 rounded-[6px] border border-line bg-surface p-4"
        >
          <input
            type="text"
            value={noteText}
            onChange={(e) => setNoteText(e.target.value)}
            placeholder="Append operational field log note..."
            className="flex-1 rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
          />
          <button
            type="submit"
            className="rounded-[4px] border border-line-strong bg-surface-raised px-3 text-xs font-medium text-ink hover:bg-surface-hover"
          >
            Add Note
          </button>
        </form>
      )}

      <section className="rounded-[6px] border border-line bg-surface p-4 space-y-2.5">
        <h3 className="text-sm font-semibold text-ink">Immutable Incident Transition History</h3>
        <ul className="space-y-2 text-xs">
          {inc.history.map((h) => (
            <li
              key={h.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-[4px] border border-line bg-surface-raised px-3 py-2"
            >
              <div>
                <span className="font-mono text-[11px] font-semibold text-ink">
                  {h.from_status ? `${h.from_status} → ${h.to_status}` : h.to_status}
                </span>
                {h.note && <p className="text-ink-muted">{h.note}</p>}
              </div>
              <span className="font-mono text-[10px] text-ink-muted">
                {h.changed_by} · {formatUtcTimestamp(h.created_at)}
              </span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

