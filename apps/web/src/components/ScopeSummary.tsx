"use client";

import React from "react";
import { motion } from "motion/react";
import { DISTRICT_LANDCOVER_MEANS } from "@/features/geography/constants/landcover";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";

const EPISTEMIC_LABELS: Array<{
  code: string;
  label: string;
  meaning: string;
  stripe: string;
  tagClass: string;
}> = [
  {
    code: "SRC-01",
    label: "Forecast",
    meaning: "External CWC or Google Flood Hub feed with provider timestamp and age.",
    stripe: "border-l-info-border",
    tagClass: "bg-info-bg text-info-fg border-info-border",
  },
  {
    code: "MDL-02",
    label: "Model estimate",
    meaning: "Village impact likelihood from ML model with recorded version and uncertainty.",
    stripe: "border-l-info-border",
    tagClass: "bg-info-bg text-info-fg border-info-border",
  },
  {
    code: "BLN-03",
    label: "Baseline estimate",
    meaning: "Transparent rules or logistic-regression benchmark output.",
    stripe: "border-l-neutral-border",
    tagClass: "bg-neutral-bg text-neutral-fg border-neutral-border",
  },
  {
    code: "LLM-04",
    label: "Unconfirmed AI suggestion",
    meaning: "LLM-extracted report fields requiring officer review; missing values stay unknown.",
    stripe: "border-l-warn-border",
    tagClass: "bg-warn-bg text-warn-fg border-warn-border",
  },
  {
    code: "OFC-05",
    label: "Officer verified",
    meaning: "Human-confirmed record, priority override, or resource assignment.",
    stripe: "border-l-ok-border",
    tagClass: "bg-ok-bg text-ok-fg border-ok-border",
  },
];

export function ScopeSummary() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, delay: 0.1, ease: MOTION_EASE_OUT_EXPO }}
      className="grid grid-cols-1 gap-8 lg:grid-cols-12"
    >
      {/* Left 5 columns: Editorial scope rules + Chandrapur land-cover mosaic */}
      <section aria-labelledby="phase1-scope-heading" className="space-y-4 lg:col-span-5">
        <div className="border-b border-line-strong pb-2">
          <h2 id="phase1-scope-heading" className="font-display text-[17px] font-semibold text-ink">
            03 / Pilot Boundaries &amp; Physical Profile
          </h2>
          <p className="mt-0.5 font-mono text-[11px] text-ink-muted">
            Chandrapur District · Riverine Only · No Public Alerts
          </p>
        </div>

        <dl className="divide-y divide-line text-xs">
          <div className="pb-3">
            <dt className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Active Phase 1.2–1.3 Scope
            </dt>
            <dd className="mt-1.5 max-w-[68ch] leading-relaxed text-ink">
              Godavari Basin sub-systems (Wardha, Wainganga, Pranhita): DataMeet locality polygons,
              operator-assisted LGD reconciliation, CWC/INDOFLOODS station metadata, and Copernicus
              DEM / ESA WorldCover feature extraction.
            </dd>
          </div>
          <div className="py-3">
            <dt className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Explicitly Excluded &amp; Blockers
            </dt>
            <dd className="mt-1.5 max-w-[68ch] leading-relaxed text-ink-muted">
              No public evacuation warnings, no route-safety claims, and no invented flood scores.
              Official LGD CSV export remains CAPTCHA-gated (<strong className="text-ink">73</strong>{" "}
              unnamed polygons); Erai tributary naming and Ghugus/Ashti coordinates remain unverified.
            </dd>
          </div>
        </dl>

        {/* Visual Data Motif: Observed District ESA WorldCover Mosaic Bar */}
        <div className="rounded-[6px] border border-line bg-surface p-3.5">
          <div className="flex items-center justify-between gap-2">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink">
              District ESA WorldCover 2021 Mean
            </span>
            <span className="font-mono text-[11px] tabular-nums text-ink-muted">
              phase1_2_v1 · 1,886 polygons
            </span>
          </div>
          <div
            aria-label="Chandrapur average land cover composition"
            className="mt-2 flex h-3 w-full overflow-hidden rounded-[2px] border border-line bg-surface-muted"
          >
            {DISTRICT_LANDCOVER_MEANS.map((seg, i) => (
              <motion.div
                key={seg.label}
                initial={{ scaleX: 0 }}
                animate={{ scaleX: 1 }}
                transition={{
                  duration: MOTION_DURATION.data,
                  delay: 0.08 + i * 0.04,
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
          <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[11px] tabular-nums text-ink-muted">
            {DISTRICT_LANDCOVER_MEANS.map((seg) => (
              <span key={seg.label} className="inline-flex items-center gap-1.5">
                <span
                  className="inline-block h-2 w-2 rounded-[1px]"
                  style={{ backgroundColor: seg.color }}
                />
                <span>
                  {seg.label} <strong className="font-mono text-ink">{seg.pct}%</strong>
                </span>
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* Right 7 columns: Epistemic Provenance Ladder */}
      <section aria-labelledby="epistemic-legend-heading" className="lg:col-span-7">
        <div className="border-b border-line-strong pb-2">
          <h2 id="epistemic-legend-heading" className="font-display text-[17px] font-semibold text-ink">
            04 / Epistemic Trust &amp; Provenance Ladder
          </h2>
          <p className="mt-0.5 text-xs text-ink-muted">
            Every future forecast, ML estimate, or AI extraction is visually isolated by evidence
            tier before an officer confirms priority:
          </p>
        </div>

        <ul className="mt-3 divide-y divide-line rounded-[6px] border border-line bg-surface">
          {EPISTEMIC_LABELS.map((item, idx) => (
            <motion.li
              key={item.label}
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: MOTION_DURATION.fast, delay: 0.08 + idx * 0.03 }}
              className={`flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-l-[3px] px-4 py-3 ${item.stripe}`}
            >
              <div className="flex items-center gap-2.5">
                <span className="font-mono text-[11px] text-ink-muted">{item.code}</span>
                <span
                  className={`rounded-[2px] border px-2 py-0.5 font-mono text-[11px] font-semibold ${item.tagClass}`}
                >
                  {item.label}
                </span>
              </div>
              <p className="text-xs text-ink-muted sm:max-w-md sm:text-right">{item.meaning}</p>
            </motion.li>
          ))}
        </ul>
      </section>
    </motion.div>
  );
}
