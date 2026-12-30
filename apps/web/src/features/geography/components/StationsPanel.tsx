"use client";

import React from "react";
import type { GeoJsonFeatureCollectionResponse, StationProperties } from "@/types/api";

interface StationsPanelProps {
  stations: GeoJsonFeatureCollectionResponse<StationProperties> | null;
  selectedStationCode?: string | null;
}

export function StationsPanel({ stations, selectedStationCode }: StationsPanelProps) {
  return (
    <div className="p-4 sm:p-5">
      <div className="border-b border-line pb-3">
        <h2 className="font-display text-[17px] font-semibold text-ink">
          Monitoring Station Quality &amp; Provenance
        </h2>
        <p className="mt-0.5 max-w-[68ch] text-xs text-ink-muted">
          Unverified stations retain <code className="font-mono text-ink">NULL</code> coordinates
          and are intentionally omitted from map markers. Verified stations render in emerald-teal
          (green) until a live threshold breach occurs.
        </p>
      </div>
      <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
        {(stations?.features ?? []).map((st) => {
          const p = st.properties;
          const verified = p.verification_status === "verified_cwc";
          const isHighlighted = selectedStationCode === p.station_code;
          return (
            <div
              key={p.station_code}
              className={`rounded-[6px] border border-l-[3px] bg-surface-raised p-3.5 text-xs transition-colors ${
                verified ? "border-l-ok-border" : "border-l-warn-border"
              } ${isHighlighted ? "border-accent ring-1 ring-accent" : "border-line"}`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-display text-[15px] font-semibold text-ink">
                  {p.name} — {p.river_name}
                </span>
                <span
                  className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase ${
                    verified
                      ? "border-ok-border bg-ok-bg text-ok-fg"
                      : "border-warn-border bg-warn-bg text-warn-fg"
                  }`}
                >
                  {verified ? "VERIFIED CWC" : "UNVERIFIED LOCATION"}
                </span>
              </div>
              <p className="mt-1.5 font-mono text-[11px] tabular-nums text-ink-muted">
                District: {p.admin_district ?? "Unknown"} · CRS: {p.source_crs ?? "NULL"} · Coords:{" "}
                {p.latitude !== null && p.longitude !== null
                  ? `${p.latitude}, ${p.longitude}`
                  : "NULL (not plotted)"}
              </p>
              {p.warning_level_m !== null && (
                <p className="mt-1 font-mono text-[11px] tabular-nums text-ink">
                  WL: {p.warning_level_m} m · DL: {p.danger_level_m} m · HFL:{" "}
                  {p.high_flood_level_m ?? "—"} m
                </p>
              )}
              <p className="mt-1.5 text-[11px] leading-relaxed text-ink-muted">
                {p.historical_data_availability}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}

