"use client";

import React, { useCallback, useEffect, useState } from "react";
import { motion } from "motion/react";
import { useOpsSession } from "@/components/OpsSessionProvider";
import { EmptyState, PageHeading, Skeleton } from "@/components/ui/Primitives";
import { AccessModeBanner, formatUtcTimestamp, statusBadgeClass } from "@/features/operations/ops-ui";
import {
  assignResource,
  createResource,
  fetchIncidents,
  fetchResources,
  releaseResource,
} from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { IncidentItem, ResourceItem } from "@/types/api";

export function ResourcesView() {
  const { hasPermission } = useOpsSession();
  const [items, setItems] = useState<ResourceItem[]>([]);
  const [incidents, setIncidents] = useState<IncidentItem[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [category, setCategory] = useState("boat");
  const [quantity, setQuantity] = useState("1");
  const [unit, setUnit] = useState("vessel");
  const [org, setOrg] = useState("District / State DDMA");
  const [locationText, setLocationText] = useState("");
  const [lon, setLon] = useState("79.33");
  const [lat, setLat] = useState("19.86");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [resList, incList] = await Promise.all([
        fetchResources({
          availability_status: statusFilter || undefined,
          search: search || undefined,
          limit: 100,
        }),
        fetchIncidents({ verification_status: "verified", limit: 50 }).catch(() => ({
          items: [] as IncidentItem[],
        })),
      ]);
      setItems(resList.items);
      setIncidents(incList.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load resources.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, search]);

  useEffect(() => {
    void load();
  }, [load]);

  const canManage = hasPermission("resources:manage");
  const canAssign = hasPermission("resources:assign");

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-5"
    >
      <PageHeading
        title="Response Resource Registry"
        eyebrow="SentinelAI India · Emergency Operations / Equipment"
        description="Track rescue boats, ambulances, medical/food stock, and teams with row-locked double-assignment prevention. Confidential staging locations are redacted for public visitors."
        actions={
          canManage ? (
            <button
              type="button"
              onClick={() => setShowForm((v) => !v)}
              className="min-h-[36px] rounded-[4px] border border-accent bg-accent px-3 text-xs font-medium text-accent-fg"
            >
              {showForm ? "Close Form" : "+ Register Resource"}
            </button>
          ) : undefined
        }
      />

      <AccessModeBanner
        canMutate={canManage || canAssign}
        publicNotice="Viewing public availability summaries (exact staging coordinates & responder IDs redacted)."
        restrictedNotice="Authorized officer session · Resource registration and dispatch unlocked."
      />

      <section className="rounded-[6px] border border-line bg-surface p-4 space-y-3">
        <div className="flex flex-wrap gap-2">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search resource or organization..."
            className="min-h-[34px] flex-1 rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs text-ink"
          />
          <select
            aria-label="Filter resources by availability"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="min-h-[34px] rounded-[4px] border border-line bg-surface-raised px-2 text-xs text-ink"
          >
            <option value="">All availability</option>
            <option value="available">Available</option>
            <option value="reserved">Reserved</option>
            <option value="assigned">Assigned</option>
            <option value="deployed">Deployed</option>
            <option value="maintenance">Maintenance</option>
            <option value="unavailable">Unavailable</option>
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
          onSubmit={async (e) => {
            e.preventDefault();
            setError(null);
            try {
              await createResource({
                name,
                category,
                quantity: Number(quantity),
                unit,
                responsible_organization: org,
                current_location_text: locationText || undefined,
                lon: lon ? Number(lon) : undefined,
                lat: lat ? Number(lat) : undefined,
              });
              setName("");
              setLocationText("");
              setShowForm(false);
              await load();
            } catch (err) {
              setError(err instanceof Error ? err.message : "Failed to register resource.");
            }
          }}
          className="rounded-[6px] border border-line bg-surface p-5 space-y-3"
        >
          <h3 className="text-sm font-semibold text-ink">Register Response Resource</h3>
          <div className="grid gap-3 sm:grid-cols-4">
            <input
              type="text"
              required
              placeholder="Resource name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
            >
              <option value="boat">Boat</option>
              <option value="ambulance">Ambulance</option>
              <option value="rescue_vehicle">Rescue Vehicle</option>
              <option value="medical_supplies">Medical Supplies</option>
              <option value="food_supplies">Food Supplies</option>
              <option value="water_supplies">Water Supplies</option>
              <option value="rescue_equipment">Rescue Equipment</option>
              <option value="personnel">Personnel Team</option>
              <option value="other">Other</option>
            </select>
            <input
              type="number"
              required
              min={0}
              step="any"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              placeholder="Qty"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="text"
              required
              value={unit}
              onChange={(e) => setUnit(e.target.value)}
              placeholder="Unit (e.g. vessel)"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="text"
              required
              value={org}
              onChange={(e) => setOrg(e.target.value)}
              placeholder="Organization"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="text"
              value={locationText}
              onChange={(e) => setLocationText(e.target.value)}
              placeholder="Staging location"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="number"
              step="any"
              value={lon}
              onChange={(e) => setLon(e.target.value)}
              placeholder="Lon"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="number"
              step="any"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              placeholder="Lat"
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
          </div>
          <button
            type="submit"
            className="min-h-[34px] rounded-[4px] border border-accent bg-accent px-4 text-xs font-medium text-accent-fg"
          >
            Save Resource
          </button>
        </form>
      )}

      <section className="rounded-[6px] border border-line bg-surface p-4">
        {loading ? (
          <div aria-busy="true" aria-label="Loading response resources" className="space-y-2">
            <Skeleton className="h-10" />
            <Skeleton className="h-10" />
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            title="No response resources registered"
            description="Register rescue boats, ambulances, or relief kits above, or stage a district inventory CSV on /imports."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table w-full text-left text-xs">
              <thead className="border-b border-line font-mono text-[11px] uppercase text-ink-muted">
                <tr>
                  <th className="py-2 pr-3">Resource</th>
                  <th className="py-2 pr-3">Org & Staging</th>
                  <th className="py-2 pr-3">Qty</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Updated</th>
                  <th className="py-2 text-right">Allocation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {items.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-3 font-medium text-ink">
                      {r.name}
                      <span className="ml-1.5 font-mono text-[10px] text-ink-muted">({r.category})</span>
                    </td>
                    <td className="py-2.5 pr-3 text-ink-muted">
                      {r.responsible_organization}
                      {r.current_location_text ? ` · ${r.current_location_text}` : ""}
                    </td>
                    <td className="py-2.5 pr-3 font-mono tabular-nums text-ink">
                      {r.quantity} {r.unit}
                    </td>
                    <td className="py-2.5 pr-3">
                      <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(r.availability_status)}`}>
                        {r.availability_status}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-[11px] text-ink-muted">
                      {formatUtcTimestamp(r.updated_at)}
                    </td>
                    <td className="py-2.5 text-right space-x-1.5">
                      {canAssign && r.availability_status === "available" && incidents.length > 0 && (
                        <button
                          type="button"
                          onClick={async () => {
                            const target = incidents[0];
                            if (!target) return;
                            try {
                              await assignResource(r.id, {
                                incident_id: target.id,
                                note: `Assigned to ${target.title}`,
                                expected_version: r.version,
                              });
                              await load();
                            } catch (e) {
                              setError(e instanceof Error ? e.message : "Assign failed");
                            }
                          }}
                          className="rounded-[3px] border border-info-border bg-info-bg px-2 py-1 text-[11px] font-medium text-info-fg"
                        >
                          Assign Latest Verified
                        </button>
                      )}
                      {canAssign && r.availability_status !== "available" && (
                        <button
                          type="button"
                          onClick={async () => {
                            try {
                              await releaseResource(r.id, {
                                note: "Released manually from resource view",
                                expected_version: r.version,
                              });
                              await load();
                            } catch (e) {
                              setError(e instanceof Error ? e.message : "Release failed");
                            }
                          }}
                          className="rounded-[3px] border border-line-strong bg-surface-raised px-2 py-1 text-[11px] text-ink hover:bg-surface-hover"
                        >
                          Release
                        </button>
                      )}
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

