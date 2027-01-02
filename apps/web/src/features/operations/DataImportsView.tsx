"use client";

import React, { useCallback, useEffect, useState } from "react";
import { motion } from "motion/react";
import { useOpsSession } from "@/components/OpsSessionProvider";
import { formatUtcTimestamp, statusBadgeClass } from "@/features/operations/ops-ui";
import {
  approveOperationalImport,
  createContact,
  fetchContacts,
  fetchImportBatches,
  previewOperationalImport,
} from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { ControlRoomContactItem, OperationalImportBatchItem } from "@/types/api";
import { EmptyState, PageHeading, Skeleton, StatusBadge } from "@/components/ui/Primitives";

const CATEGORIES = [
  { id: "shelters", label: "Emergency Shelters" },
  { id: "ambulances", label: "Ambulances" },
  { id: "rescue_boats", label: "Rescue Boats" },
  { id: "fire_rescue_vehicles", label: "Fire & Rescue Vehicles" },
  { id: "medical_facilities", label: "Medical Facilities & Stock" },
  { id: "rescue_personnel", label: "Rescue Personnel Teams" },
  { id: "emergency_supplies", label: "Emergency Supply Inventories" },
  { id: "road_closures", label: "Road Closure Reports" },
  { id: "control_room_contacts", label: "Official Control-Room Contacts" },
];

