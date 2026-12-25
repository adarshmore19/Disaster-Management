import React from "react";

const EPISTEMIC_LABELS: Array<{
  label: string;
  meaning: string;
  stripe: string;
}> = [
  {
    label: "Forecast",
    meaning: "External CWC or Google Flood Hub feed with provider timestamp and age.",
    stripe: "border-l-[var(--info-border)]",
  },
  {
    label: "Model estimate",
    meaning: "Village impact likelihood from ML model with recorded version and uncertainty.",
    stripe: "border-l-[var(--info-border)]",
  },
  {
    label: "Baseline estimate",
    meaning: "Transparent rules or logistic-regression benchmark output.",
    stripe: "border-l-line-strong",
  },
  {
    label: "Unconfirmed AI suggestion",
    meaning: "LLM-extracted report fields requiring officer review; missing values stay unknown.",
    stripe: "border-l-[var(--warn-border)]",
  },
  {
    label: "Officer verified",
    meaning: "Human-confirmed record, priority override, or resource assignment.",
    stripe: "border-l-[var(--ok-border)]",
  },
];

export function ScopeSummary() {
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
      <section
        aria-labelledby="phase1-scope-heading"
        className="rounded border border-line bg-surface p-4 lg:col-span-5"
      >
        <div className="flex items-center justify-between gap-2 border-b border-line pb-2.5">
          <h2 id="phase1-scope-heading" className="text-sm font-semibold text-ink">
            Pilot Scope &amp; Central Question
          </h2>
          <span className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
            Chandrapur · MH
          </span>
        </div>

        <p className="mt-3 rounded-[3px] border border-line bg-surface-raised px-3 py-2 text-sm font-medium text-ink">
          Which villages or wards need attention, in what order, and why?
        </p>

        <dl className="mt-3 divide-y divide-line text-xs">
          <div className="py-2">
            <dt className="font-semibold text-ink">Active Pilot Coverage (Phase 1.2)</dt>
            <dd className="mt-1 leading-relaxed text-ink-muted">
              Chandrapur District (Godavari Basin; Wardha, Wainganga, and Erai systems): PostGIS
              locality polygons, operator-assisted LGD reconciliation, HydroRIVERS DAG attribution,
              stationary gauge metadata, and Copernicus DEM / ESA WorldCover features.
            </dd>
          </div>
          <div className="pt-2">
            <dt className="font-semibold text-ink">Hard Safety Boundaries</dt>
            <dd className="mt-1 leading-relaxed text-ink-muted">
              No model-generated public warnings, no autonomous evacuation orders, no route-safety
              claims, and no fabricated live flood counts or predictions.
            </dd>
          </div>
        </dl>
      </section>

      <section
        aria-labelledby="epistemic-legend-heading"
        className="rounded border border-line bg-surface p-4 lg:col-span-7"
      >
        <div className="flex items-center justify-between gap-2 border-b border-line pb-2.5">
          <h2 id="epistemic-legend-heading" className="text-sm font-semibold text-ink">
            Information Trust &amp; Epistemic Distinctions
          </h2>
          <span className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
            Provenance Rule
          </span>
        </div>
        <p className="mt-2.5 text-xs text-ink-muted">
          Every downstream score, extraction, or map indicator separates provenance state cleanly:
        </p>
        <ul className="mt-2.5 space-y-1.5">
          {EPISTEMIC_LABELS.map((item) => (
            <li
              key={item.label}
              className={`rounded-[3px] border border-line border-l-2 ${item.stripe} bg-surface-raised px-3 py-1.5 text-xs`}
            >
              <span className="font-semibold text-ink">{item.label}:</span>{" "}
              <span className="text-ink-muted">{item.meaning}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
