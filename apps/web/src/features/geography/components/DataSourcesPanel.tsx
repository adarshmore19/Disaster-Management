"use client";

import React from "react";
import type { DataSourceSummary, RasterDatasetSummary } from "@/types/api";

interface DataSourcesPanelProps {
  rasters: RasterDatasetSummary[];
  dataSources: DataSourceSummary[];
}

export function DataSourcesPanel({ rasters, dataSources }: DataSourcesPanelProps) {
  return (
    <div className="p-4 sm:p-5">
      <div className="border-b border-line pb-3">
        <h2 className="font-display text-[17px] font-semibold text-ink">
          Registered Data Sources &amp; Raster Derivatives
        </h2>
      </div>
      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="space-y-2.5 text-xs">
          <h3 className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
            Processed GeoTIFF Derivatives
          </h3>
          {rasters.map((r) => (
            <div
              key={r.id}
              className="rounded-[6px] border border-line bg-surface-raised p-3.5"
            >
              <p className="font-semibold text-ink">
                {r.dataset_kind} ({r.tile_id})
              </p>
              <p className="mt-0.5 font-mono text-[11px] tabular-nums text-ink-muted">
                {r.source_crs} → {r.target_crs} · {r.resolution_m}m · NoData:{" "}
                {r.nodata_value ?? "None"}
              </p>
              <p className="mt-1 text-[11px] leading-relaxed text-ink-muted">
                {r.processing_history}
              </p>
            </div>
          ))}
        </div>

        <div className="space-y-2 text-xs">
          <h3 className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
            Immutable Data Source Register
          </h3>
          {dataSources.map((src) => (
            <div
              key={src.id}
              className="rounded-[6px] border border-line bg-surface-raised p-3"
            >
              <div className="flex justify-between gap-2">
                <span className="font-medium text-ink">{src.dataset_name}</span>
                <span className="font-mono text-[10px] uppercase text-ink-muted">
                  {src.validation_status}
                </span>
              </div>
              <p className="mt-0.5 truncate font-mono text-[11px] text-ink-muted">
                {src.provider} · {src.license} · {src.file_checksum.slice(0, 22)}...
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

