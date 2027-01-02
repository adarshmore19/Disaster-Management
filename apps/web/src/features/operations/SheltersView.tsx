"use client";

import React, { useCallback, useEffect, useState } from "react";
import { motion } from "motion/react";
import { useOpsSession } from "@/components/OpsSessionProvider";
import { EmptyState, PageHeading, Skeleton } from "@/components/ui/Primitives";
import { AccessModeBanner, formatUtcTimestamp, statusBadgeClass } from "@/features/operations/ops-ui";
import {
  createShelter,
  fetchShelters,
  updateShelterOccupancy,
  verifyShelter,
} from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { ShelterItem } from "@/types/api";

function ShelterOccupancyControl({
  shelter,
  onUpdate,
}: {
  shelter: ShelterItem;
  onUpdate: (val: number) => Promise<void>;
}) {
  const [val, setVal] = useState(String(shelter.current_occupancy));
  useEffect(() => {
    setVal(String(shelter.current_occupancy));
  }, [shelter.current_occupancy]);

  return (
    <form
      noValidate
      onSubmit={(e) => {
        e.preventDefault();
        const parsed = Number(val);
        if (!Number.isInteger(parsed) || parsed < 0) return;
        void onUpdate(parsed);
      }}
      className="flex items-center gap-1.5"
    >
      <input
        type="number"
        aria-label={`Occupancy for ${shelter.name}`}
        value={val}
        onChange={(e) => setVal(e.target.value)}
        className="w-20 rounded-[3px] border border-line bg-surface px-2 py-1 font-mono text-[11px] text-ink tabular-nums"
      />
      <button
        type="submit"
        className="rounded-[3px] border border-line-strong bg-surface px-2.5 py-1 font-medium text-ink hover:bg-surface-hover"
      >
        Save Occ
      </button>
    </form>
  );
}

