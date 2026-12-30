"use client";

import React, { useRef } from "react";
import { motion } from "motion/react";
import { DatabaseIcon, FileCheckIcon, MapLayersIcon } from "@/components/Icons";
import { DataSourcesPanel } from "@/features/geography/components/DataSourcesPanel";
import { LgdReconciliationPanel } from "@/features/geography/components/LgdReconciliationPanel";
import { StationsPanel } from "@/features/geography/components/StationsPanel";
import type { WorkbenchTab } from "@/features/geography/hooks/useMapSearchParams";
import { MOTION_DURATION, MOTION_SPRING_SNAPPY } from "@/lib/motion";
import type {
  DataSourceSummary,
  GeoJsonFeatureCollectionResponse,
  LgdDecisionSummary,
  LgdReconciliationSummaryResponse,
  RasterDatasetSummary,
  StationProperties,
} from "@/types/api";

interface ProvenanceWorkbenchProps {
  activeTab: WorkbenchTab;
  onSelectTab: (tab: WorkbenchTab) => void;
  reconciliationSummary: LgdReconciliationSummaryResponse | null;
  reviewQueue: LgdDecisionSummary[];
  onReconciliationUpdated: (
    summary: LgdReconciliationSummaryResponse,
    queue?: LgdDecisionSummary[]
  ) => void;
  selectedLocalityId: number | null;
  onRefreshSelectedLocality: (localityId: number) => void;
  stations: GeoJsonFeatureCollectionResponse<StationProperties> | null;
  selectedStationCode: string | null;
  rasters: RasterDatasetSummary[];
  dataSources: DataSourceSummary[];
}

export function ProvenanceWorkbench({
  activeTab,
  onSelectTab,
  reconciliationSummary,
  reviewQueue,
  onReconciliationUpdated,
  selectedLocalityId,
  onRefreshSelectedLocality,
  stations,
  selectedStationCode,
  rasters,
  dataSources,
}: ProvenanceWorkbenchProps) {
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const tabs: Array<{
    id: WorkbenchTab;
    label: string;
    count: string;
    Icon: React.ComponentType<{ className?: string }>;
  }> = [
    {
      id: "reconciliation",
      label: "LGD Reconciliation Desk",
      count: `${reconciliationSummary?.total_locality_polygons ?? 0}`,
      Icon: FileCheckIcon,
    },
    {
      id: "stations",
      label: "Monitoring Stations",
      count: `${stations?.features.length ?? 0}`,
      Icon: MapLayersIcon,
    },
    {
      id: "sources",
      label: "Rasters & Data Sources",
      count: `${dataSources.length + rasters.length}`,
      Icon: DatabaseIcon,
    },
  ];

  const handleTabKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>, index: number) => {
    let nextIndex: number | null = null;
    if (e.key === "ArrowRight") {
      nextIndex = (index + 1) % tabs.length;
    } else if (e.key === "ArrowLeft") {
      nextIndex = (index - 1 + tabs.length) % tabs.length;
    } else if (e.key === "Home") {
      nextIndex = 0;
    } else if (e.key === "End") {
      nextIndex = tabs.length - 1;
    }
    if (nextIndex !== null) {
      e.preventDefault();
      const targetTab = tabs[nextIndex];
      if (targetTab) {
        onSelectTab(targetTab.id);
        tabRefs.current[nextIndex]?.focus();
      }
    }
  };

  return (
    <section
      aria-label="Data Quality & Provenance Workbench"
      className="rounded-[6px] border border-line bg-surface"
    >
      <div
        role="tablist"
        aria-label="Provenance workbench views"
        className="flex flex-wrap items-center gap-1 border-b border-line bg-surface-muted px-3 pt-2 sm:px-5"
      >
        {tabs.map(({ id, label, count, Icon }, idx) => {
          const isSelected = activeTab === id;
          return (
            <button
              key={id}
              ref={(el) => {
                tabRefs.current[idx] = el;
              }}
              type="button"
              role="tab"
              id={`tab-${id}`}
              tabIndex={isSelected ? 0 : -1}
              aria-selected={isSelected}
              aria-controls={`panel-${id}`}
              onClick={() => onSelectTab(id)}
              onKeyDown={(e) => handleTabKeyDown(e, idx)}
              className={`relative inline-flex min-h-[44px] items-center gap-2 px-3 py-2 text-xs font-medium transition-colors sm:min-h-[42px] ${
                isSelected ? "text-ink" : "text-ink-muted hover:text-ink"
              }`}
            >
              <Icon className={`h-3.5 w-3.5 ${isSelected ? "text-accent" : "text-ink-muted"}`} />
              <span>{label}</span>
              <span className="rounded-[2px] border border-line bg-surface px-1.5 py-0.5 font-mono text-[10px] tabular-nums text-ink-muted">
                {count}
              </span>
              {isSelected && (
                <motion.span
                  layoutId="workbench-tab-underline"
                  transition={MOTION_SPRING_SNAPPY}
                  className="absolute inset-x-1 bottom-0 h-[2px] bg-accent"
                />
              )}
            </button>
          );
        })}
      </div>

      {/* Zero blocking exit delay so rapid emergency triage clicks respond immediately */}
      <motion.div
        key={activeTab}
        role="tabpanel"
        id={`panel-${activeTab}`}
        aria-labelledby={`tab-${activeTab}`}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: MOTION_DURATION.micro }}
      >
        {activeTab === "reconciliation" && (
          <LgdReconciliationPanel
            reconciliationSummary={reconciliationSummary}
            reviewQueue={reviewQueue}
            onReconciliationUpdated={onReconciliationUpdated}
            selectedLocalityId={selectedLocalityId}
            onRefreshSelectedLocality={onRefreshSelectedLocality}
          />
        )}
        {activeTab === "stations" && (
          <StationsPanel stations={stations} selectedStationCode={selectedStationCode} />
        )}
        {activeTab === "sources" && (
          <DataSourcesPanel rasters={rasters} dataSources={dataSources} />
        )}
      </motion.div>
    </section>
  );
}

