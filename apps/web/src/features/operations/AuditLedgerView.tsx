"use client";

import React, { useCallback, useEffect, useState } from "react";
import { motion } from "motion/react";
import { formatUtcTimestamp } from "@/features/operations/ops-ui";
import { fetchAuditEvents } from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { AuditEventItem } from "@/types/api";
import { PageHeading, EmptyState, Skeleton } from "@/components/ui/Primitives";

export function AuditLedgerView() {
  const [items, setItems] = useState<AuditEventItem[]>([]);
  const [total, setTotal] = useState(0);
  const [actionFilter, setActionFilter] = useState("");
  const [entityFilter, setEntityFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchAuditEvents({
        action: actionFilter || undefined,
        entity_type: entityFilter || undefined,
        limit: 100,
      });
      setItems(res.items);
      setTotal(res.pagination.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load audit log.");
    } finally {
      setLoading(false);
    }
  }, [actionFilter, entityFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-5"
    >
      <PageHeading
        title="Immutable Operational Audit Ledger"
        eyebrow="Governance / Append-Only Read Ledger"
        description="Append-only PostgreSQL audit log enforcing BEFORE UPDATE OR DELETE DB triggers. Captures auth, verification, dispatch, shelter, resource, and closure changes."
      />
      <section className="panel space-y-4 p-4 sm:p-5">
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            aria-label="Search audit actions"
            type="search"
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
            placeholder="Filter by action (e.g. incident.verified)..."
            className="min-h-11 min-w-0 flex-1 rounded-[4px] border border-line-strong bg-surface-raised px-3 text-[13px] text-ink sm:min-h-9"
          />
          <select
            aria-label="Filter audit events by entity"
            value={entityFilter}
            onChange={(e) => setEntityFilter(e.target.value)}
            className="min-h-11 rounded-[4px] border border-line-strong bg-surface-raised px-3 text-[13px] text-ink sm:min-h-9"
          >
            <option value="">All entities</option>
            <option value="incident">Incident</option>
            <option value="shelter">Shelter</option>
            <option value="response_resource">Resource</option>
            <option value="response_assignment">Assignment</option>
            <option value="road_closure">Road Closure</option>
            <option value="user_session">Auth Session</option>
            <option value="user_account">User Account</option>
          </select>
        </div>
        {error && (
          <div role="alert" className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg">
            {error}
          </div>
        )}
      </section>

      <section className="panel min-w-0 p-3 sm:p-4">
        <p className="mb-3 font-mono text-[12px] text-ink-muted tabular-nums">
          Total audit entries: {total}
        </p>
        {loading ? (
          <div aria-label="Loading audit events" className="space-y-2" aria-busy="true"><Skeleton className="h-8"/><Skeleton className="h-8"/><Skeleton className="h-8"/></div>
        ) : items.length === 0 ? (
          <EmptyState title="No audit events found" description="There are no recorded events for the selected filters." />
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table min-w-[900px] text-left">
              <thead>
                <tr>
                  <th className="py-2 pr-3">Timestamp</th>
                  <th className="py-2 pr-3">Actor</th>
                  <th className="py-2 pr-3">Action</th>
                  <th className="py-2 pr-3">Entity</th>
                  <th className="py-2 pr-3">State Diff / Reason</th>
                  <th className="py-2">Request ID</th>
                </tr>
              </thead>
              <tbody>
                {items.map((ev) => (
                  <tr key={ev.id}>
                    <td className="whitespace-nowrap font-mono text-[12px] tabular-nums text-ink-muted">
                      {formatUtcTimestamp(ev.created_at)}
                    </td>
                    <td className="font-mono text-[12px] text-ink">
                      {ev.actor_id} <span className="text-ink-muted">({ev.actor_role})</span>
                    </td>
                    <td className="font-mono text-[12px] font-semibold text-ink">{ev.action}</td>
                    <td className="font-mono text-[12px] text-ink-muted">
                      {ev.entity_type}
                    </td>
                    <td className="max-w-[28rem] break-words text-ink-muted">
                      {ev.reason ? `${ev.reason} ` : ""}
                      {ev.new_state ? JSON.stringify(ev.new_state) : ""}
                    </td>
                    <td className="font-mono text-[12px] text-ink-muted">
                      {ev.request_id ? ev.request_id.slice(0, 8) : "—"}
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