export function SheltersView() {
  const { hasPermission } = useOpsSession();
  const [items, setItems] = useState<ShelterItem[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const [capacity, setCapacity] = useState("150");
  const [facilityType, setFacilityType] = useState("school");
  const [lon, setLon] = useState("79.34");
  const [lat, setLat] = useState("19.87");
  const [hasWater, setHasWater] = useState(true);
  const [hasMedical, setHasMedical] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchShelters({ operational_status: statusFilter || undefined, limit: 100 });
      setItems(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load shelters.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const canCreate = hasPermission("shelters:create");
  const canVerify = hasPermission("shelters:verify");
  const canUpdateOcc = hasPermission("shelters:update_occupancy");

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-5"
    >
      <PageHeading
        title="Shelter Registry & Occupancy"
        eyebrow="SentinelAI India · Emergency Operations / Shelters"
        description="Public visitors see verified public shelter capacities only. Unverified shelters remain restricted to authorized officers until verified."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter shelters by operational status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="min-h-[36px] rounded-[4px] border border-line-strong bg-surface-raised px-2.5 text-xs text-ink"
            >
              <option value="">All statuses</option>
              <option value="operational">Operational</option>
              <option value="limited_capacity">Limited Capacity</option>
              <option value="full">Full</option>
              <option value="temporarily_closed">Temporarily Closed</option>
              <option value="unverified">Unverified</option>
            </select>
            {canCreate && (
              <button
                type="button"
                onClick={() => setShowForm((v) => !v)}
                className="min-h-[36px] rounded-[4px] border border-accent bg-accent px-3 text-xs font-medium text-accent-fg"
              >
                {showForm ? "Close Form" : "+ Register Shelter"}
              </button>
            )}
          </div>
        }
      />

      <AccessModeBanner
        canMutate={canCreate || canVerify || canUpdateOcc}
        publicNotice="Showing verified public shelter availability (unverified drafts & private notes redacted)."
        restrictedNotice="Authorized officer session · Shelter creation, occupancy & verification active."
      />

      {error && (
        <div role="alert" className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg">
          {error}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setError(null);
            try {
              await createShelter({
                name,
                address,
                capacity: Number(capacity),
                facility_type: facilityType,
                lon: lon ? Number(lon) : undefined,
                lat: lat ? Number(lat) : undefined,
                has_water: hasWater,
                has_medical: hasMedical,
              });
              setName("");
              setAddress("");
              setShowForm(false);
              await load();
            } catch (err) {
              setError(err instanceof Error ? err.message : "Failed to create shelter.");
            }
          }}
          className="rounded-[6px] border border-line bg-surface p-5 space-y-3"
        >
          <h3 className="text-sm font-semibold text-ink">Register Relief Shelter (Initial Status: Unverified)</h3>
          <div className="grid gap-3 sm:grid-cols-3">
            <input
              type="text"
              required
              placeholder="Shelter name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="text"
              required
              placeholder="Address / Taluka"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="number"
              required
              min={0}
              placeholder="Capacity"
              value={capacity}
              onChange={(e) => setCapacity(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <select
              value={facilityType}
              onChange={(e) => setFacilityType(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            >
              <option value="school">School</option>
              <option value="community_hall">Community Hall</option>
              <option value="relief_camp">Relief Camp</option>
              <option value="hospital_annex">Hospital Annex</option>
              <option value="other">Other</option>
            </select>
            <input
              type="number"
              step="any"
              placeholder="Longitude"
              value={lon}
              onChange={(e) => setLon(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
            <input
              type="number"
              step="any"
              placeholder="Latitude"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
            />
          </div>
          <div className="flex flex-wrap items-center gap-4 text-xs text-ink">
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={hasWater} onChange={(e) => setHasWater(e.target.checked)} />
              Drinking Water
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={hasMedical} onChange={(e) => setHasMedical(e.target.checked)} />
              Medical Aid
            </label>
            <button
              type="submit"
              className="ml-auto min-h-[34px] rounded-[4px] border border-accent bg-accent px-4 text-xs font-medium text-accent-fg"
            >
              Save Shelter
            </button>
          </div>
        </form>
      )}

      <section className="rounded-[6px] border border-line bg-surface p-4">
        {loading ? (
          <div aria-busy="true" aria-label="Loading shelters" className="space-y-2">
            <Skeleton className="h-14" />
            <Skeleton className="h-14" />
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            title="No shelters registered yet"
            description="SentinelAI does not fabricate shelter coordinates or capacity. Register an entry or upload a district CSV on /imports."
          />
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {items.map((sh) => (
              <div
                key={sh.id}
                className="rounded-[4px] border border-line bg-surface-raised p-4 space-y-2.5 text-xs"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-ink">{sh.name}</h3>
                    <p className="text-ink-muted">{sh.address}</p>
                  </div>
                  <div className="flex gap-1">
                    <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(sh.verification_status)}`}>
                      {sh.verification_status}
                    </span>
                    <span className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(sh.operational_status)}`}>
                      {sh.operational_status}
                    </span>
                  </div>
                </div>
                <div className="flex flex-wrap items-center justify-between font-mono text-[11px] text-ink tabular-nums">
                  <span>
                    Occupancy: {sh.current_occupancy} / {sh.capacity} (Avail:{" "}
                    {sh.available_capacity})
                  </span>
                  <span className="text-ink-muted">{formatUtcTimestamp(sh.updated_at)}</span>
                </div>
                <div className="flex flex-wrap gap-2 pt-1">
                  {canVerify && sh.verification_status === "unverified" && (
                    <button
                      type="button"
                      disabled={busyId === sh.id}
                      onClick={async () => {
                        setError(null);
                        setBusyId(sh.id);
                        try {
                          await verifyShelter(sh.id, {
                            operational_status: "operational",
                            expected_version: sh.version,
                          });
                          await load();
                        } catch (e) {
                          setError(e instanceof Error ? e.message : "Verify shelter failed");
                        } finally {
                          setBusyId(null);
                        }
                      }}
                      className="rounded-[3px] border border-ok-border bg-ok-bg px-2.5 py-1 font-medium text-ok-fg disabled:opacity-60"
                    >
                      {busyId === sh.id ? "Verifying..." : "Verify Operational"}
                    </button>
                  )}
                  {canUpdateOcc && (
                    <ShelterOccupancyControl
                      shelter={sh}
                      onUpdate={async (val) => {
                        setError(null);
                        try {
                          await updateShelterOccupancy(sh.id, {
                            current_occupancy: val,
                            expected_version: sh.version,
                          });
                          await load();
                        } catch (e) {
                          setError(e instanceof Error ? e.message : "Occupancy update failed");
                        }
                      }}
                    />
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
