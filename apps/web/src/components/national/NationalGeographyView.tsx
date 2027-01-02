"use client";

import React, { useEffect, useState } from "react";
import { ScrollRevealSection } from "@/components/MotionPrimitives";
import {
  Button,
  Card,
  EmptyState,
  PageHeading,
  Skeleton,
  StatusBadge,
} from "@/components/ui/Primitives";
import {
  formatNullableCount,
  severityTone,
  verificationTone,
} from "@/components/national/national-helpers";
import {
  fetchNationalAdminUnitDetail,
  fetchNationalAdminUnits,
  fetchNationalDataQuality,
} from "@/lib/national-api";
import type {
  AdminUnitDetailResponse,
  AdminUnitSummary,
  NationalDataQualityResponse,
} from "@/types/national";

export function NationalGeographyView() {
  const [query, setQuery] = useState("");
  const [levelFilter, setLevelFilter] = useState<string>("state");
  const [parentStack, setParentStack] = useState<Array<{ id: number; name: string }>>([]);
  const [units, setUnits] = useState<AdminUnitSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState<AdminUnitDetailResponse | null>(null);
  const [quality, setQuality] = useState<NationalDataQualityResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const currentParent = parentStack.length > 0 ? parentStack[parentStack.length - 1] : null;

  useEffect(() => {
    const ctrl = new AbortController();
    setLoading(true);
    fetchNationalAdminUnits(
      {
        q: query.trim() || undefined,
        level: currentParent ? undefined : query.trim() ? undefined : levelFilter,
        parent_id: currentParent?.id,
        limit: 100,
      },
      undefined,
      ctrl.signal
    )
      .then((res) => {
        setUnits(res.items);
        setTotal(res.total);
      })
      .finally(() => {
        if (!ctrl.signal.aborted) setLoading(false);
      });
    return () => ctrl.abort();
  }, [query, levelFilter, currentParent]);

  useEffect(() => {
    const ctrl = new AbortController();
    fetchNationalDataQuality(undefined, ctrl.signal).then(setQuality).catch(() => {});
    return () => ctrl.abort();
  }, []);

  const inspectUnit = async (unit: AdminUnitSummary) => {
    const detail = await fetchNationalAdminUnitDetail(unit.id);
    setSelected(detail);
  };

  const drillIntoUnit = (unit: AdminUnitSummary) => {
    setQuery("");
    setParentStack((prev) => [...prev, { id: unit.id, name: unit.name }]);
    void inspectUnit(unit);
  };

  return (
    <div className="space-y-6">
      <PageHeading
        eyebrow="5-TIER INDIA ADMINISTRATIVE HIERARCHY · EPSG:4326 + LGD/CENSUS IDENTIFIERS"
        title="National Geography & Data Completeness"
        description="Browse India -> 36 States/UTs -> 736 Districts -> 15 Chandrapur Talukas -> 1,886 Villages with boundary reorganization notes and data completeness indicators."
      />

      {quality && (
        <ScrollRevealSection immediate className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card className="p-4">
            <p className="text-xs text-ink-muted">District-Verified Disasters</p>
            <p className="mt-1 font-display text-2xl font-semibold tabular-nums text-ink">
              {quality.district_verified_count.toLocaleString()}
            </p>
            <p className="mt-1 text-[11px] text-ink-muted">
              State-only: {quality.state_only_count} · Offshore/approx:{" "}
              {quality.approximate_location_count}
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-ink-muted">NULL Deaths Preserved</p>
            <p className="mt-1 font-display text-2xl font-semibold tabular-nums text-ink">
              {quality.missing_deaths_count.toLocaleString()}
            </p>
            <p className="mt-1 text-[11px] text-ink-muted">
              Out of {quality.total_disasters.toLocaleString()} events (never coerced to 0)
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-ink-muted">Subdistrict GIS Coverage</p>
            <p className="mt-1 font-display text-2xl font-semibold tabular-nums text-ink">
              {quality.states_with_subdistricts} / {quality.total_states} States
            </p>
            <p className="mt-1 text-[11px] text-ink-muted">
              Full subdistrict/village tier verified in Chandrapur (Maharashtra)
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs text-ink-muted">Cross-Source Conflicts</p>
            <p className="mt-1 font-display text-2xl font-semibold tabular-nums text-warn-fg">
              {quality.conflicted_reports_count}
            </p>
            <p className="mt-1 text-[11px] text-ink-muted">
              Unverified / partial events: {quality.unverified_or_partial_count.toLocaleString()}
            </p>
          </Card>
        </ScrollRevealSection>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="space-y-4 p-5 lg:col-span-7">
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search State, District, Taluka, Village, or Census/LGD code..."
              className="min-h-10 flex-1 rounded-lg border border-line bg-surface px-3 text-sm text-ink placeholder:text-ink-muted focus:border-accent focus:outline-none"
            />
            {!currentParent && !query.trim() && (
              <select
                aria-label="Filter admin level"
                value={levelFilter}
                onChange={(e) => setLevelFilter(e.target.value)}
                className="min-h-10 rounded-lg border border-line bg-surface px-3 text-xs text-ink"
              >
                <option value="country">Country (IND)</option>
                <option value="state">States &amp; UTs (36)</option>
                <option value="district">Districts (736)</option>
                <option value="subdistrict">Subdistricts (Chandrapur 15)</option>
                <option value="village">Villages (Chandrapur 1,886)</option>
              </select>
            )}
          </div>

          {parentStack.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 text-xs">
              <Button
                variant="tertiary"
                onClick={() => setParentStack([])}
                className="min-h-7 px-2 py-1 text-xs"
              >
                India Root
              </Button>
              {parentStack.map((item, idx) => (
                <React.Fragment key={item.id}>
                  <span className="text-ink-muted">/</span>
                  <Button
                    variant="tertiary"
                    onClick={() => setParentStack(parentStack.slice(0, idx + 1))}
                    className="min-h-7 px-2 py-1 text-xs"
                  >
                    {item.name}
                  </Button>
                </React.Fragment>
              ))}
            </div>
          )}

          <p className="font-mono text-[11px] text-ink-muted">
            Showing {units.length} of {total.toLocaleString()} matching units
          </p>

          {loading ? (
            <Skeleton className="h-64 w-full" />
          ) : units.length === 0 ? (
            <EmptyState
              title="No matching administrative units"
              description="Try another spelling or reset parent drilldown. Subdistricts outside Chandrapur require bulk LGD/Census GIS supply."
            />
          ) : (
            <div className="max-h-[460px] divide-y divide-line overflow-y-auto rounded-lg border border-line">
              {units.map((u) => (
                <div
                  key={u.id}
                  className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-xs hover:bg-surface-hover/50"
                >
                  <button
                    type="button"
                    onClick={() => void inspectUnit(u)}
                    className="flex-1 text-left"
                  >
                    <p className="font-medium text-ink">
                      {u.name}{" "}
                      <span className="font-mono text-[10px] uppercase text-ink-muted">
                        [{u.level}]
                      </span>
                    </p>
                    <p className="mt-0.5 font-mono text-[11px] text-ink-muted">
                      {[u.state_name, u.district_name].filter(Boolean).join(" › ") || u.canonical_code}
                      {u.area_sq_km ? ` · ${u.area_sq_km.toLocaleString()} km²` : ""}
                      {u.census_2011_code ? ` · Census:${u.census_2011_code}` : ""}
                    </p>
                  </button>
                  <div className="flex items-center gap-2">
                    <StatusBadge tone={verificationTone(u.verification_status)}>
                      {u.verification_status}
                    </StatusBadge>
                    {(u.level === "state" || u.level === "district" || u.level === "subdistrict") && (
                      <Button
                        variant="secondary"
                        onClick={() => drillIntoUnit(u)}
                        className="min-h-8 px-2.5 text-[11px]"
                      >
                        Children →
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="space-y-4 p-5 lg:col-span-5">
          {!selected ? (
            <EmptyState
              title="Select an administrative unit"
              description="Click any State, District, Taluka, or Village on the left to inspect its official codes, boundary reorganization lineage, and attributed disasters."
            />
          ) : (
            <div className="space-y-4">
              <div className="flex items-start justify-between gap-2 border-b border-line pb-3">
                <div>
                  <p className="font-mono text-[10px] uppercase text-ink-muted">
                    {selected.unit.level} · {selected.unit.canonical_code}
                  </p>
                  <h3 className="mt-1 font-display text-lg font-semibold text-ink">
                    {selected.unit.name}
                  </h3>
                  {selected.parent && (
                    <p className="text-xs text-ink-muted">Parent: {selected.parent.name}</p>
                  )}
                </div>
                <StatusBadge tone={verificationTone(selected.unit.verification_status)}>
                  {selected.unit.verification_status}
                </StatusBadge>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-lg bg-surface-muted/40 p-2.5">
                  <p className="text-[11px] text-ink-muted">Child Units</p>
                  <p className="font-mono text-sm font-semibold tabular-nums text-ink">
                    {selected.children_total}
                  </p>
                </div>
                <div className="rounded-lg bg-surface-muted/40 p-2.5">
                  <p className="text-[11px] text-ink-muted">Historical Disasters</p>
                  <p className="font-mono text-sm font-semibold tabular-nums text-ink">
                    {selected.disaster_count}
                  </p>
                </div>
                <div className="rounded-lg bg-surface-muted/40 p-2.5">
                  <p className="text-[11px] text-ink-muted">Area</p>
                  <p className="font-mono text-sm font-semibold tabular-nums text-ink">
                    {selected.unit.area_sq_km
                      ? `${selected.unit.area_sq_km.toLocaleString()} km²`
                      : "Not computed"}
                  </p>
                </div>
                <div className="rounded-lg bg-surface-muted/40 p-2.5">
                  <p className="text-[11px] text-ink-muted">LGD / Census 2011</p>
                  <p className="font-mono text-xs font-semibold text-ink">
                    {selected.unit.lgd_code ?? selected.unit.census_2011_code ?? "Unmapped"}
                  </p>
                </div>
              </div>

              {selected.boundary_versions.length > 0 && (
                <div className="space-y-1.5 rounded-lg border border-line bg-surface-muted/30 p-3 text-xs">
                  <p className="font-medium text-ink">Boundary Reorganization Lineage</p>
                  {selected.boundary_versions.map((v) => (
                    <p key={v.id} className="text-ink-muted">
                      [{v.effective_date ?? "undated"}] {v.reference_note}
                    </p>
                  ))}
                </div>
              )}

              <div>
                <p className="mb-2 text-xs font-medium text-ink">
                  Attributed Historical Events ({selected.disaster_count})
                </p>
                {selected.recent_disasters.length === 0 ? (
                  <p className="text-xs text-ink-muted">
                    No geo-attributed events linked in currently integrated national catalogs.
                  </p>
                ) : (
                  <div className="max-h-60 space-y-2 overflow-y-auto">
                    {selected.recent_disasters.map((d) => (
                      <div key={d.id} className="rounded-lg border border-line p-2.5 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-ink">{d.event_name}</span>
                          <StatusBadge tone={severityTone(d.severity)}>{d.severity}</StatusBadge>
                        </div>
                        <p className="mt-1 font-mono text-[11px] text-ink-muted">
                          {d.start_date ?? "Unknown date"} · {d.hazard_id} · deaths:{" "}
                          {formatNullableCount(d.deaths)}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </Card>
      </div>

      {quality && (
        <Card className="p-5">
          <h3 className="mb-3 font-display text-base font-semibold text-ink">
            Explicit Completeness Gaps &amp; Epistemic Safeguards
          </h3>
          <div className="grid gap-3 md:grid-cols-2">
            {quality.gaps.map((g) => (
              <div key={g.dimension} className="rounded-lg border border-line p-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-ink">{g.dimension}</span>
                  <StatusBadge tone="warning">{g.status}</StatusBadge>
                </div>
                <p className="mt-1.5 text-ink-muted">{g.detail}</p>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

