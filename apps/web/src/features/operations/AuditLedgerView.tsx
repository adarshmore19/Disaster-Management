"use client";

import React, { useCallback, useEffect, useState } from "react";
import { motion } from "motion/react";
import { formatUtcTimestamp } from "@/features/operations/ops-ui";
import { fetchAuditEvents } from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { AuditEventItem } from "@/types/api";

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
      <section className="rounded-[6px] border border-line bg-surface p-5 space-y-3">
        <div>
          <h2 className="font-display text-xl font-semibold text-ink">Immutable Operational Audit Ledger</h2>
          <p className="text-xs text-ink-muted">
            Append-only PostgreSQL log enforcing BEFORE UPDATE OR DELETE DB triggers. Captures
            auth, verification, dispatch, shelter, resource, and closure changes.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 border-t border-line pt-3">
          <input
            type="search"
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
            placeholder="Filter by action (e.g. incident.verified)..."
            className="min-h-[34px] flex-1 rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs text-ink"
          />
          <select
            aria-label="Filter audit events by entity"
            value={entityFilter}
            onChange={(e) => setEntityFilter(e.target.value)}
            className="min-h-[34px] rounded-[4px] border border-line bg-surface-raised px-2 text-xs text-ink"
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

      <section className="rounded-[6px] border border-line bg-surface p-4">
        <p className="mb-3 font-mono text-[11px] text-ink-muted tabular-nums">
          Total audit entries: {total}
        </p>
        {loading ? (
          <div className="h-40 animate-pulse rounded-[4px] bg-surface-muted" />
        ) : items.length === 0 ? (
          <p className="py-6 text-center text-xs text-ink-muted">No audit events recorded.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-line font-mono text-[11px] uppercase text-ink-muted">
                <tr>
                  <th className="py-2 pr-3">Timestamp</th>
                  <th className="py-2 pr-3">Actor</th>
                  <th className="py-2 pr-3">Action</th>
                  <th className="py-2 pr-3">Entity</th>
                  <th className="py-2 pr-3">State Diff / Reason</th>
                  <th className="py-2">Request ID</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {items.map((ev) => (
                  <tr key={ev.id}>
                    <td className="py-2 pr-3 font-mono text-[11px] text-ink-muted">
                      {formatUtcTimestamp(ev.created_at)}
                    </td>
                    <td className="py-2 pr-3 font-mono text-[11px] text-ink">
                      {ev.actor_id} <span className="text-ink-muted">({ev.actor_role})</span>
                    </td>
                    <td className="py-2 pr-3 font-mono font-semibold text-ink">{ev.action}</td>
                    <td className="py-2 pr-3 font-mono text-[11px] text-ink-muted">
                      {ev.entity_type}
                    </td>
                    <td className="py-2 pr-3 text-ink-muted">
                      {ev.reason ? `${ev.reason} ` : ""}
                      {ev.new_state ? JSON.stringify(ev.new_state) : ""}
                    </td>
                    <td className="py-2 font-mono text-[10px] text-ink-muted">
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

