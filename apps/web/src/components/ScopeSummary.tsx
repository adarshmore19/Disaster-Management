"use client";

import React from "react";
import { motion, useReducedMotion } from "motion/react";
import { ScrollRevealSection } from "@/components/MotionPrimitives";
import { DISTRICT_LANDCOVER_MEANS } from "@/features/geography/constants/landcover";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";

const EPISTEMIC_LABELS: Array<{
  code: string;
  label: string;
  meaning: string;
  barClass: string;
  tagClass: string;
}> = [
  {
    code: "SRC-01",
    label: "Forecast",
    meaning: "External CWC or Google Flood Hub feed with provider timestamp and age.",
    barClass: "bg-info-border",
    tagClass: "bg-info-bg text-info-fg border-info-border",
  },
  {
    code: "MDL-02",
    label: "Model estimate",
    meaning: "Village impact likelihood from ML model with recorded version and uncertainty.",
    barClass: "bg-model-border",
    tagClass: "bg-model-bg text-model-fg border-model-border",
  },
  {
    code: "BLN-03",
    label: "Baseline estimate",
    meaning: "Transparent rules or logistic-regression benchmark output.",
    barClass: "bg-neutral-border",
    tagClass: "bg-neutral-bg text-neutral-fg border-neutral-border",
  },
  {
    code: "LLM-04",
    label: "Unconfirmed AI suggestion",
    meaning: "LLM-extracted report fields requiring officer review; missing values stay unknown.",
    barClass: "bg-warn-border",
    tagClass: "bg-warn-bg text-warn-fg border-warn-border",
  },
  {
    code: "OFC-05",
    label: "Officer verified",
    meaning: "Human-confirmed record, priority override, or resource assignment.",
    barClass: "bg-ok-border",
    tagClass: "bg-ok-bg text-ok-fg border-ok-border",
  },
];

