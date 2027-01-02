"use client";

import React, { useEffect, useMemo, useState } from "react";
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
import { verificationTone } from "@/components/national/national-helpers";
import {
  fetchIngestionJobs,
  fetchNationalDataSources,
  publishIngestionJob,
  rollbackIngestionJob,
  stageIngestionJob,
} from "@/lib/national-api";
import type { HistoricalIngestionJobResponse, NationalDatasetItem } from "@/types/national";

const SAMPLE_CSV = `event_name,hazard_id,start_date,latitude,longitude,severity,deaths,source_event_ref
Sample SDMA Flood Bulletin,riverine_flood,2024-08-20,19.96,79.29,high,,sdma-sample-01`;

export function NationalSourcesView() {
  const { hasPermission } = useOpsSession();
  const canVerify = hasPermission("incidents:verify");

  const [sources, setSources] = useState<NationalDatasetItem[]>([]);
  const [jobs, setJobs] = useState<HistoricalIngestionJobResponse[]>([]);
  const [scopeFilter, setScopeFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [loading, setLoading] = useState(true);

  const [sourceName, setSourceName] = useState("SDMA / Research CSV Upload");
  const [filename, setFilename] = useState("historical_events.csv");
  const [contentText, setContentText] = useState("");
  const [isTestData, setIsTestData] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);

  const reloadJobs = async () => {
    try {
      const list = await fetchIngestionJobs();
      setJobs(list);
    } catch {
      // Authorized view when logged out in enforced mode
    }
  };

  useEffect(() => {
    const ctrl = new AbortController();
    fetchNationalDataSources(undefined, undefined, ctrl.signal)
      .then(setSources)
      .finally(() => {
        if (!ctrl.signal.aborted) setLoading(false);
      });
    void reloadJobs();
    return () => ctrl.abort();
  }, []);

  const filteredSources = useMemo(
    () =>
      sources.filter((s) => {
        if (scopeFilter !== "all" && s.scope !== scopeFilter) return false;
        if (statusFilter !== "all" && s.integration_status !== statusFilter) return false;
        return true;
      }),
    [sources, scopeFilter, statusFilter]
  );

  const handleStage = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      const job = await stageIngestionJob({
        source_name: sourceName.trim(),
        filename: filename.trim(),
        content_text: contentText,
        is_test_data: isTestData,
      });
      setFeedback(`Staged job ${job.id.slice(0, 8)} (${job.normalized_preview_json.length} valid / ${job.invalid_records} invalid)`);
      await reloadJobs();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Staging failed");
    }
  };

  const handlePublish = async (jobId: string) => {
    setFeedback(null);
    try {
      const job = await publishIngestionJob(jobId);
      setFeedback(`Published ${job.inserted_records} inserted, ${job.deduplicated_records} deduplicated`);
      await reloadJobs();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Publish failed");
    }
  };

  const handleRollback = async (jobId: string) => {
    setFeedback(null);
    try {
      await rollbackIngestionJob(jobId, "Operator rollback from ingestion desk");
      setFeedback(`Rolled back job ${jobId.slice(0, 8)}`);
      await reloadJobs();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Rollback failed");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeading
        eyebrow="INDIAN & INTERNATIONAL DATA SOURCES · STAGED HISTORICAL INGESTION"
        title="Data Source Provenance & Ingestion Pipeline"
        description="Honest integration ledger distinguishing Integrated open catalogs from Gated/CAPTCHA/Manual Indian agency portals, plus human-reviewed CSV/GeoJSON ingestion."
      />

      <Card className="flex flex-wrap items-center gap-3 p-4">
        <select
          aria-label="Filter source scope"
          value={scopeFilter}
          onChange={(e) => setScopeFilter(e.target.value)}
          className="min-h-10 rounded-lg border border-line bg-surface px-3 text-xs text-ink"
        >
          <option value="all">All Scopes ({sources.length})</option>
          <option value="indian">Indian Agencies &amp; Datasets</option>
          <option value="international">International Catalogs</option>
          <option value="international_open">Open Global GeoBoundaries</option>
        </select>
        <select
          aria-label="Filter integration status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="min-h-10 rounded-lg border border-line bg-surface px-3 text-xs text-ink"
        >
          <option value="all">All Integration States</option>
          <option value="INTEGRATED">INTEGRATED</option>
          <option value="ACQUIRED_METADATA">ACQUIRED_METADATA</option>
          <option value="DISCOVERED_OPEN_PORTAL">DISCOVERED_OPEN_PORTAL</option>
          <option value="GATED_AUTH_REQUIRED">GATED_AUTH_REQUIRED</option>
          <option value="CAPTCHA_BLOCKED">CAPTCHA_BLOCKED</option>
          <option value="MANUAL_EXPORT_REQUIRED">MANUAL_EXPORT_REQUIRED</option>
        </select>
      </Card>

      {loading ? (
        <Skeleton className="h-64 w-full" />
      ) : (
        <ScrollRevealSection immediate className="grid gap-4 md:grid-cols-2">
          {filteredSources.map((src) => (
            <Card key={src.id} className="space-y-2.5 p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-mono text-[10px] uppercase text-ink-muted">
                    {src.scope} · {src.publisher}
                  </p>
                  <h3 className="mt-0.5 font-display text-base font-semibold text-ink">{src.name}</h3>
                </div>
                <StatusBadge tone={verificationTone(src.integration_status)}>
                  {src.integration_status}
                </StatusBadge>
              </div>
              <p className="text-xs text-ink-muted">{src.data_quality_notes}</p>
              <div className="grid gap-1 border-t border-line pt-2 text-[11px] text-ink-muted">
                <span>
                  <strong className="text-ink">Coverage:</strong> {src.coverage} ({src.historical_period})
                </span>
                <span>
                  <strong className="text-ink">Resolution / License:</strong>{" "}
                  {src.spatial_resolution} · {src.license}
                </span>
                <span>
                  <strong className="text-ink">Records Linked:</strong>{" "}
                  <span className="font-mono text-ink">{src.record_count.toLocaleString()}</span>
                </span>
                {src.restrictions && (
                  <span className="text-warn-fg">
                    <strong>Restrictions:</strong> {src.restrictions}
                  </span>
                )}
              </div>
            </Card>
          ))}
        </ScrollRevealSection>
      )}

      <ScrollRevealSection immediate className="grid gap-6 lg:grid-cols-12">
        <Card className="space-y-4 p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h3 className="font-display text-base font-semibold text-ink">
              Stage Historical CSV / GeoJSON Batch
            </h3>
            <Button
              variant="tertiary"
              onClick={() => setContentText(SAMPLE_CSV)}
              className="min-h-7 px-2 text-[11px]"
            >
              Load CSV Template
            </Button>
          </div>
          {!canVerify ? (
            <EmptyState
              title="Officer Role Required"
              description="Sign in with Control Room Operator, DDMA Officer, or Admin privileges to stage and publish historical datasets."
            />
          ) : (
            <form onSubmit={(e) => void handleStage(e)} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2">
                <input
                  required
                  value={sourceName}
                  onChange={(e) => setSourceName(e.target.value)}
                  placeholder="Source org"
                  className="min-h-9 rounded-lg border border-line bg-surface px-2.5 text-ink"
                />
                <input
                  required
                  value={filename}
                  onChange={(e) => setFilename(e.target.value)}
                  placeholder="events.csv or .geojson"
                  className="min-h-9 rounded-lg border border-line bg-surface px-2.5 text-ink"
                />
              </div>
              <textarea
                required
                value={contentText}
                onChange={(e) => setContentText(e.target.value)}
                placeholder="Paste CSV (event_name,hazard_id,start_date,latitude,longitude,severity,deaths,source_event_ref) or GeoJSON FeatureCollection..."
                className="min-h-36 w-full rounded-lg border border-line bg-surface p-2.5 font-mono text-[11px] text-ink"
              />
              <label className="flex items-center gap-2 text-ink-muted">
                <input
                  type="checkbox"
                  checked={isTestData}
                  onChange={(e) => setIsTestData(e.target.checked)}
                />
                Mark staged records as isolated synthetic/drill test data (`is_test_data=true`)
              </label>
              <Button type="submit" variant="primary" className="w-full">
                Run Validation &amp; Geographic Reconciliation
              </Button>
              {feedback && <p className="font-medium text-accent">{feedback}</p>}
            </form>
          )}
        </Card>

        <Card className="space-y-3 p-5 lg:col-span-7">
          <h3 className="font-display text-base font-semibold text-ink">
            Historical Ingestion Jobs &amp; Rollback Ledger ({jobs.length})
          </h3>
          {jobs.length === 0 ? (
            <EmptyState
              title="No staged custom uploads yet"
              description="Built-in national catalogs were loaded deterministically via CLI; staged operator CSV/GeoJSON uploads appear here for approval and rollback."
            />
          ) : (
            <div className="space-y-3">
              {jobs.map((job) => (
                <div key={job.id} className="rounded-xl border border-line p-3.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="font-semibold text-ink">{job.source_name}</span>{" "}
                      <span className="font-mono text-[10px] text-ink-muted">
                        ({job.source_format}) · {job.pipeline_stage}
                      </span>
                    </div>
                    <StatusBadge tone={verificationTone(job.status)}>{job.status}</StatusBadge>
                  </div>
                  <p className="mt-1 font-mono text-[11px] text-ink-muted">
                    Total: {job.total_records} · Inserted: {job.inserted_records} · Dedup:{" "}
                    {job.deduplicated_records} · Invalid: {job.invalid_records}
                  </p>
                  {canVerify && (
                    <div className="mt-2.5 flex flex-wrap gap-2">
                      {job.status === "staged_for_review" && (
                        <Button
                          variant="primary"
                          onClick={() => void handlePublish(job.id)}
                          className="min-h-8 px-3 text-[11px]"
                        >
                          Approve &amp; Publish
                        </Button>
                      )}
                      {job.status === "published" && (
                        <Button
                          variant="danger"
                          onClick={() => void handleRollback(job.id)}
                          className="min-h-8 px-3 text-[11px]"
                        >
                          Rollback Job
                        </Button>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      </ScrollRevealSection>
    </div>
  );
}

