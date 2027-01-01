"use client";

import React from "react";
import type { MapLayerVisibility } from "@/components/map/ChandrapurMapCanvas";
import { getMapPalette } from "@/components/map/map-palette";
import { useTheme } from "@/components/ThemeProvider";

interface LayerControlDeckProps {
  visibility: MapLayerVisibility;
  onToggle: (key: keyof MapLayerVisibility) => void;
  localityPluralLabel: string;
  localitiesTotal: number;
  unnamedCount: number;
  riverAttributedCount: number;
  riverUnclassifiedCount: number;
}

export function LayerControlDeck({
  visibility,
  onToggle,
  localityPluralLabel,
  localitiesTotal,
  unnamedCount,
  riverAttributedCount,
  riverUnclassifiedCount,
}: LayerControlDeckProps) {
  const { resolvedTheme } = useTheme();
  const palette = getMapPalette(resolvedTheme);

  const controls: Array<{
    key: keyof MapLayerVisibility;
    label: string;
    swatch: React.ReactNode;
  }> = [
    {
      key: "district",
      label: "District Boundary",
      swatch: (
        <span
          aria-hidden="true"
          className="inline-block h-3 w-3 shrink-0 rounded-[2px] border-2"
          style={{ borderColor: palette.districtOutline }}
        />
      ),
    },
    {
      key: "localities",
      label: `${localityPluralLabel} (${localitiesTotal})`,
      swatch: (
        <span
          aria-hidden="true"
          className="inline-block h-3 w-3 shrink-0 rounded-[2px] border"
          style={{
            backgroundColor: palette.localityFill,
            borderColor: palette.localityOutline,
          }}
        />
      ),
    },
    {
      key: "unassignedHighlight",
      label: `Highlight Unnamed/Unassigned (${unnamedCount})`,
      swatch: (
        <span
          aria-hidden="true"
          className="inline-block h-3 w-3 shrink-0 rounded-[2px] border border-warn-border bg-warn-bg"
        />
      ),
    },
    {
      key: "riversAttributed",
      label: `Attributed Rivers (${riverAttributedCount})`,
      swatch: (
        <span aria-hidden="true" className="inline-flex shrink-0 items-center gap-0.5">
          <span className="h-1 w-2 rounded-full" style={{ backgroundColor: palette.wardha }} />
          <span className="h-1 w-2 rounded-full" style={{ backgroundColor: palette.wainganga }} />
        </span>
      ),
    },
    {
      key: "riversUnclassified",
      label: `Unclassified Rivers (${riverUnclassifiedCount})`,
      swatch: (
        <span
          aria-hidden="true"
          className="inline-block h-0.5 w-3.5 shrink-0 border-b-2 border-dashed"
          style={{ borderColor: palette.unclassifiedRiver }}
        />
      ),
    },
    {
      key: "stations",
      label: "Verified Stations",
      swatch: (
        <span
          aria-hidden="true"
          className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
          style={{ backgroundColor: palette.stationFill }}
        />
      ),
    },
    {
      key: "osmBasemap",
      label: "OSM Reference Tiles (External)",
      swatch: (
        <span
          aria-hidden="true"
          className="inline-block h-3 w-3 shrink-0 rounded-[2px] border border-line-strong bg-surface-raised"
        />
      ),
    },
  ];

  return (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      <span className="mr-1 w-full text-xs font-medium text-ink-muted sm:w-auto">
        Active Layers
      </span>
      {controls.map(({ key, label, swatch }) => {
        const active = visibility[key];
        return (
          <label
            key={key}
            className={`inline-flex min-h-10 cursor-pointer select-none items-center gap-2 rounded-full border px-3 py-1 transition-colors lg:min-h-8 ${
              active
                ? "border-line-strong bg-surface-raised text-ink shadow-sm"
                : "border-transparent bg-surface-muted/70 text-ink-muted hover:border-line hover:text-ink"
            }`}
          >
            <input
              type="checkbox"
              checked={active}
              onChange={() => onToggle(key)}
              className="h-3.5 w-3.5 rounded border-line-strong accent-[var(--accent)]"
            />
            {swatch}
            <span>{label}</span>
          </label>
        );
      })}
    </div>
  );
}