export function DataImportsView() {
  const { hasPermission } = useOpsSession();
  const [batches, setBatches] = useState<OperationalImportBatchItem[]>([]);
  const [contacts, setContacts] = useState<ControlRoomContactItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [category, setCategory] = useState("shelters");
  const [sourceFormat, setSourceFormat] = useState<"csv" | "geojson">("csv");
  const [filename, setFilename] = useState("chandrapur_shelters.csv");
  const [sourceOrg, setSourceOrg] = useState("State / District SDMA / DDMA");
  const [inputCrs, setInputCrs] = useState<"EPSG:4326" | "EPSG:32644">("EPSG:4326");
  const [lastVerifiedAt, setLastVerifiedAt] = useState("");
  const [isTestData, setIsTestData] = useState(false);
  const [content, setContent] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [contactOrg, setContactOrg] = useState("");
  const [contactRole, setContactRole] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [contactSource, setContactSource] = useState("Official District Directory");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [bRes, cRes] = await Promise.all([
        fetchImportBatches({ limit: 50 }),
        fetchContacts({ limit: 50 }),
      ]);
      setBatches(bRes.items);
      setContacts(cRes.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load operational imports & contacts.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const canManage = hasPermission("resources:manage");
  const canApprove = hasPermission("incidents:verify");

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-6"
    >
      <PageHeading
        title="Operational Data Import & Official Contacts"
        eyebrow="SentinelAI India · Governance / Staged Datasets"
        description="Stage validated CSV/GeoJSON records, inspect CRS & coordinate bounds plus duplicate reports, and require explicit officer approval before publishing."
        actions={<StatusBadge tone="warning">Two-Stage Preview Required</StatusBadge>}
      />
      {error && (
        <div
          role="alert"
          className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg"
        >
          {error}
        </div>
      )}

      {canManage && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setSubmitting(true);
            setError(null);
            try {
              await previewOperationalImport({
                category,
                source_format: sourceFormat,
                filename,
                source_organization: sourceOrg,
                input_crs: inputCrs,
                last_verified_at: lastVerifiedAt ? new Date(lastVerifiedAt).toISOString() : undefined,
                is_test_data: isTestData,
                content,
              });
              setContent("");
              await load();
            } catch (err) {
              setError(err instanceof Error ? err.message : "Import preview validation failed.");
            } finally {
              setSubmitting(false);
            }
          }}
          className="rounded-[6px] border border-line bg-surface p-4 space-y-4 sm:p-5"
        >
          <h3 className="text-sm font-semibold text-ink">
            Stage Dataset Preview (Validates CRS, Coordinates, Required Fields & Duplicates)
          </h3>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            <div>
              <label htmlFor="imp-cat" className="block font-mono text-[10px] text-ink-muted">
                Dataset Category (9 Supported)
              </label>
              <select
                id="imp-cat"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
              >
                {CATEGORIES.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="imp-fmt" className="block font-mono text-[10px] text-ink-muted">
                Format & Input CRS
              </label>
              <div className="mt-1 flex gap-2">
                <select
                  id="imp-fmt"
                  value={sourceFormat}
                  onChange={(e) => setSourceFormat(e.target.value as "csv" | "geojson")}
                  className="flex-1 rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
                >
                  <option value="csv">CSV</option>
                  <option value="geojson">GeoJSON</option>
                </select>
                <select
                  aria-label="Input CRS"
                  value={inputCrs}
                  onChange={(e) => setInputCrs(e.target.value as "EPSG:4326" | "EPSG:32644")}
                  className="flex-1 rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
                >
                  <option value="EPSG:4326">EPSG:4326</option>
                  <option value="EPSG:32644">EPSG:32644</option>
                </select>
              </div>
            </div>
            <div>
              <label htmlFor="imp-org" className="block font-mono text-[10px] text-ink-muted">
                Source Organization
              </label>
              <input
                id="imp-org"
                type="text"
                required
                value={sourceOrg}
                onChange={(e) => setSourceOrg(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
            </div>
            <div>
              <label htmlFor="imp-file" className="block font-mono text-[10px] text-ink-muted">
                Filename Reference
              </label>
              <input
                id="imp-file"
                type="text"
                required
                value={filename}
                onChange={(e) => setFilename(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
            </div>
            <div>
              <label htmlFor="imp-verif" className="block font-mono text-[10px] text-ink-muted">
                Last Verified Timestamp (Optional; blank keeps unverified)
              </label>
              <input
                id="imp-verif"
                type="datetime-local"
                value={lastVerifiedAt}
                onChange={(e) => setLastVerifiedAt(e.target.value)}
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
              />
            </div>
          </div>

          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label htmlFor="imp-content" className="block font-mono text-[10px] text-ink-muted">
                CSV / GeoJSON Payload (Upload File or Paste Text)
              </label>
              <label className="inline-flex cursor-pointer items-center gap-2 rounded-[4px] border border-line-strong bg-surface-raised px-2.5 py-1 text-[11px] font-medium text-ink hover:bg-surface-hover">
                <span>Load .csv / .geojson File</span>
                <input
                  type="file"
                  accept=".csv,.geojson,.json,text/csv,application/geo+json,application/json"
                  className="sr-only"
                  onChange={async (e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    try {
                      const text = await file.text();
                      setContent(text);
                      setFilename(file.name);
                      if (file.name.toLowerCase().endsWith("json")) {
                        setSourceFormat("geojson");
                      } else {
                        setSourceFormat("csv");
                      }
                    } catch {
                      setError("Unable to read selected file.");
                    }
                  }}
                />
              </label>
            </div>
            <textarea
              id="imp-content"
              required
              rows={4}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Paste official CSV rows (with header) or GeoJSON FeatureCollection..."
              className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised p-2.5 font-mono text-[11px] text-ink"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-ink-muted">
              <input
                type="checkbox"
                checked={isTestData}
                onChange={(e) => setIsTestData(e.target.checked)}
                className="h-4 w-4 rounded border-line"
              />
              <span>Mark as synthetic test / drill fixture (isolated from live ops metrics)</span>
            </label>
            <button
              type="submit"
              disabled={submitting}
              className="min-h-11 rounded-[4px] border border-accent bg-accent px-4 text-[13px] font-medium text-accent-fg transition-colors hover:bg-accent-strong disabled:cursor-not-allowed disabled:opacity-60 sm:min-h-9"
            >
              {submitting ? "Validating..." : "Run Validation Preview"}
            </button>
          </div>
        </form>
      )}

      {/* Import Batches Table */}
      <section className="rounded-[6px] border border-line bg-surface p-4 space-y-3">
        <h3 className="text-sm font-semibold text-ink">Staged & Published Import Batches</h3>
        {loading ? (
          <div aria-busy="true" aria-label="Loading import history" className="space-y-2"><Skeleton className="h-9"/><Skeleton className="h-9"/></div>
        ) : batches.length === 0 ? (
          <EmptyState title="No import batches staged" description="No operational records have been uploaded. Nothing is published until validation and explicit approval are complete." />
        ) : (
          <div className="space-y-3">
            {batches.map((b) => (
              <motion.div
                key={b.id}
                initial={{ opacity: 0, y: 3 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: MOTION_DURATION.fast }}
                className="rounded-[6px] border border-line bg-surface-raised p-3 text-xs space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="font-semibold text-ink">{b.filename}</span>
                    <span className="rounded-[2px] border border-line bg-surface px-1.5 py-0.5 font-mono text-[10px]">
                      {b.category}
                    </span>
                    <span
                      className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(
                        b.status
                      )}`}
                    >
                      {b.status}
                    </span>
                    {b.is_test_data && (
                      <span className="rounded-[2px] border border-warn-border bg-warn-bg px-1.5 py-0.5 font-mono text-[10px] uppercase text-warn-fg">
                        Test Fixture
                      </span>
                    )}
                  </div>
                  <span className="font-mono text-[10px] text-ink-muted tabular-nums">
                    Total: {b.total_rows} · Valid: {b.valid_rows} · Errors: {b.invalid_rows} ·
                    Duplicates: {b.duplicate_rows}
                  </span>
                </div>
                <p className="font-mono text-[10px] text-ink-muted">
                  Source: {b.source_organization} · CRS: {b.input_crs} · SHA256:{" "}
                  {b.file_checksum_sha256.slice(0, 12)} · Uploaded:{" "}
                  {formatUtcTimestamp(b.created_at)}
                </p>
                {b.validation_errors.length > 0 && (
                  <div className="rounded-[3px] border border-danger-border/60 bg-danger-bg/40 p-2 font-mono text-[11px] text-danger-fg">
                    {b.validation_errors.slice(0, 5).map((e, i) => (
                      <p key={i}>
                        Row {e.row_number} [{e.field}]: {e.message}
                      </p>
                    ))}
                  </div>
                )}
                {canApprove && b.status === "previewed" && b.valid_rows > 0 && (
                  <button
                    type="button"
                    onClick={async () => {
                      setError(null);
                      try {
                        await approveOperationalImport(b.id, {
                          approval_note: "Explicit officer approval after validation review",
                        });
                        await load();
                      } catch (err) {
                        setError(err instanceof Error ? err.message : "Approval failed");
                      }
                    }}
                    className="rounded-[3px] border border-ok-border bg-ok-bg px-3 py-1 font-medium text-ok-fg"
                  >
                    Approve & Publish {b.valid_rows} Valid Row(s)
                  </button>
                )}
              </motion.div>
            ))}
          </div>
        )}
      </section>

      {/* Official Control Room Contacts Registry */}
      <section className="rounded-[6px] border border-line bg-surface p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-ink">
              Official District Control-Room Contacts
            </h3>
            <p className="text-[11px] text-ink-muted">
              Only verified official contact records are displayed. Unpopulated real numbers remain
              missing; real emergencies always go to 112.
            </p>
          </div>
          <span className="font-mono text-[11px] text-ink-muted tabular-nums">
            {contacts.length} contact(s)
          </span>
        </div>

        {canManage && (
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setError(null);
              try {
                await createContact({
                  organization: contactOrg,
                  role_title: contactRole,
                  phone_number: contactPhone || undefined,
                  source_dataset: contactSource,
                });
                setContactOrg("");
                setContactRole("");
                setContactPhone("");
                await load();
              } catch (err) {
                setError(err instanceof Error ? err.message : "Failed to save contact");
              }
            }}
            className="grid gap-2 border-t border-line pt-3 sm:grid-cols-4 text-xs"
          >
            <input
              type="text"
              required
              placeholder="Organization (e.g. DDMA EOC)"
              value={contactOrg}
              onChange={(e) => setContactOrg(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
            />
            <input
              type="text"
              required
              placeholder="Role / Desk Title"
              value={contactRole}
              onChange={(e) => setContactRole(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
            />
            <input
              type="text"
              placeholder="Official Phone (optional)"
              value={contactPhone}
              onChange={(e) => setContactPhone(e.target.value)}
              className="rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
            />
            <div className="flex gap-2">
              <input
                type="text"
                required
                value={contactSource}
                onChange={(e) => setContactSource(e.target.value)}
                placeholder="Source provenance"
                className="flex-1 rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-xs text-ink"
              />
              <button
                type="submit"
                className="rounded-[4px] border border-accent bg-accent px-3 text-xs font-medium text-accent-fg"
              >
                Add
              </button>
            </div>
          </form>
        )}

        {contacts.length === 0 ? (
          <p className="rounded-[4px] border border-dashed border-line p-5 text-center text-xs text-ink-muted">
            No official Chandrapur control-room contacts published yet. Missing numbers are never
            fabricated.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-line font-mono text-[10px] uppercase text-ink-muted">
                <tr>
                  <th className="py-2 pr-3">Organization</th>
                  <th className="py-2 pr-3">Desk / Role</th>
                  <th className="py-2 pr-3">Phone</th>
                  <th className="py-2 pr-3">Verification</th>
                  <th className="py-2">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {contacts.map((c) => (
                  <tr key={c.id}>
                    <td className="py-2 pr-3 font-medium text-ink">{c.organization}</td>
                    <td className="py-2 pr-3 text-ink-muted">{c.role_title}</td>
                    <td className="py-2 pr-3 font-mono text-ink">
                      {c.phone_number ?? "Missing / Unverified"}
                    </td>
                    <td className="py-2 pr-3">
                      <span
                        className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] uppercase ${statusBadgeClass(
                          c.verification_status
                        )}`}
                      >
                        {c.verification_status}
                      </span>
                    </td>
                    <td className="py-2 text-ink-muted">{c.source_dataset}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </motion.div>
  );
}

