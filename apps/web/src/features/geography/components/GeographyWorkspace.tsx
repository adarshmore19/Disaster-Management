"use client";

import React, { useCallback, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { motion } from "motion/react";
import { RefreshIcon } from "@/components/Icons";
import type {
  LocalityFocusTarget,
  MapLayerVisibility,
} from "@/components/map/ChandrapurMapCanvas";
import { getMapPalette } from "@/components/map/map-palette";
import { useTheme } from "@/components/ThemeProvider";
import { LayerControlDeck } from "@/features/geography/components/LayerControlDeck";
import { LocalityDirectory } from "@/features/geography/components/LocalityDirectory";
import { LocalityDossier } from "@/features/geography/components/LocalityDossier";
import { ProvenanceWorkbench } from "@/features/geography/components/ProvenanceWorkbench";
import { useGeographyLayers } from "@/features/geography/hooks/useGeographyLayers";
import { useLocalityDetail } from "@/features/geography/hooks/useLocalityDetail";
import { useMapSearchParams } from "@/features/geography/hooks/useMapSearchParams";
import { BRAND_CONFIG } from "@/lib/brand";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type { LocalityDetailResponse } from "@/types/api";

const LazyChandrapurMapCanvas = dynamic(
  () => import("@/components/map/ChandrapurMapCanvas").then((mod) => mod.ChandrapurMapCanvas),
  {
    ssr: false,
    loading: () => (
      <div
        aria-busy="true"
        className="flex h-[52dvh] min-h-[360px] items-center justify-center rounded-[6px] border border-line bg-surface-muted text-sm text-ink-muted lg:h-[calc(100dvh-220px)] lg:min-h-[520px]"
      >
        Initializing MapLibre GIS canvas...
      </div>
    ),
  }
);

export function GeographyWorkspace() {
  const { resolvedTheme } = useTheme();
  const palette = getMapPalette(resolvedTheme);

  const {
    initialLocalityId,
    activeTab,
    setActiveTab,
    searchQuery,
    setSearchQuery,
    syncLocalityParam,
  } = useMapSearchParams();

  const {
    loading,
    spatialError,
    secondaryWarnings,
    lastSyncedUtc,
    districts,
    localities,
    rivers,
    stations,
    dataSources,
    rasters,
    reconciliationSummary,
    reviewQueue,
    reload,
    updateReconciliationState,
  } = useGeographyLayers();

  const {
    selectedLocalityId,
    selectedDetail,
    detailLoading,
    detailError,
    selectLocality,
    invalidateLocality,
  } = useLocalityDetail(initialLocalityId);

  const [visibility, setVisibility] = useState<MapLayerVisibility>({
    osmBasemap: false,
    district: true,
    localities: true,
    unassignedHighlight: true,
    riversAttributed: true,
    riversUnclassified: true,
    stations: true,
  });

  const [focusTarget, setFocusTarget] = useState<LocalityFocusTarget | null>(null);
  const [selectedStationCode, setSelectedStationCode] = useState<string | null>(null);

  const handleSelectLocality = useCallback(
    (localityId: number, options?: { bypassCache?: boolean; panToFeature?: boolean }) => {
      syncLocalityParam(localityId);
      if (options?.panToFeature) {
        const match = localities?.features.find((f) => f.properties.id === localityId);
        if (match) {
          setFocusTarget({
            id: localityId,
            lat: match.properties.centroid_lat,
            lon: match.properties.centroid_lon,
          });
        }
      }
      void selectLocality(localityId, { bypassCache: options?.bypassCache });
    },
    [localities, selectLocality, syncLocalityParam]
  );

  const handleFocusLocalityDetail = useCallback((detail: LocalityDetailResponse) => {
    setFocusTarget({
      id: detail.id,
      lat: detail.centroid_lat,
      lon: detail.centroid_lon,
    });
  }, []);

  const handleSelectStation = useCallback(
    (stationCode: string) => {
      setSelectedStationCode(stationCode);
      setActiveTab("stations");
    },
    [setActiveTab]
  );

  const handleRefreshSelectedLocality = useCallback(
    (localityId: number) => {
      invalidateLocality(localityId);
      void selectLocality(localityId, { bypassCache: true });
    },
    [invalidateLocality, selectLocality]
  );

  const riverStats = useMemo(() => {
    const feats = rivers?.features ?? [];
    let attributed = 0;
    let unclassified = 0;
    for (const f of feats) {
      if (f.properties.river_system) attributed += 1;
      else unclassified += 1;
    }
    return { total: feats.length, attributed, unclassified };
  }, [rivers]);

  const isFullyReconciled =
    reconciliationSummary !== null &&
    reconciliationSummary.unreconciled_count === 0 &&
    reconciliationSummary.confirmed_lgd_count > 0;
  const localityPluralLabel = isFullyReconciled ? "Reconciled Villages" : "Locality polygons";

  const toggleLayer = useCallback((key: keyof MapLayerVisibility) => {
    setVisibility((prev) => ({ ...prev, [key]: !prev[key] }));
  }, []);

  return (
    <div className="space-y-8">
      {/* PRIMARY SPATIAL STAGE: GIS MAP + INSPECTOR DOSSIER */}
      <motion.section
        aria-labelledby="gis-map-heading"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
        className="space-y-5"
      >
        <div className="flex flex-wrap items-end justify-between gap-4 border-b border-line pb-5">
          <div>
            <div className="text-xs font-medium text-ink-muted">
              Phase 1.2 Spatial Gazetteer · Storage{" "}
              <code className="font-mono text-ink">{BRAND_CONFIG.storageCrs}</code> · Output{" "}
              <code className="font-mono text-ink">{BRAND_CONFIG.outputCrs}</code>
            </div>
            <h2
              id="gis-map-heading"
              className="font-display mt-1.5 text-2xl font-semibold tracking-[-0.03em] text-ink sm:text-[1.75rem]"
            >
              Chandrapur GIS Operations Map
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {lastSyncedUtc && (
              <span className="hidden font-mono text-xs tabular-nums text-ink-muted lg:inline">
                Synced {lastSyncedUtc}
              </span>
            )}
            <motion.button
              type="button"
              whileTap={{ scale: 0.985 }}
              onClick={() => void reload()}
              disabled={loading}
              className="inline-flex min-h-[40px] items-center gap-2 rounded-lg border border-line-strong bg-surface-raised px-3.5 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover disabled:opacity-60"
            >
              <RefreshIcon className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              <span>{loading ? "Loading..." : "Reload GIS Layers"}</span>
            </motion.button>
          </div>
        </div>

        {spatialError ? (
          <div
            role="alert"
            className="rounded-xl border border-danger-border bg-danger-bg p-4 text-sm text-danger-fg"
          >
            {spatialError}
          </div>
        ) : (
          <div className="space-y-5">
            {secondaryWarnings.length > 0 && (
              <div
                role="status"
                className="rounded-xl border border-warn-border bg-warn-bg px-4 py-2.5 text-xs text-warn-fg"
              >
                Partial data warning: {secondaryWarnings.join(" · ")}
              </div>
            )}

            <LayerControlDeck
              visibility={visibility}
              onToggle={toggleLayer}
              localityPluralLabel={localityPluralLabel}
              localitiesTotal={localities?.pagination.total ?? 0}
              unnamedCount={reconciliationSummary?.unnamed_polygons_count ?? 0}
              riverAttributedCount={riverStats.attributed}
              riverUnclassifiedCount={riverStats.unclassified}
            />

            <div className="grid min-w-0 grid-cols-1 gap-6 lg:grid-cols-12">
              <div className="min-w-0 space-y-3 lg:col-span-7 xl:col-span-8">
                {loading && !localities ? (
                  <div
                    aria-busy="true"
                    className="flex h-[52dvh] min-h-[360px] items-center justify-center rounded-[6px] border border-line bg-surface-muted text-sm text-ink-muted lg:h-[calc(100dvh-220px)] lg:min-h-[520px]"
                  >
                    Loading Chandrapur vector layers from PostGIS...
                  </div>
                ) : (
                  <LazyChandrapurMapCanvas
                    districts={districts}
                    localities={localities}
                    rivers={rivers}
                    stations={stations}
                    visibility={visibility}
                    selectedLocalityId={selectedLocalityId}
                    focusTarget={focusTarget}
                    onSelectLocality={(id) => handleSelectLocality(id)}
                    onSelectStation={handleSelectStation}
                  />
                )}

                <div
                  aria-label="Map legend"
                  className="flex flex-wrap items-center gap-x-4 gap-y-1.5 border-t border-line pt-2.5 text-[11px] text-ink-muted"
                >
                  <span className="font-mono font-semibold uppercase tracking-wider text-ink">
                    Key
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span
                      className="inline-block h-3 w-3 border-2"
                      style={{ borderColor: palette.districtOutline }}
                    />
                    District
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span
                      className="inline-block h-3 w-3 border"
                      style={{
                        backgroundColor: palette.localityFill,
                        borderColor: palette.localityOutline,
                      }}
                    />
                    Locality polygon (neutral)
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="inline-block h-3 w-3 border border-warn-border bg-warn-bg" />
                    Unnamed / unassigned
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span
                      className="inline-block h-1 w-4"
                      style={{ backgroundColor: palette.wardha }}
                    />
                    Wardha
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span
                      className="inline-block h-1 w-4"
                      style={{ backgroundColor: palette.wainganga }}
                    />
                    Wainganga
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span
                      className="inline-block h-1 w-4"
                      style={{ backgroundColor: palette.pranhita }}
                    />
                    Pranhita
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span
                      className="inline-block h-0.5 w-4 border-b-2 border-dashed"
                      style={{ borderColor: palette.unclassifiedRiver }}
                    />
                    Unclassified (name unverified)
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span
                      className="inline-block h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: palette.stationFill }}
                    />
                    Verified CWC station
                  </span>
                </div>
              </div>

              <aside
                aria-labelledby="village-info-heading"
                className="flex min-w-0 flex-col gap-4 lg:col-span-5 xl:col-span-4"
              >
                <LocalityDossier
                  selectedDetail={selectedDetail}
                  detailLoading={detailLoading}
                  detailError={detailError}
                  reconciliationSummary={reconciliationSummary}
                  onFocusLocality={handleFocusLocalityDetail}
                />

                <LocalityDirectory
                  features={localities?.features ?? []}
                  totalCount={localities?.pagination.total ?? 0}
                  localityPluralLabel={localityPluralLabel}
                  searchQuery={searchQuery}
                  onSearchChange={setSearchQuery}
                  selectedLocalityId={selectedLocalityId}
                  onSelectLocality={(id) =>
                    handleSelectLocality(id, { panToFeature: true })
                  }
                />
              </aside>
            </div>
          </div>
        )}
      </motion.section>

      <ProvenanceWorkbench
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        reconciliationSummary={reconciliationSummary}
        reviewQueue={reviewQueue}
        onReconciliationUpdated={updateReconciliationState}
        selectedLocalityId={selectedLocalityId}
        onRefreshSelectedLocality={handleRefreshSelectedLocality}
        stations={stations}
        selectedStationCode={selectedStationCode}
        rasters={rasters}
        dataSources={dataSources}
      />
    </div>
  );
}

