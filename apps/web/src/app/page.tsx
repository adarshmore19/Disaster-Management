import React from "react";
import Link from "next/link";
import { ConsoleShell } from "@/components/ConsoleShell";
import { ChevronRightIcon, MapLayersIcon } from "@/components/Icons";
import { ScopeSummary } from "@/components/ScopeSummary";
import { SystemStatusPanel } from "@/components/SystemStatusPanel";

const GIS_READINESS_ITEMS = [
  {
    label: "Locality Polygons",
    value: "1,886 imported",
    note: "73 unnamed; LGD export CAPTCHA-pending",
  },
  {
    label: "River Network",
    value: "6,160 segments",
    note: "Wardha / Wainganga / Pranhita attributed; 107 unclassified",
  },
  {
    label: "Monitoring Stations",
    value: "4 metadata records",
    note: "Bamni & Pauni verified; Ghugus & Ashti coords NULL",
  },
  {
    label: "Terrain & Land Cover",
    value: "33,948 feature rows",
    note: "30m Copernicus DEM + 10m ESA WorldCover (phase1_2_v1)",
  },
];

export default function HomePage() {
  return (
    <ConsoleShell>
      <SystemStatusPanel />
      <ScopeSummary />

      <section
        aria-labelledby="data-availability-heading"
        className="rounded border border-line bg-surface p-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-3">
          <div>
            <h2 id="data-availability-heading" className="text-sm font-semibold text-ink">
              Chandrapur Data Readiness &amp; Open Work
            </h2>
            <p className="mt-0.5 text-xs text-ink-muted">
              Geographical foundation is loaded in PostGIS. Flood impact predictions, live gauge
              telemetry, and village-level historical flood labels are not yet active.
            </p>
          </div>
          <Link
            href="/map"
            className="control-press inline-flex min-h-[36px] items-center gap-1.5 rounded border border-accent bg-accent px-3 py-1.5 text-xs font-medium text-accent-fg hover:opacity-90"
          >
            <MapLayersIcon className="h-3.5 w-3.5" />
            <span>Open GIS Operations Map</span>
            <ChevronRightIcon className="h-3.5 w-3.5" />
          </Link>
        </div>

        <dl className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {GIS_READINESS_ITEMS.map((item) => (
            <div
              key={item.label}
              className="rounded-[3px] border border-line bg-surface-raised p-3 text-xs"
            >
              <dt className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                {item.label}
              </dt>
              <dd className="mt-1 font-mono text-sm font-semibold tabular-nums text-ink">
                {item.value}
              </dd>
              <dd className="mt-1 text-[11px] leading-snug text-ink-muted">{item.note}</dd>
            </div>
          ))}
        </dl>
      </section>
    </ConsoleShell>
  );
}
