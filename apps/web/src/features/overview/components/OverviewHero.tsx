import React from "react";
import Link from "next/link";
import { BasinConfluenceGraphic } from "@/components/BasinConfluenceGraphic";
import { ChevronRightIcon, CompassIcon, MapLayersIcon } from "@/components/Icons";
import { BRAND_CONFIG } from "@/lib/brand";

export function OverviewHero() {
  return (
    <section
      aria-labelledby="hero-central-question"
      className="topo-bg-light relative overflow-hidden rounded-[6px] border border-hero-line bg-hero p-5 text-hero-fg sm:p-7"
    >
      {/* Subtle topographic background contour rings */}
      <svg
        aria-hidden="true"
        viewBox="0 0 800 360"
        className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-[0.07]"
      >
        <g fill="none" stroke="currentColor" strokeWidth="1.2">
          <ellipse cx="140" cy="120" rx="220" ry="110" />
          <ellipse cx="140" cy="120" rx="320" ry="165" />
          <ellipse cx="140" cy="120" rx="430" ry="225" />
          <ellipse cx="690" cy="280" rx="190" ry="95" />
          <ellipse cx="690" cy="280" rx="290" ry="150" />
        </g>
      </svg>

      <div className="relative grid grid-cols-1 items-center gap-7 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-7">
          <div className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.14em] text-hero-muted">
            <CompassIcon className="h-3.5 w-3.5 text-accent" />
            <span>
              01 / {BRAND_CONFIG.platformName} · {BRAND_CONFIG.regionLabel}
            </span>
          </div>

          <h2
            id="hero-central-question"
            className="font-display text-2xl font-semibold leading-[1.15] tracking-[-0.025em] text-hero-fg sm:text-3xl lg:text-[2rem]"
          >
            Which villages or wards need attention, in what order, and why?
          </h2>

          <p className="max-w-[68ch] text-sm leading-relaxed text-hero-muted sm:text-[15px]">
            Phase 1.2–1.3 establishes Chandrapur’s geographical and hydrometeorological baseline in{" "}
            <code className="font-mono text-hero-fg">{BRAND_CONFIG.storageCrs}</code> before any
            flood-impact model runs: reconciling{" "}
            <strong className="text-hero-fg">1,886 locality polygons</strong> (
            <strong className="text-hero-fg">73</strong> unnamed), tracing{" "}
            <strong className="text-hero-fg">6,160</strong> HydroRIVERS basin segments, and auditing{" "}
            <strong className="text-hero-fg">33,948</strong> terrain and land-cover records without
            fabricated flood risk.
          </p>

          {/* Horizontal tabular baseline ledger strip */}
          <dl className="grid grid-cols-2 gap-x-6 gap-y-3 border-y border-hero-line py-3 sm:grid-cols-4">
            <div>
              <dt className="font-mono text-[11px] uppercase tracking-wider text-hero-muted">
                Locality Polygons
              </dt>
              <dd className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-hero-fg">
                1,886
              </dd>
            </div>
            <div>
              <dt className="font-mono text-[11px] uppercase tracking-wider text-hero-muted">
                River Network
              </dt>
              <dd className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-hero-fg">
                6,160
              </dd>
            </div>
            <div>
              <dt className="font-mono text-[11px] uppercase tracking-wider text-hero-muted">
                Gauge Records
              </dt>
              <dd className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-hero-fg">
                2 + 2 <span className="text-xs font-normal text-hero-muted">unverif.</span>
              </dd>
            </div>
            <div>
              <dt className="font-mono text-[11px] uppercase tracking-wider text-hero-muted">
                Feature Rows
              </dt>
              <dd className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-hero-fg">
                33,948
              </dd>
            </div>
          </dl>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              href="/map"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-[4px] border border-accent bg-accent px-4 py-2 text-xs font-semibold tracking-wide text-accent-fg transition-colors hover:bg-accent-strong active:scale-[0.985]"
            >
              <MapLayersIcon className="h-4 w-4" />
              <span>Open GIS Operations Map</span>
              <ChevronRightIcon className="h-4 w-4" />
            </Link>
            <span className="font-mono text-[11px] text-hero-muted">
              Elevation span: 83.7–584.1 m · Flood prediction disabled until labels verified
            </span>
          </div>
        </div>

        <div className="lg:col-span-5">
          <BasinConfluenceGraphic />
        </div>
      </div>
    </section>
  );
}

