"use client";

import React from "react";
import Link from "next/link";
import { BasinConfluenceGraphic } from "@/components/BasinConfluenceGraphic";
import { ChevronRightIcon, MapLayersIcon } from "@/components/Icons";
import { HeroRevealItem, HeroSequence } from "@/components/MotionPrimitives";
import { SentinelShieldMark, SentinelWordmark } from "@/components/SentinelLogo";
import { BRAND_CONFIG } from "@/lib/brand";

const HERO_METRICS = [
  { label: "Locality Polygons", value: "1,886" },
  { label: "River Network", value: "6,160" },
  { label: "Gauge Records", value: "2 + 2", sub: "unverif." },
  { label: "Feature Rows", value: "33,948" },
] as const;

export function OverviewHero() {
  return (
    <section
      aria-labelledby="hero-central-question"
      className="relative overflow-hidden py-2 sm:py-6"
    >
      {/* Subtle architectural contour backdrop fading gently outward */}
      <svg
        aria-hidden="true"
        viewBox="0 0 960 420"
        className="pointer-events-none absolute -right-16 -top-12 h-[420px] w-[960px] text-ink opacity-[0.035]"
      >
        <g fill="none" stroke="currentColor" strokeWidth="1">
          <ellipse cx="640" cy="180" rx="220" ry="110" />
          <ellipse cx="640" cy="180" rx="340" ry="170" />
          <ellipse cx="640" cy="180" rx="470" ry="235" />
          <ellipse cx="220" cy="300" rx="240" ry="115" />
        </g>
      </svg>

      <HeroSequence className="relative grid grid-cols-1 items-start gap-10 lg:grid-cols-12 lg:gap-12">
        <div className="space-y-6 lg:col-span-7">
          <HeroRevealItem>
            <div className="flex flex-wrap items-center gap-3.5">
              <SentinelShieldMark variant="emblem" className="h-9 w-9 shrink-0" />
              <SentinelWordmark showTagline size="sm" />
              <span className="hidden h-4 w-px bg-line sm:inline-block" aria-hidden="true" />
              <span className="text-xs font-medium text-ink-muted">
                {BRAND_CONFIG.regionLabel}
              </span>
            </div>
          </HeroRevealItem>

          <HeroRevealItem>
            <h2
              id="hero-central-question"
              className="font-display max-w-[18ch] text-3xl font-semibold leading-[1.06] tracking-[-0.035em] text-ink sm:text-[2.6rem] xl:text-[3.05rem]"
            >
              National multi-hazard intelligence grounded in physical truth.
            </h2>
          </HeroRevealItem>

          <HeroRevealItem>
            <p className="max-w-[58ch] text-[15px] leading-[1.7] text-ink-muted sm:text-base">
              Built for India-wide disaster intelligence across{" "}
              <strong className="font-semibold text-ink">36 States &amp; UTs</strong> and{" "}
              <strong className="font-semibold text-ink">736 Districts</strong> (
              <code className="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-[13px] text-ink">
                {BRAND_CONFIG.outputCrs}
              </code>
              ), anchored by the high-resolution{" "}
              <strong className="font-semibold text-ink">Chandrapur flood pilot</strong> (1,886
              village polygons in{" "}
              <code className="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-[13px] text-ink">
                {BRAND_CONFIG.storageCrs}
              </code>
              , 6,160 HydroRIVERS segments) with strict evidence verification.
            </p>
          </HeroRevealItem>

          <HeroRevealItem>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                href="/national/map"
                className="group inline-flex min-h-[44px] items-center gap-2 rounded-lg bg-accent px-5 py-2.5 text-sm font-medium text-accent-fg shadow-sm transition-[background-color,transform] duration-150 hover:bg-accent-strong active:scale-[0.985]"
              >
                <MapLayersIcon className="h-4 w-4" />
                <span>Open India National Map</span>
                <ChevronRightIcon className="h-4 w-4 transition-transform duration-150 group-hover:translate-x-0.5" />
              </Link>
              <Link
                href="/map"
                className="group inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-line bg-surface px-4 py-2 text-sm font-medium text-ink transition-colors hover:bg-surface-hover"
              >
                <span>Chandrapur Pilot Map</span>
                <ChevronRightIcon className="h-4 w-4 transition-transform duration-150 group-hover:translate-x-0.5" />
              </Link>
              <Link
                href="/operations"
                className="group inline-flex min-h-[44px] items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-ink-muted transition-colors hover:bg-surface-hover hover:text-ink"
              >
                <span>Public Operations</span>
                <ChevronRightIcon className="h-4 w-4 transition-transform duration-150 group-hover:translate-x-0.5" />
              </Link>
            </div>
            <p className="mt-2.5 text-xs text-ink-muted">
              Pilot elevation span <span className="font-mono tabular-nums text-ink">83.7–584.1 m</span> ·
              ML impact predictions remain label-gated to prevent fabricated risk scores.
            </p>
          </HeroRevealItem>

          <HeroRevealItem>
            <dl className="grid grid-cols-2 gap-x-6 gap-y-5 border-t border-line pt-6 sm:grid-cols-4 sm:gap-x-0 sm:divide-x sm:divide-line">
              {HERO_METRICS.map((metric, idx) => (
                <div key={metric.label} className={idx === 0 ? "sm:pr-5" : "sm:px-5"}>
                  <dt className="text-xs font-medium text-ink-muted">{metric.label}</dt>
                  <dd className="mt-1.5 whitespace-nowrap font-mono text-2xl font-semibold tracking-tight tabular-nums text-ink sm:text-[1.6rem]">
                    {metric.value}
                    {"sub" in metric && metric.sub ? (
                      <span className="ml-1.5 font-sans text-[11px] font-normal text-ink-muted">
                        {metric.sub}
                      </span>
                    ) : null}
                  </dd>
                </div>
              ))}
            </dl>
          </HeroRevealItem>
        </div>

        <HeroRevealItem className="lg:col-span-5">
          <BasinConfluenceGraphic />
        </HeroRevealItem>
      </HeroSequence>
    </section>
  );
}
