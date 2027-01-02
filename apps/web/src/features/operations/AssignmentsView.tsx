"use client";

import React, { useCallback, useEffect, useState } from "react";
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
  acceptAssignment,
  cancelAssignment,
  completeAssignment,
  createAssignment,
  declineAssignment,
  fetchAssignments,
  fetchIncidents,
  fetchResources,
  fetchResponderRoster,
  progressAssignment,
} from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type {
  AssignmentItem,
  IncidentItem,
  ResourceItem,
  ResponderRosterItem,
} from "@/types/api";

export function AssignmentsView() {
  const { hasPermission } = useOpsSession();
  const [assignments, setAssignments] = useState<AssignmentItem[]>([]);
  const [incidents, setIncidents] = useState<IncidentItem[]>([]);
  const [resources, setResources] = useState<ResourceItem[]>([]);
  const [staff, setStaff] = useState<ResponderRosterItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [declineTargetId, setDeclineTargetId] = useState<string | null>(null);
  const [declineReason, setDeclineReason] = useState("");
  const [cancelTargetId, setCancelTargetId] = useState<string | null>(null);

  const [incidentId, setIncidentId] = useState("");
  const [responderId, setResponderId] = useState("");
  const [selectedResourceIds, setSelectedResourceIds] = useState<string[]>([]);
  const [priority, setPriority] = useState("high");
  const [notes, setNotes] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [asgnList, incList, resList, userList] = await Promise.all([
        fetchAssignments({ limit: 100 }),
        fetchIncidents({ verification_status: "verified", limit: 50 }),
        fetchResources({ availability_status: "available", limit: 50 }),
        fetchResponderRoster().catch(() => [] as ResponderRosterItem[]),
      ]);
      setAssignments(asgnList.items);
      setIncidents(incList.items);
      setResources(resList.items);
      setStaff(userList);
      if (incList.items[0] && !incidentId) setIncidentId(incList.items[0].id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load coordination assignments.");
    } finally {
      setLoading(false);
    }
  }, [incidentId]);

  useEffect(() => {
    void load();
  }, [load]);

  const canCreate = hasPermission("assignments:create");
  const canUpdateProgress = hasPermission("assignments:update_progress");

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-5"
    >
      <PageHeading
        title="Assignments & Coordination"
        eyebrow="SentinelAI India · Emergency Operations / Dispatch"
        description="Public visitors see aggregated response progress without responder PII. Officers retain explicit human-in-the-loop dispatch control."
      />

      <AccessModeBanner
        canMutate={canCreate || canUpdateProgress}
        publicNotice="Viewing aggregated assignment progress (responder identities & private notes redacted)."
        restrictedNotice="Authorized coordination session · Dispatch & field updates active."
      />

      {error && (
        <div role="alert" className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg">
          {error}
        </div>
      )}

      {canCreate && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!incidentId) return;
            setError(null);
            setSubmitting(true);
            try {
              await createAssignment({
                incident_id: incidentId,
                responder_id: responderId || undefined,
                resource_ids: selectedResourceIds,
                priority,
                operational_notes: notes || undefined,
              });
              setNotes("");
              setSelectedResourceIds([]);
              await load();
            } catch (err) {
              setError(err instanceof Error ? err.message : "Assignment creation failed.");
            } finally {
              setSubmitting(false);
            }
          }}
          className="rounded-[6px] border border-line bg-surface p-5 space-y-3"
        >
          <h3 className="text-sm font-semibold text-ink">Create Response Assignment</h3>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="block font-mono text-[10px] text-ink-muted">Verified Incident</label>
              <select
                required
                value={incidentId}
                onChange={(e) => setIncidentId(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
              >
                {incidents.length === 0 ? (
                  <option value="">No verified incidents available</option>
                ) : (
                  incidents.map((inc) => (
                    <option key={inc.id} value={inc.id}>
                      {inc.title} ({inc.severity})
                    </option>
                  ))
                )}
              </select>
            </div>
            <div>
              <label className="block font-mono text-[10px] text-ink-muted">Responder</label>
              <select
                value={responderId}
                onChange={(e) => setResponderId(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
              >
                <option value="">Unassigned / Team Pool</option>
                {staff.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.role})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-mono text-[10px] text-ink-muted">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
              >
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="moderate">Moderate</option>
                <option value="low">Low</option>
              </select>
            </div>
          </div>

          {resources.length > 0 && (
            <div>
              <p className="font-mono text-[10px] text-ink-muted">Attach Available Resources</p>
              <div className="mt-1.5 flex flex-wrap gap-2">
                {resources.map((res) => (
                  <label
                    key={res.id}
                    className="inline-flex items-center gap-1.5 rounded-[3px] border border-line bg-surface-raised px-2 py-1 text-xs text-ink"
                  >
                    <input
                      type="checkbox"
                      checked={selectedResourceIds.includes(res.id)}
                      onChange={(e) => {
                        setSelectedResourceIds((prev) =>
                          e.target.checked ? [...prev, res.id] : prev.filter((id) => id !== res.id)
                        );
                      }}
                    />
                    {res.name}
                  </label>
                ))}
              </div>
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Dispatch brief / staging instructions..."
              className="flex-1 rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <button
              type="submit"
              disabled={!incidentId || submitting}
              className="min-h-[34px] rounded-[4px] border border-accent bg-accent px-4 text-xs font-medium text-accent-fg disabled:opacity-50"
            >
              {submitting ? "Dispatching..." : "Approve & Assign"}
            </button>
          </div>
        </form>
      )}

      <section className="space-y-3">
        {loading ? (
          <div aria-busy="true" aria-label="Loading assignments" className="space-y-2 rounded-[6px] border border-line bg-surface p-4">
            <Skeleton className="h-14" />
            <Skeleton className="h-14" />
          </div>
        ) : assignments.length === 0 ? (
          <EmptyState
            title="No responder assignments created"
            description="Verify an incident and explicitly assign eligible personnel and equipment from the panel above."
          />
        ) : (
          assignments.map((a) => (
            <div
              key={a.id}
              className="rounded-[6px] border border-line bg-surface p-4 space-y-2.5 text-xs"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${severityBadgeClass(a.priority)}`}>
                      {a.priority}
                    </span>
                    <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(a.status)}`}>
                      {a.status}
                    </span>
                    <span className="font-mono text-[10px] text-ink-muted">v{a.version}</span>
                  </div>
                  <h3 className="mt-1 text-sm font-semibold text-ink">
                    {a.incident_title ?? a.incident_id}
                  </h3>
                  <p className="text-ink-muted">
                    Responder: {a.responder_name ?? "Team Pool"} · Resources:{" "}
                    {a.resource_names.length > 0 ? a.resource_names.join(", ") : "None"}
                  </p>
                </div>
                <span className="font-mono text-[10px] text-ink-muted">
                  Created {formatUtcTimestamp(a.created_at)}
                </span>
              </div>

              {a.operational_notes && <p className="text-ink-muted">{a.operational_notes}</p>}

              <div className="flex flex-wrap gap-1.5 pt-1">
                {canUpdateProgress && a.status === "pending" && (
                  <>
                    <button
                      type="button"
                      disabled={busyId === a.id}
                      onClick={async () => {
                        setError(null);
                        setBusyId(a.id);
                        try {
                          await acceptAssignment(a.id, { expected_version: a.version });
                          await load();
                        } catch (err) {
                          setError(err instanceof Error ? err.message : "Failed to accept assignment.");
                        } finally {
                          setBusyId(null);
                        }
                      }}
                      className="rounded-[3px] border border-ok-border bg-ok-bg px-2.5 py-1 font-medium text-ok-fg disabled:opacity-60"
                    >
                      {busyId === a.id ? "Updating..." : "Accept"}
                    </button>
                    <button
                      type="button"
                      disabled={busyId === a.id}
                      onClick={() => {
                        setDeclineTargetId(a.id);
                        setDeclineReason("");
                      }}
                      className="rounded-[3px] border border-danger-border bg-danger-bg px-2.5 py-1 font-medium text-danger-fg disabled:opacity-60"
                    >
                      Decline
                    </button>
                  </>
                )}
                {canUpdateProgress && declineTargetId === a.id && (
                  <form
                    onSubmit={async (e) => {
                      e.preventDefault();
                      if (declineReason.trim().length < 3) return;
                      setError(null);
                      setBusyId(a.id);
                      try {
                        await declineAssignment(a.id, {
                          reason: declineReason.trim(),
                          expected_version: a.version,
                        });
                        setDeclineTargetId(null);
                        setDeclineReason("");
                        await load();
                      } catch (err) {
                        setError(err instanceof Error ? err.message : "Failed to decline assignment.");
                      } finally {
                        setBusyId(null);
                      }
                    }}
                    className="flex flex-wrap items-center gap-1.5"
                  >
                    <input
                      type="text"
                      required
                      minLength={3}
                      aria-label={`Decline reason for ${a.id}`}
                      value={declineReason}
                      onChange={(e) => setDeclineReason(e.target.value)}
                      placeholder="Mandatory decline reason..."
                      className="rounded-[3px] border border-line bg-surface-raised px-2 py-1 text-[11px] text-ink"
                    />
                    <button
                      type="submit"
                      disabled={busyId === a.id}
                      className="rounded-[3px] border border-danger-border bg-danger-bg px-2 py-1 text-[11px] font-medium text-danger-fg disabled:opacity-60"
                    >
                      Confirm Decline
                    </button>
                    <button
                      type="button"
                      onClick={() => setDeclineTargetId(null)}
                      className="rounded-[3px] border border-line px-2 py-1 text-[11px] text-ink-muted"
                    >
                      Back
                    </button>
                  </form>
                )}
                {canUpdateProgress && ["accepted", "en_route", "on_scene"].includes(a.status) && (
                  <button
                    type="button"
                    disabled={busyId === a.id}
                    onClick={async () => {
                      setError(null);
                      setBusyId(a.id);
                      try {
                        const nextMap: Record<string, string> = {
                          accepted: "en_route",
                          en_route: "on_scene",
                          on_scene: "in_progress",
                        };
                        await progressAssignment(a.id, {
                          to_status: nextMap[a.status] ?? "in_progress",
                          expected_version: a.version,
                        });
                        await load();
                      } catch (err) {
                        setError(err instanceof Error ? err.message : "Failed to advance assignment step.");
                      } finally {
                        setBusyId(null);
                      }
                    }}
                    className="rounded-[3px] border border-info-border bg-info-bg px-2.5 py-1 font-medium text-info-fg disabled:opacity-60"
                  >
                    {busyId === a.id ? "Updating..." : "Advance Step"}
                  </button>
                )}
                {canUpdateProgress &&
                  ["accepted", "en_route", "on_scene", "in_progress"].includes(a.status) && (
                    <button
                      type="button"
                      disabled={busyId === a.id}
                      onClick={async () => {
                        setError(null);
                        setBusyId(a.id);
                        try {
                          await completeAssignment(a.id, { expected_version: a.version });
                          await load();
                        } catch (err) {
                          setError(err instanceof Error ? err.message : "Failed to complete assignment.");
                        } finally {
                          setBusyId(null);
                        }
                      }}
                      className="rounded-[3px] border border-ok-border bg-ok-bg px-2.5 py-1 font-medium text-ok-fg disabled:opacity-60"
                    >
                      {busyId === a.id ? "Completing..." : "Mark Completed (Release Resources)"}
                    </button>
                  )}
                {canCreate &&
                  !["completed", "cancelled", "declined"].includes(a.status) &&
                  (cancelTargetId === a.id ? (
                    <span className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={busyId === a.id}
                        onClick={async () => {
                          setError(null);
                          setBusyId(a.id);
                          try {
                            await cancelAssignment(a.id, {
                              reason: "Cancelled by officer",
                              expected_version: a.version,
                            });
                            setCancelTargetId(null);
                            await load();
                          } catch (err) {
                            setError(err instanceof Error ? err.message : "Failed to cancel assignment.");
                          } finally {
                            setBusyId(null);
                          }
                        }}
                        className="rounded-[3px] border border-danger-border bg-danger-bg px-2.5 py-1 font-medium text-danger-fg disabled:opacity-60"
                      >
                        {busyId === a.id ? "Cancelling..." : "Confirm Cancel & Release"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setCancelTargetId(null)}
                        className="rounded-[3px] border border-line px-2 py-1 text-ink-muted"
                      >
                        Keep
                      </button>
                    </span>
                  ) : (
                    <button
                      type="button"
                      disabled={busyId === a.id}
                      onClick={() => setCancelTargetId(a.id)}
                      className="rounded-[3px] border border-line-strong bg-surface-raised px-2.5 py-1 text-ink disabled:opacity-60"
                    >
                      Cancel
                    </button>
                  ))}
              </div>
            </div>
          ))
        )}
      </section>
    </motion.div>
  );
}

