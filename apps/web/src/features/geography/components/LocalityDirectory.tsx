"use client";

import React, { useMemo, useState } from "react";
import type { GeoJsonFeature, LocalitySummaryProperties } from "@/types/api";

export type DirectoryQuickFilter = "all" | "unnamed" | "unreconciled" | "duplicate";

interface LocalityDirectoryProps {
  features: Array<GeoJsonFeature<LocalitySummaryProperties>>;
  totalCount: number;
  localityPluralLabel: string;
  searchQuery: string;
  onSearchChange: (value: string) => void;
  selectedLocalityId: number | null;
  onSelectLocality: (localityId: number) => void;
}

const QUICK_FILTERS: Array<{ id: DirectoryQuickFilter; label: string }> = [
  { id: "all", label: "All" },
  { id: "unnamed", label: "Unnamed" },
  { id: "unreconciled", label: "Unreconciled" },
  { id: "duplicate", label: "Duplicate" },
];

export function LocalityDirectory({
  features,
  totalCount,
  localityPluralLabel,
  searchQuery,
  onSearchChange,
  selectedLocalityId,
  onSelectLocality,
}: LocalityDirectoryProps) {
  const [quickFilter, setQuickFilter] = useState<DirectoryQuickFilter>("all");

  const { visibleItems, matchedTotal } = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const matched = features.filter((f) => {
      const p = f.properties;
      if (quickFilter === "unnamed" && p.locality_type !== "unassigned_polygon") {
        return false;
      }
      if (quickFilter === "unreconciled" && p.reconciliation_status === "confirmed") {
        return false;
      }
      if (quickFilter === "duplicate" && !p.is_duplicate_name_in_taluka) {
        return false;
      }
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        (p.sub_district_name?.toLowerCase().includes(q) ?? false) ||
        (p.census_2011_code?.includes(q) ?? false)
      );
    });
    return {
      visibleItems: matched.slice(0, 60),
      matchedTotal: matched.length,
    };
  }, [features, quickFilter, searchQuery]);

  return (
    <div className="rounded-[6px] border border-line bg-surface-raised p-3.5">
      <div className="flex items-center justify-between gap-2">
        <label
          htmlFor="village-search"
          className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-ink"
        >
          Search {localityPluralLabel} ({totalCount})
        </label>
        <span className="font-mono text-[11px] tabular-nums text-ink-muted">
          Showing {visibleItems.length} of {matchedTotal}
        </span>
      </div>

      <input
        id="village-search"
        type="search"
        value={searchQuery}
        onChange={(e) => onSearchChange(e.target.value)}
        placeholder="Filter by polygon name, taluka, or Census code..."
        className="mt-2 min-h-[44px] w-full rounded-[4px] border border-line-strong bg-surface-muted px-3 py-1.5 text-xs text-ink placeholder:text-ink-muted sm:min-h-[38px]"
      />

      <div role="group" aria-label="Directory quick filters" className="mt-2 flex flex-wrap gap-1.5">
        {QUICK_FILTERS.map((filter) => {
          const active = quickFilter === filter.id;
          return (
            <button
              key={filter.id}
              type="button"
              aria-pressed={active}
              onClick={() => setQuickFilter(filter.id)}
              className={`min-h-[36px] rounded-[4px] border px-2.5 py-1 font-mono text-[11px] transition-colors ${
                active
                  ? "border-accent bg-accent font-semibold text-accent-fg"
                  : "border-line bg-surface text-ink-muted hover:bg-surface-hover hover:text-ink"
              }`}
            >
              {filter.label}
            </button>
          );
        })}
      </div>

      <ul
        aria-label="Chandrapur locality polygon directory"
        className="mt-2 max-h-56 divide-y divide-line overflow-y-auto rounded-[4px] border border-line bg-surface"
      >
        {visibleItems.map((loc) => {
          const isSelected = loc.properties.id === selectedLocalityId;
          return (
            <li key={loc.properties.id}>
              <button
                type="button"
                onClick={() => onSelectLocality(loc.properties.id)}
                className={`flex min-h-[44px] w-full items-center justify-between px-3 py-1.5 text-left text-xs transition-colors sm:min-h-[38px] ${
                  isSelected
                    ? "border-l-2 border-l-accent bg-info-bg font-semibold text-ink"
                    : "text-ink hover:bg-surface-hover"
                }`}
              >
                <span className="truncate pr-2">
                  {loc.properties.name}{" "}
                  <span className="text-[11px] font-normal text-ink-muted">
                    ({loc.properties.sub_district_name ?? "Unknown"})
                  </span>
                </span>
                <span className="shrink-0 font-mono text-[11px] tabular-nums text-ink-muted">
                  {loc.properties.census_2011_code ?? "—"}
                </span>
              </button>
            </li>
          );
        })}
        {visibleItems.length === 0 && (
          <li className="px-3 py-3 text-center text-xs text-ink-muted">
            No matching locality polygons loaded.
          </li>
        )}
      </ul>
    </div>
  );
}