export function ScopeSummary() {
  const prefersReducedMotion = useReducedMotion();
  return (
    <ScrollRevealSection
      aria-label="Pilot scope and epistemic provenance"
      className="border-t border-line pt-10 sm:pt-12"
    >
      <div className="grid grid-cols-1 gap-12 lg:grid-cols-12">
        {/* Left 5 columns: Editorial scope rules + Chandrapur land-cover mosaic */}
        <section aria-labelledby="phase1-scope-heading" className="space-y-6 lg:col-span-5">
          <div>
            <p className="text-xs font-medium text-ink-muted">
              Chandrapur District · Riverine Only · No Public Alerts
            </p>
            <h2
              id="phase1-scope-heading"
              className="font-display mt-1.5 text-2xl font-semibold tracking-[-0.03em] text-ink"
            >
              Pilot Boundaries &amp; Physical Profile
            </h2>
          </div>

          <dl className="divide-y divide-line text-sm">
            <div className="pb-4">
              <dt className="text-xs font-medium text-ink-muted">Active Phase 1.2–1.3 Scope</dt>
              <dd className="mt-1.5 max-w-[60ch] leading-relaxed text-ink">
                Godavari Basin sub-systems (Wardha, Wainganga, Pranhita): DataMeet locality polygons,
                operator-assisted LGD reconciliation, CWC/INDOFLOODS station metadata, and Copernicus
                DEM / ESA WorldCover feature extraction.
              </dd>
            </div>
            <div className="py-4">
              <dt className="text-xs font-medium text-ink-muted">
                Explicitly Excluded &amp; Blockers
              </dt>
              <dd className="mt-1.5 max-w-[60ch] leading-relaxed text-ink-muted">
                No public evacuation warnings, no route-safety claims, and no invented flood scores.
                Official LGD CSV export remains CAPTCHA-gated (
                <strong className="font-medium text-ink">73</strong> unnamed polygons); Erai
                tributary naming and Ghugus/Ashti coordinates remain unverified.
              </dd>
            </div>
          </dl>

          <div className="space-y-3 border-t border-line pt-4">
            <div className="flex items-baseline justify-between gap-2">
              <span className="text-xs font-semibold text-ink">
                District ESA WorldCover 2021 Mean
              </span>
              <span className="font-mono text-xs tabular-nums text-ink-muted">
                phase1_2_v1 · 1,886 polygons
              </span>
            </div>
            <div
              aria-label="Chandrapur average land cover composition"
              className="flex h-2.5 w-full overflow-hidden rounded-full bg-surface-muted"
            >
              {DISTRICT_LANDCOVER_MEANS.map((seg, i) => (
                <motion.div
                  key={seg.label}
                  initial={prefersReducedMotion ? false : { scaleX: 0 }}
                  whileInView={{ scaleX: 1 }}
                  viewport={{ once: true, amount: 0.2 }}
                  transition={{
                    duration: MOTION_DURATION.data,
                    delay: 0.06 + i * 0.05,
                    ease: MOTION_EASE_OUT_EXPO,
                  }}
                  style={{
                    width: `${seg.pct}%`,
                    transformOrigin: "left",
                    backgroundColor: seg.color,
                  }}
                  title={`${seg.label}: ${seg.pct}%`}
                />
              ))}
            </div>
            <div className="flex flex-wrap gap-x-4 gap-y-1.5 text-xs tabular-nums text-ink-muted">
              {DISTRICT_LANDCOVER_MEANS.map((seg) => (
                <span key={seg.label} className="inline-flex items-center gap-1.5">
                  <span
                    className="inline-block h-2 w-2 rounded-full"
                    style={{ backgroundColor: seg.color }}
                  />
                  <span>
                    {seg.label} <strong className="font-mono font-medium text-ink">{seg.pct}%</strong>
                  </span>
                </span>
              ))}
            </div>
          </div>
        </section>

        {/* Right 7 columns: Epistemic Provenance Ladder */}
        <section aria-labelledby="epistemic-legend-heading" className="lg:col-span-7">
          <div>
            <p className="text-xs font-medium text-ink-muted">Evidence Classification</p>
            <h2
              id="epistemic-legend-heading"
              className="font-display mt-1.5 text-2xl font-semibold tracking-[-0.03em] text-ink"
            >
              Epistemic Trust &amp; Provenance Ladder
            </h2>
            <p className="mt-1.5 max-w-[60ch] text-sm leading-relaxed text-ink-muted">
              Every forecast, ML estimate, or AI extraction is visually isolated by evidence tier
              before an officer confirms operational priority.
            </p>
          </div>

          <ul className="mt-6 divide-y divide-line border-y border-line">
            {EPISTEMIC_LABELS.map((item, idx) => (
              <motion.li
                key={item.label}
                initial={prefersReducedMotion ? false : { opacity: 0, y: 12 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.1 }}
                transition={{
                  duration: MOTION_DURATION.fast,
                  delay: idx * 0.05,
                  ease: MOTION_EASE_OUT_EXPO,
                }}
                className="-mx-2 flex flex-col justify-between gap-2 rounded-lg px-2 py-4 transition-colors hover:bg-surface-hover/45 sm:flex-row sm:items-center sm:gap-6"
              >
                <div className="flex items-center gap-3">
                  <span aria-hidden="true" className={`h-5 w-1 shrink-0 rounded-full ${item.barClass}`} />
                  <span className="shrink-0 whitespace-nowrap font-mono text-xs text-ink-muted">{item.code}</span>
                  <span
                    className={`whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium ${item.tagClass}`}
                  >
                    {item.label}
                  </span>
                </div>
                <p className="pl-4 text-sm leading-relaxed text-ink-muted sm:max-w-md sm:pl-0 sm:text-right">
                  {item.meaning}
                </p>
              </motion.li>
            ))}
          </ul>
        </section>
      </div>
    </ScrollRevealSection>
  );
}
