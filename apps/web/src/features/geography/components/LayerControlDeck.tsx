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
          className="inline-block h-3 w-3 shrink-0 border-2"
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
          className="inline-block h-3 w-3 shrink-0 border"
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
          className="inline-block h-3 w-3 shrink-0 border border-warn-border bg-warn-bg"
        />
      ),
    },
    {
      key: "riversAttributed",
      label: `Attributed Rivers (${riverAttributedCount})`,
      swatch: (
        <span
          aria-hidden="true"
          className="inline-flex shrink-0 items-center gap-0.5"
        >
          <span className="h-1 w-2" style={{ backgroundColor: palette.wardha }} />
          <span className="h-1 w-2" style={{ backgroundColor: palette.wainganga }} />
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
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 rounded-[4px] border border-line bg-surface-muted px-3.5 py-2 text-xs">
      <span className="w-full font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-muted sm:w-auto">
        Active Layers
      </span>
      {controls.map(({ key, label, swatch }) => (
        <label
          key={key}
          className="inline-flex min-h-11 cursor-pointer select-none items-center gap-2 rounded-[3px] px-2 transition-colors hover:bg-surface-hover lg:min-h-9"
        >
          <input
            type="checkbox"
            checked={visibility[key]}
            onChange={() => onToggle(key)}
            className="h-4 w-4 rounded-[2px] border-line-strong accent-[var(--accent)]"
          />
          {swatch}
          <span className="text-ink">{label}</span>
        </label>
      ))}
    </div>
  );
}

