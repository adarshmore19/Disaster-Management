"use client";

import React, { useEffect, useState } from "react";
import { ScrollRevealSection } from "@/components/MotionPrimitives";
import { useOpsSession } from "@/components/OpsSessionProvider";
import {
  Button,
  Card,
  EmptyState,
  PageHeading,
  Skeleton,
  StatusBadge,
} from "@/components/ui/Primitives";
import { IncidentImageGallery } from "@/components/national/IncidentImageGallery";
import {
  HAZARD_CATEGORY_LABELS,
  formatNullableCount,
  severityTone,
  verificationTone,
} from "@/components/national/national-helpers";
import {
  fetchDisasterTimeline,
  fetchHistoricalDisasterDetail,
  fetchHistoricalDisasters,
  reviewHistoricalDisaster,
} from "@/lib/national-api";
import type {
  DisasterTimelineBucket,
  HistoricalDisasterDetailResponse,
  HistoricalDisasterSummary,
} from "@/types/national";

export function NationalDisastersView() {
  const { hasPermission } = useOpsSession();
  const canVerify = hasPermission("incidents:verify");

  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [stateName, setStateName] = useState("");
  const [severity, setSeverity] = useState("");
  const [verStatus, setVerStatus] = useState("");
  const [yearFrom, setYearFrom] = useState<string>("");
  const [yearTo, setYearTo] = useState<string>("");
  const [verifiedImagesOnly, setVerifiedImagesOnly] = useState(false);
  const [offset, setOffset] = useState(0);

  const [disasters, setDisasters] = useState<HistoricalDisasterSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [timeline, setTimeline] = useState<DisasterTimelineBucket[]>([]);
  const [selected, setSelected] = useState<HistoricalDisasterDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [reviewReason, setReviewReason] = useState("");
  const [reviewTargetStatus, setReviewTargetStatus] = useState("VERIFIED");
  const [reviewFeedback, setReviewFeedback] = useState<string | null>(null);

  useEffect(() => {
    const ctrl = new AbortController();
    setLoading(true);
    fetchHistoricalDisasters(
      {
        q: q.trim() || undefined,
        hazard_category: category || undefined,
        state_name: stateName.trim() || undefined,
        severity: severity || undefined,
        verification_status: verStatus || undefined,
        year_from: yearFrom ? Number(yearFrom) : undefined,
        year_to: yearTo ? Number(yearTo) : undefined,
        verified_images_only: verifiedImagesOnly || undefined,
        limit: 40,
        offset,
      },
      undefined,
      ctrl.signal
    )
      .then((res) => {
        setDisasters(res.items);
        setTotal(res.total);
      })
      .finally(() => {
        if (!ctrl.signal.aborted) setLoading(false);
      });
    return () => ctrl.abort();
  }, [q, category, stateName, severity, verStatus, yearFrom, yearTo, verifiedImagesOnly, offset]);

  useEffect(() => {
    const ctrl = new AbortController();
    fetchDisasterTimeline(
      { hazard_category: category || undefined, state_name: stateName.trim() || undefined },
      undefined,
      ctrl.signal
    )
      .then((res) => setTimeline(res.buckets.slice(-40)))
      .catch(() => {});
    return () => ctrl.abort();
  }, [category, stateName]);

  const inspectDisaster = async (id: string) => {
    setReviewFeedback(null);
    const detail = await fetchHistoricalDisasterDetail(id);
    setSelected(detail);
  };

  const handleSubmitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || reviewReason.trim().length < 5) return;
    try {
      await reviewHistoricalDisaster(selected.disaster.id, {
        verification_status: reviewTargetStatus,
        confidence_level: reviewTargetStatus === "VERIFIED" ? "high" : "medium",
        reason: reviewReason.trim(),
      });
      setReviewReason("");
      setReviewFeedback(`Updated status to ${reviewTargetStatus}`);
      const refreshed = await fetchHistoricalDisasterDetail(selected.disaster.id);
      setSelected(refreshed);
      setDisasters((prev) =>
        prev.map((d) => (d.id === refreshed.disaster.id ? refreshed.disaster : d))
      );
    } catch (err) {
      setReviewFeedback(err instanceof Error ? err.message : "Review failed");
    }
  };

  const maxBucket = Math.max(1, ...timeline.map((b) => b.total));

  return (
    <div className="space-y-6">
      <PageHeading
        eyebrow="INDIA HISTORICAL DISASTER REGISTRY · MULTI-SOURCE DEDUPLICATION"
        title="Historical Multi-Hazard Event Registry"
        description="Official NOAA NGDC earthquakes/tsunamis, USGS ComCat seismicity, NOAA IBTrACS cyclone corridors, and NASA EONET alerts. Missing values remain NULL."
      />

      <Card className="space-y-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-xs font-medium text-ink">
            Annual Event Distribution (Recent {timeline.length} Active Years · click bar to filter)
          </p>
          {(yearFrom || yearTo) && (
            <Button
              variant="tertiary"
              onClick={() => {
                setYearFrom("");
                setYearTo("");
                setOffset(0);
              }}
              className="min-h-7 px-2 text-[11px]"
            >
              Clear Year Filter ({yearFrom}–{yearTo})
            </Button>
          )}
        </div>
        {timeline.length > 0 ? (
          <div className="flex h-24 items-end gap-1 overflow-x-auto border-b border-line pb-1">
            {timeline.map((b) => {
              const heightPct = Math.max(8, Math.round((b.total / maxBucket) * 100));
              const active = yearFrom === String(b.year) && yearTo === String(b.year);
              return (
                <button
                  key={b.year}
                  type="button"
                  title={`${b.year}: ${b.total} events`}
                  onClick={() => {
                    setYearFrom(String(b.year));
                    setYearTo(String(b.year));
                    setOffset(0);
                  }}
                  className={`flex min-w-[14px] flex-1 flex-col items-center justify-end gap-1 rounded-t transition-opacity hover:opacity-90 ${
                    active ? "ring-1 ring-accent" : ""
                  }`}
                >
                  <span
                    className={`w-full rounded-t ${active ? "bg-accent" : "bg-accent/55"}`}
                    style={{ height: `${heightPct}%` }}
                  />
                </button>
              );
            })}
          </div>
        ) : (
          <p className="text-xs text-ink-muted">No dated events match current filter.</p>
        )}
      </Card>

      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <input
            type="search"
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setOffset(0);
            }}
            placeholder="Search event, district, code..."
            className="min-h-10 rounded-lg border border-line bg-surface px-3 text-xs text-ink lg:col-span-2"
          />
          <select
            aria-label="Filter hazard category"
            value={category}
            onChange={(e) => {
              setCategory(e.target.value);
              setOffset(0);
            }}
            className="min-h-10 rounded-lg border border-line bg-surface px-3 text-xs text-ink"
          >
            <option value="">All Hazard Categories</option>
            {Object.entries(HAZARD_CATEGORY_LABELS).map(([k, lbl]) => (
              <option key={k} value={k}>
                {lbl}
              </option>
            ))}
          </select>
          <input
            type="text"
            value={stateName}
            onChange={(e) => {
              setStateName(e.target.value);
              setOffset(0);
            }}
            placeholder="State (e.g. Maharashtra)"
            className="min-h-10 rounded-lg border border-line bg-surface px-3 text-xs text-ink"
          />
          <select
            aria-label="Filter severity"
            value={severity}
            onChange={(e) => {
              setSeverity(e.target.value);
              setOffset(0);
            }}
            className="min-h-10 rounded-lg border border-line bg-surface px-3 text-xs text-ink"
          >
            <option value="">All Severities</option>
            <option value="catastrophic">Catastrophic</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <select
            aria-label="Filter verification status"
            value={verStatus}
            onChange={(e) => {
              setVerStatus(e.target.value);
              setOffset(0);
            }}
            className="min-h-10 rounded-lg border border-line bg-surface px-3 text-xs text-ink"
          >
            <option value="">All Verification States</option>
            <option value="VERIFIED">Verified</option>
            <option value="PARTIALLY_VERIFIED">Partially Verified</option>
            <option value="NEEDS_REVIEW">Needs Review</option>
            <option value="CONFLICTED">Conflicted</option>
            <option value="REJECTED">Rejected</option>
          </select>
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3 text-xs text-ink-muted">
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-ink">
            <input
              type="checkbox"
              checked={verifiedImagesOnly}
              onChange={(e) => {
                setVerifiedImagesOnly(e.target.checked);
                setOffset(0);
              }}
            />
            <span>Only show events with verified incident imagery</span>
          </label>
          <span>Evidence imagery stays unpopulated until verified open-license sources are linked.</span>
        </div>
      </Card>

      <ScrollRevealSection immediate className="grid gap-6 lg:grid-cols-12">
        <Card className="space-y-4 p-5 lg:col-span-7">
          <div className="flex items-center justify-between text-xs text-ink-muted">
            <span>
              Matching Events: <strong className="text-ink">{total.toLocaleString()}</strong>
            </span>
            <div className="flex items-center gap-2">
              <Button
                variant="secondary"
                disabled={offset === 0}
                onClick={() => setOffset((o) => Math.max(0, o - 40))}
                className="min-h-8 px-2.5 text-[11px]"
              >
                Prev
              </Button>
              <Button
                variant="secondary"
                disabled={offset + 40 >= total}
                onClick={() => setOffset((o) => o + 40)}
                className="min-h-8 px-2.5 text-[11px]"
              >
                Next
              </Button>
            </div>
          </div>

          {loading ? (
            <Skeleton className="h-72 w-full" />
          ) : disasters.length === 0 ? (
            <EmptyState
              title="No disasters match current filters"
              description="Widen your hazard, state, or year range filter."
            />
          ) : (
            <div className="max-h-[540px] divide-y divide-line overflow-y-auto rounded-lg border border-line">
              {disasters.map((d) => (
                <button
                  key={d.id}
                  type="button"
                  onClick={() => void inspectDisaster(d.id)}
                  className={`block w-full px-3.5 py-3 text-left text-xs transition-colors hover:bg-surface-hover/50 ${
                    selected?.disaster.id === d.id ? "bg-accent/10" : ""
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium text-ink">{d.event_name}</span>
                    <div className="flex flex-wrap gap-1.5">
                      <StatusBadge tone={severityTone(d.severity)}>{d.severity}</StatusBadge>
                      <StatusBadge tone={verificationTone(d.verification_status)}>
                        {d.verification_status}
                      </StatusBadge>
                      {(d.image_count ?? 0) > 0 && (
                        <StatusBadge tone="info">{d.image_count} IMG</StatusBadge>
                      )}
                      {d.conflicting_reports_flag && (
                        <StatusBadge tone="warning">CONFLICT</StatusBadge>
                      )}
                    </div>
                  </div>
                  <p className="mt-1 font-mono text-[11px] text-ink-muted">
                    {d.start_date ?? "Unknown date"} · {d.hazard_id} ·{" "}
                    {[d.district_name, d.state_name].filter(Boolean).join(", ") || d.location_accuracy}{" "}
                    · Deaths: {formatNullableCount(d.deaths)} · {d.primary_source_org}
                  </p>
                </button>
              ))}
            </div>
          )}
        </Card>

        <Card className="space-y-4 p-5 lg:col-span-5">
          {!selected ? (
            <EmptyState
              title="Inspect Multi-Source Evidence"
              description="Select any disaster record to inspect agency evidence records, conflicting damage figures, and officer review history."
            />
          ) : (
            <div className="space-y-4">
              <div className="border-b border-line pb-3">
                <p className="font-mono text-[10px] text-ink-muted">
                  {selected.disaster.event_code} · {selected.disaster.location_accuracy}
                </p>
                <h3 className="mt-1 font-display text-lg font-semibold text-ink">
                  {selected.disaster.event_name}
                </h3>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <StatusBadge tone={severityTone(selected.disaster.severity)}>
                    {selected.disaster.severity}
                  </StatusBadge>
                  <StatusBadge tone={verificationTone(selected.disaster.verification_status)}>
                    {selected.disaster.verification_status}
                  </StatusBadge>
                  {selected.disaster.conflicting_reports_flag && (
                    <StatusBadge tone="warning">MULTI-SOURCE CONFLICT</StatusBadge>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-lg bg-surface-muted/40 p-2.5">
                  <p className="text-[11px] text-ink-muted">Deaths / Injuries</p>
                  <p className="font-mono font-semibold tabular-nums text-ink">
                    {formatNullableCount(selected.disaster.deaths)} /{" "}
                    {formatNullableCount(selected.disaster.injuries)}
                  </p>
                </div>
                <div className="rounded-lg bg-surface-muted/40 p-2.5">
                  <p className="text-[11px] text-ink-muted">Date &amp; Precision</p>
                  <p className="font-mono font-semibold text-ink">
                    {selected.disaster.start_date ?? "NULL"} ({selected.disaster.date_precision})
                  </p>
                </div>
                <div className="col-span-2 rounded-lg bg-surface-muted/40 p-2.5">
                  <p className="text-[11px] text-ink-muted">Source Severity &amp; Damage</p>
                  <p className="font-mono text-[11px] text-ink">
                    {selected.disaster.original_source_severity ?? "Not specified"}
                    {selected.building_damage ? ` · ${selected.building_damage}` : ""}
                  </p>
                </div>
              </div>

              {selected.data_limitations && (
                <p className="rounded-lg border border-line bg-surface-muted/30 p-2.5 text-[11px] text-ink-muted">
                  <strong className="text-ink">Limitation:</strong> {selected.data_limitations}
                </p>
              )}

              <IncidentImageGallery images={selected.images ?? []} />

              <div>
                <p className="mb-2 text-xs font-semibold text-ink">
                  Linked Agency Source Records ({selected.sources.length})
                </p>
                <div className="max-h-48 space-y-2 overflow-y-auto">
                  {selected.sources.map((s) => (
                    <div key={s.id} className="rounded-lg border border-line p-2.5 text-[11px]">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-ink">{s.source_org}</span>
                        <span className="font-mono text-ink-muted">{s.source_event_ref}</span>
                      </div>
                      <p className="mt-1 text-ink-muted">
                        Severity: {s.reported_severity ?? "NULL"} · Deaths:{" "}
                        {formatNullableCount(s.reported_deaths)}
                      </p>
                      {s.conflict_notes && (
                        <p className="mt-1 font-medium text-warn-fg">{s.conflict_notes}</p>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {canVerify && (
                <form
                  onSubmit={(e) => void handleSubmitReview(e)}
                  className="space-y-2.5 border-t border-line pt-3"
                >
                  <p className="text-xs font-semibold text-ink">Officer Evidence Verification</p>
                  <select
                    aria-label="Review status"
                    value={reviewTargetStatus}
                    onChange={(e) => setReviewTargetStatus(e.target.value)}
                    className="min-h-9 w-full rounded-lg border border-line bg-surface px-2.5 text-xs text-ink"
                  >
                    <option value="VERIFIED">VERIFIED</option>
                    <option value="PARTIALLY_VERIFIED">PARTIALLY_VERIFIED</option>
                    <option value="CONFLICTED">CONFLICTED</option>
                    <option value="REJECTED">REJECTED</option>
                  </select>
                  <textarea
                    required
                    minLength={5}
                    value={reviewReason}
                    onChange={(e) => setReviewReason(e.target.value)}
                    placeholder="Document verification evidence or conflict rationale (min 5 chars)..."
                    className="min-h-16 w-full rounded-lg border border-line bg-surface p-2 text-xs text-ink"
                  />
                  <Button type="submit" variant="primary" className="w-full">
                    Record Officer Decision
                  </Button>
                  {reviewFeedback && (
                    <p className="text-xs font-medium text-accent">{reviewFeedback}</p>
                  )}
                </form>
              )}
            </div>
          )}
        </Card>
      </ScrollRevealSection>
    </div>
  );
}

