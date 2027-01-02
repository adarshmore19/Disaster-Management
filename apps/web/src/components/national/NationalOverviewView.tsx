"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangleIcon, CompassIcon, DatabaseIcon, MapLayersIcon } from "@/components/Icons";
import {
  HeroRevealItem,
  HeroSequence,
  ScrollRevealSection,
} from "@/components/MotionPrimitives";
import { Button, Card, PageHeading, Skeleton, StatusBadge } from "@/components/ui/Primitives";
import {
  HAZARD_CATEGORY_COLORS,
  HAZARD_CATEGORY_LABELS,
  formatNullableCount,
  verificationTone,
} from "@/components/national/national-helpers";
import { fetchNationalOverview, fetchNationalPredictionReadiness } from "@/lib/national-api";
import type { HazardModelReadinessItem, NationalOverviewResponse } from "@/types/national";

export function NationalOverviewView() {
  const [overview, setOverview] = useState<NationalOverviewResponse | null>(null);
  const [models, setModels] = useState<HazardModelReadinessItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const ctrl = new AbortController();
    Promise.all([
      fetchNationalOverview(undefined, ctrl.signal),
      fetchNationalPredictionReadiness(undefined, ctrl.signal),
    ])
      .then(([ov, mod]) => {
        setOverview(ov);
        setModels(mod);
      })
      .catch((err) => {
        if (!ctrl.signal.aborted) {
          setError(err instanceof Error ? err.message : "Failed to load national overview");
        }
      })
      .finally(() => {
        if (!ctrl.signal.aborted) setLoading(false);
      });
    return () => ctrl.abort();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-24 w-full" />
        <div className="grid gap-4 md:grid-cols-4">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      </div>
    );
  }

  if (error || !overview) {
    return (
      <Card className="p-6">
        <p className="text-sm font-medium text-danger-fg">{error ?? "Unavailable"}</p>
      </Card>
    );
  }

  const stateCount = overview.admin_counts.find((c) => c.level === "state")?.count ?? 0;
  const distCount = overview.admin_counts.find((c) => c.level === "district")?.count ?? 0;
  const maxHazCount = Math.max(1, ...overview.by_hazard.map((h) => h.count));

  return (
    <div className="min-w-0 space-y-8 overflow-x-hidden">
      <HeroSequence className="space-y-6">
        <HeroRevealItem>
          <PageHeading
            eyebrow="INDIA NATIONAL MULTI-HAZARD FOUNDATION · EPSG:4326 + CHANDRAPUR PILOT"
            title="National Disaster Intelligence"
            description="Unified administrative hierarchy across 36 States & UTs, 736 Districts, and the 1,886-village Chandrapur flood digital twin — paired with real cross-agency historical catalogs."
            actions={
              <div className="flex flex-wrap gap-2">
                <Link href="/national/map">
                  <Button variant="primary">
                    <MapLayersIcon className="h-4 w-4" />
                    Open National GIS Map
                  </Button>
                </Link>
                <Link href="/national/disasters">
                  <Button variant="secondary">Explore Registry</Button>
                </Link>
              </div>
            }
          />
        </HeroRevealItem>

        <HeroRevealItem>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Card className="min-w-0 p-5">
              <p className="text-xs font-medium text-ink-muted">Administrative Units</p>
              <p className="mt-2 font-display text-2xl font-semibold tabular-nums text-ink xl:text-[1.75rem]">
                {stateCount} States · {distCount} Districts
              </p>
              <p className="mt-1.5 font-mono text-[11px] text-ink-muted">
                +{overview.chandrapur_pilot_talukas} Talukas ·{" "}
                {overview.chandrapur_pilot_localities.toLocaleString()} Pilot Villages
              </p>
            </Card>

            <Card className="min-w-0 p-5">
              <p className="text-xs font-medium text-ink-muted">Deduplicated Disasters</p>
              <p className="mt-2 font-display text-2xl font-semibold tabular-nums text-ink xl:text-[1.75rem]">
                {overview.total_historical_disasters.toLocaleString()}
              </p>
              <p className="mt-1.5 font-mono text-[11px] text-ink-muted">
                {overview.total_source_evidences.toLocaleString()} linked evidence reports
              </p>
            </Card>

            <Card className="min-w-0 p-5">
              <p className="text-xs font-medium text-ink-muted">Verification &amp; Conflicts</p>
              <p className="mt-2 font-display text-2xl font-semibold tabular-nums text-ink xl:text-[1.75rem]">
                {overview.verified_disasters.toLocaleString()} Verified
              </p>
              <p className="mt-1.5 font-mono text-[11px] text-warn-fg">
                {overview.conflicted_disasters} cross-source conflicts flagged
              </p>
            </Card>

            <Card className="min-w-0 p-5">
              <p className="text-xs font-medium text-ink-muted">Hazard Taxonomy &amp; Sources</p>
              <p className="mt-2 font-display text-2xl font-semibold tabular-nums text-ink xl:text-[1.75rem]">
                {overview.hazard_taxonomy_categories} / {overview.hazard_taxonomy_subtypes}
              </p>
              <p className="mt-1.5 font-mono text-[11px] text-ink-muted">
                {overview.integrated_datasets} of {overview.total_registered_datasets} catalogs
                integrated
              </p>
            </Card>
          </div>
        </HeroRevealItem>
      </HeroSequence>

      <ScrollRevealSection immediate className="rounded-xl border border-line bg-surface-raised p-4">
        <div className="flex items-start gap-3">
          <AlertTriangleIcon className="mt-0.5 h-4 w-4 shrink-0 text-warn-fg" />
          <p className="text-xs leading-relaxed text-ink-muted">{overview.epistemic_notice}</p>
        </div>
      </ScrollRevealSection>

      <ScrollRevealSection immediate className="grid gap-6 lg:grid-cols-12">
        <Card className="p-6 lg:col-span-6">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-display text-base font-semibold text-ink">
              Historical Events by Hazard Category
            </h3>
            <Link href="/national/disasters" className="text-xs font-medium text-accent hover:underline">
              Inspect All →
            </Link>
          </div>
          <div className="space-y-3.5">
            {overview.by_hazard.map((h) => {
              const pct = Math.max(4, Math.round((h.count / maxHazCount) * 100));
              const barColor =
                (HAZARD_CATEGORY_COLORS as Record<string, string>)[h.hazard_category] ?? "#245C72";
              return (
                <div key={h.hazard_category} className="space-y-1">
                  <div className="flex items-baseline justify-between text-xs">
                    <span className="font-medium text-ink">
                      {HAZARD_CATEGORY_LABELS[h.hazard_category] ?? h.hazard_category}
                    </span>
                    <span className="font-mono tabular-nums text-ink-muted">
                      {h.count.toLocaleString()} events · deaths:{" "}
                      {formatNullableCount(h.total_deaths)}
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-surface-muted">
                    <div
                      className="h-full rounded-full transition-all duration-500"
                      style={{ width: `${pct}%`, backgroundColor: barColor }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </Card>

        <Card className="p-6 lg:col-span-6">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-display text-base font-semibold text-ink">
              Most Affected States &amp; UTs (Geo-Attributed)
            </h3>
            <Link href="/national/geography" className="text-xs font-medium text-accent hover:underline">
              Geography Drilldown →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-line text-ink-muted">
                <tr>
                  <th className="py-2 pr-3 font-medium">State / UT</th>
                  <th className="py-2 pr-3 text-right font-medium">Events</th>
                  <th className="py-2 pr-3 text-right font-medium">Severe/Crit</th>
                  <th className="py-2 text-right font-medium">Reported Deaths</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {overview.top_states.slice(0, 8).map((st) => (
                  <tr key={st.state_name} className="hover:bg-surface-hover/50">
                    <td className="py-2 pr-3 font-medium text-ink">{st.state_name}</td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-ink">
                      {st.count}
                    </td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-warn-fg">
                      {st.critical_or_catastrophic}
                    </td>
                    <td className="py-2 text-right font-mono tabular-nums text-ink-muted">
                      {formatNullableCount(st.total_deaths)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </ScrollRevealSection>

      <ScrollRevealSection immediate className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-display text-lg font-semibold text-ink">
              Multi-Hazard Model Readiness Pipelines
            </h3>
            <p className="text-xs text-ink-muted">
              Independent hazard pipelines; accuracy scores remain null until trained on verified
              ground-truth labels.
            </p>
          </div>
          <Link href="/national/hazards">
            <Button variant="secondary">
              <CompassIcon className="h-4 w-4" />
              Taxonomy &amp; Digital Twin Specs
            </Button>
          </Link>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {models.map((m) => (
            <Card key={m.id} className="flex min-w-0 flex-col justify-between p-4">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center justify-between gap-1.5">
                  <span className="truncate font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                    {m.hazard_category.replaceAll("_", " ")}
                  </span>
                  <StatusBadge tone={verificationTone(m.readiness_state)}>
                    {m.readiness_state.includes("BLOCKED") ? "BLOCKED" : "DATA READY"}
                  </StatusBadge>
                </div>
                <p className="mt-2 text-sm font-medium leading-snug text-ink">{m.display_name}</p>
              </div>
              <p className="mt-3 border-t border-line pt-2 text-[11px] text-ink-muted">
                Readiness: {m.readiness_state.replaceAll("_", " ")}
              </p>
            </Card>
          ))}
        </div>
      </ScrollRevealSection>

      <ScrollRevealSection immediate className="grid gap-4 sm:grid-cols-3">
        <Link href="/map" className="block">
          <Card className="h-full p-5 transition-colors hover:bg-surface-hover/60">
            <div className="flex items-center gap-2 text-xs font-medium text-accent">
              <MapLayersIcon className="h-4 w-4" />
              Regional Flood Pilot
            </div>
            <p className="mt-2 text-sm font-semibold text-ink">Chandrapur Pilot Console</p>
            <p className="mt-1 text-xs text-ink-muted">
              1,886 villages, 6,160 HydroRIVERS segments, and 30m D8 HAND terrain (EPSG:32644).
            </p>
          </Card>
        </Link>
        <Link href="/national/sources" className="block">
          <Card className="h-full p-5 transition-colors hover:bg-surface-hover/60">
            <div className="flex items-center gap-2 text-xs font-medium text-accent">
              <DatabaseIcon className="h-4 w-4" />
              Ingestion &amp; Provenance
            </div>
            <p className="mt-2 text-sm font-semibold text-ink">Source Registry &amp; Upload Desk</p>
            <p className="mt-1 text-xs text-ink-muted">
              Inspect integrated Indian &amp; international catalogs or stage verified CSV/GeoJSON batches.
            </p>
          </Card>
        </Link>
        <Link href="/operations" className="block">
          <Card className="h-full p-5 transition-colors hover:bg-surface-hover/60">
            <div className="flex items-center gap-2 text-xs font-medium text-accent">
              <AlertTriangleIcon className="h-4 w-4" />
              Emergency Operations
            </div>
            <p className="mt-2 text-sm font-semibold text-ink">Live Incidents &amp; Coordination</p>
            <p className="mt-1 text-xs text-ink-muted">
              Human-supervised RBAC incident dispatch, shelters, resources, and immutable audit ledger.
            </p>
          </Card>
        </Link>
      </ScrollRevealSection>
    </div>
  );
}
