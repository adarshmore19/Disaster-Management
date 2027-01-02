"use client";

import React, { useEffect, useMemo, useState } from "react";
import { ScrollRevealSection } from "@/components/MotionPrimitives";
import { Button, Card, PageHeading, Skeleton, StatusBadge } from "@/components/ui/Primitives";
import {
  HAZARD_CATEGORY_LABELS,
  verificationTone,
} from "@/components/national/national-helpers";
import {
  fetchNationalDigitalTwinLayers,
  fetchNationalHazards,
  fetchNationalPredictionReadiness,
} from "@/lib/national-api";
import type {
  HazardModelReadinessItem,
  HazardTaxonomyItem,
  NationalDigitalTwinLayerItem,
} from "@/types/national";

export function NationalHazardsView() {
  const [hazards, setHazards] = useState<HazardTaxonomyItem[]>([]);
  const [models, setModels] = useState<HazardModelReadinessItem[]>([]);
  const [layers, setLayers] = useState<NationalDigitalTwinLayerItem[]>([]);
  const [category, setCategory] = useState<string>("all");
  const [tab, setTab] = useState<"taxonomy" | "models" | "twin">("taxonomy");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const ctrl = new AbortController();
    Promise.all([
      fetchNationalHazards(undefined, undefined, ctrl.signal),
      fetchNationalPredictionReadiness(undefined, ctrl.signal),
      fetchNationalDigitalTwinLayers(undefined, undefined, ctrl.signal),
    ])
      .then(([h, m, l]) => {
        setHazards(h);
        setModels(m);
        setLayers(l);
      })
      .catch((err) => {
        if (!ctrl.signal.aborted) {
          setError(err instanceof Error ? err.message : "Failed to load hazard modules");
        }
      })
      .finally(() => {
        if (!ctrl.signal.aborted) setLoading(false);
      });
    return () => ctrl.abort();
  }, []);

  const categories = useMemo(
    () => Array.from(new Set(hazards.map((h) => h.parent_category))),
    [hazards]
  );

  const visibleHazards = useMemo(
    () => (category === "all" ? hazards : hazards.filter((h) => h.parent_category === category)),
    [hazards, category]
  );

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-24 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeading
        eyebrow="SCIENTIFIC TAXONOMY · MODEL READINESS · DIGITAL TWIN LAYERS"
        title="Multi-Hazard Intelligence & Modeling Architecture"
        description={`${hazards.length} standardized subtypes across ${categories.length} parent hazard categories, ${models.length} independent prediction pipelines, and ${layers.length} Digital Twin layer specifications.`}
        actions={
          <div className="flex flex-wrap gap-2">
            <Button
              variant={tab === "taxonomy" ? "primary" : "secondary"}
              onClick={() => setTab("taxonomy")}
            >
              Taxonomy ({hazards.length})
            </Button>
            <Button
              variant={tab === "models" ? "primary" : "secondary"}
              onClick={() => setTab("models")}
            >
              Prediction Readiness ({models.length})
            </Button>
            <Button
              variant={tab === "twin" ? "primary" : "secondary"}
              onClick={() => setTab("twin")}
            >
              Digital Twin ({layers.length})
            </Button>
          </div>
        }
      />

      {error && (
        <Card className="p-4 text-sm text-danger-fg">{error}</Card>
      )}

      {tab === "taxonomy" && (
        <ScrollRevealSection immediate className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Button
              variant={category === "all" ? "primary" : "secondary"}
              onClick={() => setCategory("all")}
            >
              All Categories ({hazards.length})
            </Button>
            {categories.map((cat) => (
              <Button
                key={cat}
                variant={category === cat ? "primary" : "secondary"}
                onClick={() => setCategory(cat)}
              >
                {HAZARD_CATEGORY_LABELS[cat] ?? cat}
              </Button>
            ))}
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {visibleHazards.map((h) => (
              <Card key={h.id} className="space-y-3 p-5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                      {HAZARD_CATEGORY_LABELS[h.parent_category] ?? h.parent_category} · {h.id}
                    </span>
                    <h3 className="mt-1 font-display text-base font-semibold text-ink">
                      {h.subtype_name}
                    </h3>
                  </div>
                  <StatusBadge tone={h.historical_event_count > 0 ? "info" : "neutral"}>
                    {h.historical_event_count} events
                  </StatusBadge>
                </div>
                <p className="text-xs leading-relaxed text-ink-muted">{h.description}</p>
                <div className="grid gap-2 border-t border-line pt-3 text-[11px] sm:grid-cols-2">
                  <div>
                    <p className="font-medium text-ink">Key Indian Regions</p>
                    <p className="mt-0.5 text-ink-muted">{h.relevant_regions.slice(0, 3).join(", ")}</p>
                  </div>
                  <div>
                    <p className="font-medium text-ink">Data Inputs Required</p>
                    <p className="mt-0.5 text-ink-muted">{h.data_requirements.slice(0, 3).join(", ")}</p>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </ScrollRevealSection>
      )}

      {tab === "models" && (
        <ScrollRevealSection immediate className="grid gap-4 lg:grid-cols-2">
          {models.map((m) => (
            <Card key={m.id} className="space-y-3 p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="font-mono text-[11px] uppercase text-ink-muted">
                    {m.hazard_category} · {m.id}
                  </span>
                  <h3 className="mt-0.5 font-display text-base font-semibold text-ink">
                    {m.display_name}
                  </h3>
                </div>
                <StatusBadge tone={verificationTone(m.readiness_state)}>
                  {m.readiness_state}
                </StatusBadge>
              </div>
              <p className="text-xs leading-relaxed text-ink-muted">{m.modeling_approach}</p>
              <div className="space-y-2 rounded-lg border border-line bg-surface-muted/40 p-3 text-xs">
                <div>
                  <span className="font-medium text-ink">Available Inputs: </span>
                  <span className="text-ink-muted">{m.available_inputs.join("; ")}</span>
                </div>
                <div>
                  <span className="font-medium text-warn-fg">Explicit Blockers: </span>
                  <span className="text-ink-muted">{m.missing_blockers.join("; ")}</span>
                </div>
                <div>
                  <span className="font-medium text-ink">Validation Strategy: </span>
                  <span className="text-ink-muted">{m.validation_strategy}</span>
                </div>
                <div>
                  <span className="font-medium text-ink">Metrics: </span>
                  <span className="font-mono text-ink-muted">
                    {m.metrics_json ? JSON.stringify(m.metrics_json) : "Not trained (NULL — zero fabricated scores)"}
                  </span>
                </div>
              </div>
              <p className="text-[11px] text-ink-muted">Limitation: {m.limitations}</p>
            </Card>
          ))}
        </ScrollRevealSection>
      )}

      {tab === "twin" && (
        <ScrollRevealSection immediate className="space-y-4">
          <Card className="border-warn-border bg-warn-bg/40 p-4 text-xs text-ink">
            Static terrain (D8 HAND) and historical catalogs are explicitly separated from unbuilt 2D
            hydrodynamic simulations. No layer simulates real-time flood physics unless explicitly verified.
          </Card>
          <div className="grid gap-4 md:grid-cols-2">
            {layers.map((l) => (
              <Card key={l.id} className="space-y-2.5 p-5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                      {l.layer_group.replaceAll("_", " ")} · {l.hazard_scope}
                    </span>
                    <h3 className="mt-1 font-display text-base font-semibold text-ink">{l.title}</h3>
                  </div>
                  <StatusBadge tone={verificationTone(l.readiness)}>{l.readiness}</StatusBadge>
                </div>
                <p className="text-xs text-ink-muted">{l.processing_method}</p>
                <div className="grid gap-1 border-t border-line pt-2 text-[11px] text-ink-muted">
                  <span>
                    <strong className="text-ink">Source:</strong> {l.source} ({l.reference_date})
                  </span>
                  <span>
                    <strong className="text-ink">Coverage:</strong> {l.coverage} ·{" "}
                    <strong className="text-ink">Resolution:</strong> {l.resolution}
                  </span>
                  <span className="text-warn-fg">
                    <strong>Limitations:</strong> {l.limitations}
                  </span>
                </div>
              </Card>
            ))}
          </div>
        </ScrollRevealSection>
      )}
    </div>
  );
}

