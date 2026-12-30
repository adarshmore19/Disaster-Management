"use client";

import React, { useState } from "react";
import { DownloadIcon } from "@/components/Icons";
import {
  ApiClientError,
  fetchReconciliationDecisions,
  fetchReconciliationSummary,
  getReconciliationReportUrl,
  submitReconciliationDecision,
  uploadLgdCsv,
} from "@/lib/api-client";
import type { LgdDecisionSummary, LgdReconciliationSummaryResponse } from "@/types/api";

interface LgdReconciliationPanelProps {
  reconciliationSummary: LgdReconciliationSummaryResponse | null;
  reviewQueue: LgdDecisionSummary[];
  onReconciliationUpdated: (
    summary: LgdReconciliationSummaryResponse,
    queue?: LgdDecisionSummary[]
  ) => void;
  selectedLocalityId: number | null;
  onRefreshSelectedLocality: (localityId: number) => void;
}

function formatLgdReferenceLabel(status: string): string {
  switch (status) {
    case "BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED":
      return "Awaiting Manual LGD CSV Export";
    case "RECONCILED":
    case "IMPORTED":
      return "LGD Reference Loaded";
    default:
      return status.replace(/_/g, " ");
  }
}

export function LgdReconciliationPanel({
  reconciliationSummary,
  reviewQueue,
  onReconciliationUpdated,
  selectedLocalityId,
  onRefreshSelectedLocality,
}: LgdReconciliationPanelProps) {
  const [lgdUploadStatus, setLgdUploadStatus] = useState<string | null>(null);
  const [lgdUploading, setLgdUploading] = useState(false);
  const [decisionBusyId, setDecisionBusyId] = useState<number | null>(null);

  const handleLgdFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLgdUploading(true);
    setLgdUploadStatus(null);
    try {
      const text = await file.text();
      const updated = await uploadLgdCsv({
        file_name: file.name,
        csv_content: text,
        apply_exact_matches: false,
        created_by: "console_operator",
      });
      const decRes = await fetchReconciliationDecisions({
        limit: 15,
        decision_status: "pending_review",
      });
      onReconciliationUpdated(updated, decRes.items);
      setLgdUploadStatus(
        `Validated ${file.name}: ${updated.exact_matches} exact, ${updated.probable_matches} probable, ${updated.ambiguous_matches} ambiguous, ${updated.unmatched_localities} unmatched.`
      );
    } catch (err) {
      setLgdUploadStatus(
        err instanceof ApiClientError ? `Validation failed: ${err.message}` : "LGD upload failed."
      );
    } finally {
      setLgdUploading(false);
      e.target.value = "";
    }
  };

  const handleDecisionAction = async (
    decision: LgdDecisionSummary,
    action: "confirm" | "reject"
  ) => {
    setDecisionBusyId(decision.id);
    try {
      await submitReconciliationDecision(decision.id, {
        action,
        decided_by: "console_operator",
        lgd_code: action === "confirm" ? decision.candidate_lgd_code : null,
        note: `Operator ${action} via console review`,
      });
      const [recRes, decRes] = await Promise.all([
        fetchReconciliationSummary(),
        fetchReconciliationDecisions({ limit: 15, decision_status: "pending_review" }),
      ]);
      onReconciliationUpdated(recRes, decRes.items);
      if (selectedLocalityId === decision.locality_id) {
        onRefreshSelectedLocality(decision.locality_id);
      }
    } catch (err) {
      setLgdUploadStatus(
        err instanceof ApiClientError ? err.message : "Failed to save manual decision."
      );
    } finally {
      setDecisionBusyId(null);
    }
  };

  return (
    <div className="p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-3">
        <div>
          <h2 className="font-display text-[17px] font-semibold text-ink">
            Administrative LGD Reconciliation Desk
          </h2>
          <p className="mt-0.5 max-w-[68ch] text-xs text-ink-muted">
            Not every DataMeet polygon is a confirmed Census/LGD village (73 unnamed polygons, 7
            duplicate Census codes, 45 duplicate name/taluka groups). Official LGD export is
            CAPTCHA-gated; upload an operator-exported LGD CSV below.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <a
            href={getReconciliationReportUrl("json")}
            download="chandrapur_reconciliation_report.json"
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-[4px] border border-line-strong bg-surface-raised px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover hover:border-accent sm:min-h-[36px]"
          >
            <DownloadIcon className="h-3.5 w-3.5 text-accent" />
            <span>Download Report (JSON)</span>
          </a>
          <a
            href={getReconciliationReportUrl("csv")}
            download="chandrapur_reconciliation_report.csv"
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-[4px] border border-line-strong bg-surface-raised px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover hover:border-accent sm:min-h-[36px]"
          >
            <DownloadIcon className="h-3.5 w-3.5 text-accent" />
            <span>Download Report (CSV)</span>
          </a>
        </div>
      </div>

      {reconciliationSummary && (
        <dl className="mt-4 grid grid-cols-2 divide-y divide-line rounded-[4px] border border-line bg-surface-raised text-xs sm:grid-cols-3 lg:grid-cols-6 lg:divide-x lg:divide-y-0">
          <div className="border-l-2 border-l-warn-border p-3">
            <dt className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Reference State
            </dt>
            <dd className="mt-1 text-xs font-semibold text-warn-fg">
              {formatLgdReferenceLabel(reconciliationSummary.lgd_reference_status)}
              <span className="mt-0.5 block break-all font-mono text-[10px] font-normal text-ink-muted">
                {reconciliationSummary.lgd_reference_status}
              </span>
            </dd>
          </div>
          <div className="p-3">
            <dt className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Locality Polygons
            </dt>
            <dd className="mt-1 font-mono text-base font-semibold tabular-nums text-ink">
              {reconciliationSummary.total_locality_polygons}
            </dd>
          </div>
          <div className="p-3">
            <dt className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Confirmed LGD
            </dt>
            <dd className="mt-1 font-mono text-base font-semibold tabular-nums text-ink">
              {reconciliationSummary.confirmed_lgd_count}
            </dd>
          </div>
          <div className="p-3">
            <dt className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Unreconciled
            </dt>
            <dd className="mt-1 font-mono text-base font-semibold tabular-nums text-warn-fg">
              {reconciliationSummary.unreconciled_count}
            </dd>
          </div>
          <div className="p-3">
            <dt className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Unnamed Polygons
            </dt>
            <dd className="mt-1 font-mono text-base font-semibold tabular-nums text-ink">
              {reconciliationSummary.unnamed_polygons_count}
            </dd>
          </div>
          <div className="p-3">
            <dt className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Dup Census / Name
            </dt>
            <dd className="mt-1 font-mono text-base font-semibold tabular-nums text-ink">
              {reconciliationSummary.duplicate_census_code_count} /{" "}
              {reconciliationSummary.duplicate_name_in_taluka_count}
            </dd>
          </div>
        </dl>
      )}

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-[4px] border border-line bg-surface-raised p-3.5 text-xs">
        <div>
          <label htmlFor="lgd-csv-input" className="font-semibold text-ink">
            Upload Official LGD Village CSV (UTF-8)
          </label>
          <p className="text-[11px] text-ink-muted">
            Validates headers &amp; classifies matches into exact / probable / ambiguous / unmatched
            buckets without silent merges.
          </p>
        </div>
        <input
          id="lgd-csv-input"
          type="file"
          accept=".csv,text/csv"
          disabled={lgdUploading}
          onChange={(e) => void handleLgdFileUpload(e)}
          className="min-h-[44px] text-xs text-ink-muted file:mr-2 file:min-h-[36px] file:rounded-[4px] file:border file:border-line-strong file:bg-surface-muted file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-ink sm:min-h-[36px]"
        />
      </div>
      {lgdUploadStatus && (
        <p role="status" className="mt-2 text-xs font-medium text-ink">
          {lgdUploadStatus}
        </p>
      )}

      {reviewQueue.some((d) => d.candidate_lgd_code !== null) && (
        <div className="mt-4 overflow-x-auto rounded-[4px] border border-line bg-surface-raised">
          <h3 className="border-b border-line bg-surface-muted px-3 py-2 font-mono text-[11px] font-semibold uppercase tracking-wider text-ink">
            Pending Operator Confirmation Candidates
          </h3>
          <table className="min-w-full divide-y divide-line text-xs">
            <thead className="bg-surface text-left font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              <tr>
                <th scope="col" className="px-3 py-2">
                  Locality
                </th>
                <th scope="col" className="px-3 py-2">
                  Category / Rule
                </th>
                <th scope="col" className="px-3 py-2">
                  Candidate LGD
                </th>
                <th scope="col" className="px-3 py-2">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {reviewQueue
                .filter((d) => d.candidate_lgd_code !== null)
                .map((dec) => {
                  const isBusy = decisionBusyId === dec.id;
                  return (
                    <tr key={dec.id} className="hover:bg-surface-hover">
                      <td className="px-3 py-2 text-ink">
                        {dec.locality_name} ({dec.sub_district_name ?? "—"})
                      </td>
                      <td className="px-3 py-2 font-mono text-[11px] text-ink-muted">
                        {dec.match_category} · {dec.matching_rule}
                      </td>
                      <td className="px-3 py-2 font-mono tabular-nums text-ink">
                        {dec.candidate_lgd_code} ({dec.candidate_village_name ?? ""})
                      </td>
                      <td className="space-x-2 px-3 py-2">
                        <button
                          type="button"
                          disabled={isBusy}
                          aria-busy={isBusy}
                          onClick={() => void handleDecisionAction(dec, "confirm")}
                          className="min-h-[44px] rounded-[4px] border border-ok-border bg-ok-bg px-3 py-1.5 text-xs font-medium text-ok-fg transition-colors hover:opacity-90 disabled:opacity-50 sm:min-h-[36px]"
                        >
                          Confirm
                        </button>
                        <button
                          type="button"
                          disabled={isBusy}
                          aria-busy={isBusy}
                          onClick={() => void handleDecisionAction(dec, "reject")}
                          className="min-h-[44px] rounded-[4px] border border-danger-border bg-danger-bg px-3 py-1.5 text-xs font-medium text-danger-fg transition-colors hover:opacity-90 disabled:opacity-50 sm:min-h-[36px]"
                        >
                          Reject
                        </button>
                      </td>
                    </tr>
                  );
                })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

