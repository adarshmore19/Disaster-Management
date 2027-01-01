"use client";

import Link from "next/link";
import React, { useCallback, useEffect, useMemo, useState } from "react";
import { motion } from "motion/react";
import {
  AlertTriangleIcon,
  DatabaseIcon,
  MapLayersIcon,
  RefreshIcon,
} from "@/components/Icons";
import {
  DigitalTwinMapCanvas,
  type SelectedOpsMapFeature,
  type TwinColorMode,
} from "@/features/digital-twin/DigitalTwinMapCanvas";
import {
  fetchDigitalTwinLocalityDossier,
  fetchDigitalTwinOverlay,
  fetchDigitalTwinState,
  fetchDigitalTwinTimeline,
  fetchDistricts,
  fetchFloodEvents,
  fetchIncidentsGeoJson,
  fetchResourcesGeoJson,
  fetchRivers,
  fetchRoadClosuresGeoJson,
  fetchSheltersGeoJson,
  fetchStations,
} from "@/lib/api-client";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";
import type {
  DigitalTwinLocalityDossierResponse,
  DigitalTwinLocalityOverlayResponse,
  DigitalTwinStateResponse,
  DigitalTwinTimelineResponse,
  FloodEventItem,
  GeoJsonFeatureCollectionResponse,
  RiverSegmentProperties,
  StationProperties,
} from "@/types/api";

export function DigitalTwinConsoleView() {
  const [twinState, setTwinState] = useState<DigitalTwinStateResponse | null>(null);
  const [overlay, setOverlay] = useState<DigitalTwinLocalityOverlayResponse | null>(null);
  const [districts, setDistricts] = useState<GeoJsonFeatureCollectionResponse | null>(null);
  const [rivers, setRivers] =
    useState<GeoJsonFeatureCollectionResponse<RiverSegmentProperties> | null>(null);
  const [stations, setStations] =
    useState<GeoJsonFeatureCollectionResponse<StationProperties> | null>(null);
  const [opsIncidents, setOpsIncidents] =
    useState<GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null>(null);
  const [opsShelters, setOpsShelters] =
    useState<GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null>(null);
  const [opsResources, setOpsResources] =
    useState<GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null>(null);
  const [opsClosures, setOpsClosures] =
    useState<GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null>(null);
  const [includeUnverifiedOps, setIncludeUnverifiedOps] = useState(false);
  const [selectedOpsFeature, setSelectedOpsFeature] = useState<SelectedOpsMapFeature | null>(null);
  const [events, setEvents] = useState<FloodEventItem[]>([]);
  const [selectedEventId, setSelectedEventId] = useState<string>("");
  const [timeline, setTimeline] = useState<DigitalTwinTimelineResponse | null>(null);

  const [colorMode, setColorMode] = useState<TwinColorMode>("hand");
  const [visibleLayers, setVisibleLayers] = useState<Record<string, boolean>>({
    district_boundary: true,
    locality_polygons: true,
    river_networks: true,
    monitoring_stations: true,
    terrain_hand: true,
    ops_incidents: true,
    ops_shelters: true,
    ops_resources: true,
    ops_closures: true,
  });

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedLocalityId, setSelectedLocalityId] = useState<number | null>(null);
  const [dossier, setDossier] = useState<DigitalTwinLocalityDossierResponse | null>(null);
  const [dossierLoading, setDossierLoading] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadTwinWorkspace = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const [
        stateData,
        overlayData,
        distData,
        riverData,
        stationData,
        evData,
        incGeo,
        shelterGeo,
        resGeo,
        closureGeo,
      ] = await Promise.all([
        fetchDigitalTwinState(selectedEventId || undefined, undefined, signal),
        fetchDigitalTwinOverlay(
          { simplify_m: 150, limit: 2000, event_id: selectedEventId || undefined },
          undefined,
          signal
        ),
        fetchDistricts(undefined, signal),
        fetchRivers({ limit: 1500 }, undefined, signal),
        fetchStations(undefined, signal),
        fetchFloodEvents({ limit: 50 }, undefined, signal),
        fetchIncidentsGeoJson(!includeUnverifiedOps, undefined, signal).catch(() => null),
        fetchSheltersGeoJson(!includeUnverifiedOps, undefined, signal).catch(() => null),
        fetchResourcesGeoJson(undefined, signal).catch(() => null),
        fetchRoadClosuresGeoJson(!includeUnverifiedOps, undefined, signal).catch(() => null),
      ]);
      setTwinState(stateData);
      setOverlay(overlayData);
      setDistricts(distData);
      setRivers(riverData);
      setStations(stationData);
      setEvents(evData.items);
      setOpsIncidents(incGeo);
      setOpsShelters(shelterGeo);
      setOpsResources(resGeo);
      setOpsClosures(closureGeo);

      const firstFeature = overlayData.features[0];
      if (firstFeature && selectedLocalityId === null) {
        setSelectedLocalityId(Number(firstFeature.id));
      }
      const firstEv = evData.items[0];
      if (firstEv && !selectedEventId) {
        setSelectedEventId(firstEv.id);
      }
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") return;
      setError(err instanceof Error ? err.message : "Unable to load Flood Digital Twin.");
    } finally {
      setLoading(false);
    }
  }, [selectedEventId, selectedLocalityId, includeUnverifiedOps]);

  useEffect(() => {
    const controller = new AbortController();
    void loadTwinWorkspace(controller.signal);
    return () => controller.abort();
  }, [loadTwinWorkspace]);

  useEffect(() => {
    if (selectedLocalityId === null) return;
    const controller = new AbortController();
    setDossierLoading(true);
    fetchDigitalTwinLocalityDossier(
      selectedLocalityId,
      selectedEventId || undefined,
      undefined,
      controller.signal
    )
      .then((res) => setDossier(res))
      .catch((err) => {
        if (err instanceof Error && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Unable to inspect locality dossier.");
      })
      .finally(() => setDossierLoading(false));
    return () => controller.abort();
  }, [selectedLocalityId, selectedEventId]);

  useEffect(() => {
    if (!selectedEventId) {
      setTimeline(null);
      return;
    }
    const controller = new AbortController();
    fetchDigitalTwinTimeline(selectedEventId, undefined, controller.signal)
      .then((res) => setTimeline(res))
      .catch(() => setTimeline(null));
    return () => controller.abort();
  }, [selectedEventId]);

  const filteredLocalities = useMemo(() => {
    const feats = overlay?.features ?? [];
    const q = searchQuery.trim().toLowerCase();
    if (!q) return feats.slice(0, 8);
    return feats
      .filter(
        (f) =>
          f.properties.name.toLowerCase().includes(q) ||
          (f.properties.taluka_name ?? "").toLowerCase().includes(q)
      )
      .slice(0, 12);
  }, [overlay, searchQuery]);

  const toggleLayer = (layerId: string) => {
    setVisibleLayers((prev) => ({ ...prev, [layerId]: !(prev[layerId] ?? true) }));
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: MOTION_DURATION.base, ease: MOTION_EASE_OUT_EXPO }}
      className="space-y-8"
    >
      {/* Top Command Header & Overlay Mode Switcher */}
      <section className="border-b border-line pb-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2 text-xs font-medium text-ink-muted">
              <span>Chandrapur Flood Digital Twin</span>
              <span aria-hidden="true">·</span>
              <span className="font-mono">Storage: {twinState?.storage_crs ?? "EPSG:32644"}</span>
              <span aria-hidden="true">·</span>
              <span className="font-mono">Render: {twinState?.output_crs ?? "EPSG:4326"}</span>
            </div>
            <h2 className="font-display text-2xl font-semibold tracking-[-0.03em] text-ink sm:text-[1.75rem]">
              Spatial Evidence, Rust D8 HAND Relief & Hydraulic Readiness
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div
              role="group"
              aria-label="Map overlay evidence mode"
              className="inline-flex max-w-full flex-wrap rounded-lg border border-line bg-surface-muted p-0.5"
            >
              {(
                [
                  { id: "hand", label: "D8 HAND Terrain" },
                  { id: "risk", label: "ML Event Risk" },
                  { id: "identity", label: "LGD Identity" },
                ] as const
              ).map((mode) => (
                <button
                  key={mode.id}
                  type="button"
                  onClick={() => setColorMode(mode.id)}
                  className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                    colorMode === mode.id
                      ? "bg-surface-raised text-ink shadow-sm ring-1 ring-line-strong"
                      : "text-ink-muted hover:text-ink"
                  }`}
                >
                  {mode.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => void loadTwinWorkspace()}
              disabled={loading}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line-strong bg-surface-raised px-3 text-xs font-medium text-ink hover:bg-surface-hover disabled:opacity-60"
            >
              <RefreshIcon className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Sync
            </button>
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-3 rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-xs text-danger-fg"
          >
            {error}
          </div>
        )}
      </section>

      {/* Main 3-Column Digital Twin Workspace: Layer Catalog | MapLibre | Locality Dossier */}
      <section className="grid min-w-0 gap-4 lg:grid-cols-12">
        {/* Left Rail: 12-Layer Provenance & Visibility Registry */}
        <aside className="min-w-0 rounded-xl border border-line bg-surface p-4 lg:col-span-3 space-y-3">
          <div className="flex items-center justify-between border-b border-line pb-2">
            <div className="flex items-center gap-1.5">
              <MapLayersIcon className="h-4 w-4 text-accent" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-ink">
                12-Layer Evidence Registry
              </h3>
            </div>
            <span className="font-mono text-[10px] text-ink-muted tabular-nums">
              {twinState?.layers.filter((l) => l.status === "available").length ?? 0}/12 Ready
            </span>
          </div>

          <ul className="max-h-[470px] space-y-2 overflow-y-auto pr-1 text-xs">
            {(twinState?.layers ?? []).map((layer) => {
              const available = layer.status === "available";
              const isToggleable = [
                "district_boundary",
                "locality_polygons",
                "river_networks",
                "monitoring_stations",
                "terrain_hand",
              ].includes(layer.layer_id);
              const checked = visibleLayers[layer.layer_id] ?? true;

              return (
                <li
                  key={layer.layer_id}
                  className={`rounded-[4px] border p-2.5 ${
                    available
                      ? "border-line bg-surface-raised"
                      : "border-dashed border-line bg-surface-muted/40 opacity-75"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <label className="flex cursor-pointer items-start gap-2 font-medium text-ink">
                      {isToggleable && available ? (
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleLayer(layer.layer_id)}
                          className="mt-0.5 rounded border-line"
                        />
                      ) : (
                        <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-ink-muted/40" />
                      )}
                      <span>{layer.title}</span>
                    </label>
                    <span
                      className={`shrink-0 rounded-[2px] border px-1.5 py-0.5 font-mono text-[9px] uppercase ${
                        available
                          ? "border-ok-border bg-ok-bg text-ok-fg"
                          : "border-line bg-surface-muted text-ink-muted"
                      }`}
                    >
                      {available ? `${layer.record_count}` : "Unavailable"}
                    </span>
                  </div>
                  <p className="mt-1 text-[11px] leading-snug text-ink-muted">{layer.notes}</p>
                </li>
              );
            })}
          </ul>

          <div className="border-t border-line pt-3 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <p className="font-mono text-[10px] font-semibold uppercase tracking-wider text-ink-muted">
                Phase D Operational Layers
              </p>
              <label className="flex cursor-pointer items-center gap-1.5 text-[10px] text-ink-muted">
                <input
                  type="checkbox"
                  checked={includeUnverifiedOps}
                  onChange={(e) => setIncludeUnverifiedOps(e.target.checked)}
                  className="rounded border-line"
                />
                Include unverified
              </label>
            </div>
            <div className="grid grid-cols-1 gap-1.5 text-[11px]">
              {[
                { key: "ops_incidents", label: "Incidents", count: opsIncidents?.features.length ?? 0 },
                { key: "ops_shelters", label: "Shelters", count: opsShelters?.features.length ?? 0 },
                { key: "ops_resources", label: "Resources", count: opsResources?.features.length ?? 0 },
                { key: "ops_closures", label: "Road Closures", count: opsClosures?.features.length ?? 0 },
              ].map((opLayer) => (
                <label
                  key={opLayer.key}
                  className="flex cursor-pointer items-center justify-between rounded-[4px] border border-line bg-surface-raised px-2 py-1.5 text-ink"
                >
                  <span className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={visibleLayers[opLayer.key] ?? true}
                      onChange={() => toggleLayer(opLayer.key)}
                      className="rounded border-line"
                    />
                    {opLayer.label}
                  </span>
                  <span className="font-mono text-[10px] text-ink-muted tabular-nums">
                    {opLayer.count}
                  </span>
                </label>
              ))}
            </div>
          </div>
        </aside>

        {/* Center Canvas: Interactive MapLibre Digital Twin */}
        <div className="min-w-0 space-y-3 lg:col-span-6">
          <DigitalTwinMapCanvas
            districts={districts}
            overlay={overlay}
            rivers={rivers}
            stations={stations}
            incidents={opsIncidents}
            shelters={opsShelters}
            resources={opsResources}
            roadClosures={opsClosures}
            colorMode={colorMode}
            visibleLayers={visibleLayers}
            selectedLocalityId={selectedLocalityId}
            onSelectLocality={(id) => {
              setSelectedOpsFeature(null);
              setSelectedLocalityId(id);
            }}
            onSelectOpsFeature={(feat) => setSelectedOpsFeature(feat)}
          />

          {/* Quick Locality Search Bar under Map */}
          <div className="rounded-[6px] border border-line bg-surface p-3 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label htmlFor="twin-locality-search" className="text-xs font-medium text-ink">
                Jump to Locality Dossier
              </label>
              <input
                id="twin-locality-search"
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search Chandrapur village / taluka..."
                className="w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink sm:w-64"
              />
            </div>
            <div className="flex flex-wrap gap-1.5">
              {filteredLocalities.map((feat) => (
                <button
                  key={feat.id}
                  type="button"
                  onClick={() => setSelectedLocalityId(Number(feat.id))}
                  className={`rounded-[3px] border px-2 py-1 text-[11px] transition-colors ${
                    selectedLocalityId === Number(feat.id)
                      ? "border-accent bg-accent/10 font-medium text-ink"
                      : "border-line bg-surface-raised text-ink-muted hover:text-ink"
                  }`}
                >
                  {feat.properties.name}
                  {feat.properties.hand_mean_m !== null && (
                    <span className="ml-1 font-mono text-[10px]">
                      ({feat.properties.hand_mean_m.toFixed(1)}m)
                    </span>
                  )}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right Rail: Locality Twin Dossier Inspector */}
        <aside className="min-w-0 rounded-xl border border-line bg-surface p-4 lg:col-span-3 space-y-3">
          {selectedOpsFeature && (
            <div className="rounded-[4px] border border-accent/40 bg-accent/5 p-3 space-y-1.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-accent">
                  {selectedOpsFeature.kind.replace("_", " ")}
                </span>
                <span
                  className={`rounded-[2px] border px-1.5 py-0.5 font-mono text-[9px] uppercase ${
                    selectedOpsFeature.verified
                      ? "border-ok-border bg-ok-bg text-ok-fg"
                      : "border-warn-border bg-warn-bg text-warn-fg"
                  }`}
                >
                  {selectedOpsFeature.verified ? "Verified" : "Unverified"}
                </span>
              </div>
              <p className="font-semibold text-ink">{selectedOpsFeature.title}</p>
              <p className="text-[11px] text-ink-muted">{selectedOpsFeature.subtitle}</p>
              <div className="flex items-center justify-between pt-1">
                <Link
                  href={
                    selectedOpsFeature.kind === "incident"
                      ? `/incidents/${selectedOpsFeature.id}`
                      : selectedOpsFeature.kind === "shelter"
                        ? "/shelters"
                        : selectedOpsFeature.kind === "resource"
                          ? "/resources"
                          : "/road-closures"
                  }
                  className="font-mono text-[11px] font-medium text-accent underline underline-offset-2"
                >
                  Open record →
                </Link>
                <button
                  type="button"
                  onClick={() => setSelectedOpsFeature(null)}
                  className="text-[10px] text-ink-muted hover:text-ink"
                >
                  Dismiss
                </button>
              </div>
            </div>
          )}

          <div className="flex items-center gap-1.5 border-b border-line pb-2">
            <DatabaseIcon className="h-4 w-4 text-accent" />
            <h3 className="text-xs font-semibold uppercase tracking-wider text-ink">
              Locality Inspection Dossier
            </h3>
          </div>

          {dossierLoading ? (
            <div className="h-64 animate-pulse rounded-[4px] bg-surface-muted" />
          ) : dossier ? (
            <div className="space-y-3 text-xs">
              <div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <h4 className="text-base font-semibold text-ink">{dossier.name}</h4>
                  {dossier.is_identity_unverified && (
                    <span className="rounded-[2px] border border-warn-border bg-warn-bg px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase text-warn-fg">
                      Unverified Identity
                    </span>
                  )}
                </div>
                <p className="mt-0.5 font-mono text-[11px] text-ink-muted">
                  Taluka: {dossier.taluka_name ?? "Unattributed"} · Area:{" "}
                  {dossier.area_sq_km.toFixed(2)} km²
                </p>
              </div>

              <div className="rounded-[4px] border border-line bg-surface-raised p-3 space-y-1.5">
                <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                  Rust D8 HAND & Terrain Relief
                </p>
                <div className="grid grid-cols-2 gap-2 font-mono text-[11px] tabular-nums">
                  <div>
                    <span className="text-ink-muted">HAND Mean:</span>{" "}
                    <strong className="text-ink">
                      {dossier.terrain_metrics.hand_mean_m?.toFixed(2) ?? "—"} m
                    </strong>
                  </div>
                  <div>
                    <span className="text-ink-muted">HAND Min:</span>{" "}
                    <strong className="text-ink">
                      {dossier.terrain_metrics.hand_min_m?.toFixed(2) ?? "—"} m
                    </strong>
                  </div>
                  <div>
                    <span className="text-ink-muted">≤ 2m Share:</span>{" "}
                    <strong className="text-ink">
                      {dossier.terrain_metrics.hand_le_2m_frac !== null &&
                      dossier.terrain_metrics.hand_le_2m_frac !== undefined
                        ? `${(dossier.terrain_metrics.hand_le_2m_frac * 100).toFixed(0)}%`
                        : "—"}
                    </strong>
                  </div>
                  <div>
                    <span className="text-ink-muted">Elev Mean:</span>{" "}
                    <strong className="text-ink">
                      {dossier.terrain_metrics.elevation_mean_m?.toFixed(1) ?? "—"} m
                    </strong>
                  </div>
                </div>
              </div>

              <div className="rounded-[4px] border border-line bg-surface-raised p-3 space-y-1.5">
                <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                  WorldCover Exposure & River Proximity
                </p>
                <div className="grid grid-cols-2 gap-2 font-mono text-[11px] tabular-nums">
                  <div>
                    <span className="text-ink-muted">Built-up:</span>{" "}
                    <strong className="text-ink">
                      {dossier.landcover_metrics.builtup_frac !== null &&
                      dossier.landcover_metrics.builtup_frac !== undefined
                        ? `${(dossier.landcover_metrics.builtup_frac * 100).toFixed(1)}%`
                        : "—"}
                    </strong>
                  </div>
                  <div>
                    <span className="text-ink-muted">Cropland:</span>{" "}
                    <strong className="text-ink">
                      {dossier.landcover_metrics.cropland_frac !== null &&
                      dossier.landcover_metrics.cropland_frac !== undefined
                        ? `${(dossier.landcover_metrics.cropland_frac * 100).toFixed(1)}%`
                        : "—"}
                    </strong>
                  </div>
                  <div className="col-span-2">
                    <span className="text-ink-muted">Nearest River:</span>{" "}
                    <strong className="text-ink">
                      {dossier.river_proximity.dist_nearest_classified_river_m?.toFixed(0) ?? "—"}{" "}
                      m
                    </strong>
                  </div>
                </div>
              </div>

              <div className="rounded-[4px] border border-line bg-surface-muted/60 p-2.5 text-[11px] text-ink-muted space-y-1">
                {dossier.evidence_separation_notes.map((n) => (
                  <p key={n}>• {n}</p>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-xs text-ink-muted">
              Select a locality polygon on the map or search list to inspect its digital twin
              dossier.
            </p>
          )}
        </aside>
      </section>

      {/* Bottom Event Timeline & Hydraulic Simulation Boundary Notice */}
      <section className="grid min-w-0 gap-4 lg:grid-cols-2">
        <div className="min-w-0 rounded-xl border border-line bg-surface p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-ink">Event Observation Timeline</h3>
            <select
              aria-label="Digital twin event selector"
              value={selectedEventId}
              onChange={(e) => setSelectedEventId(e.target.value)}
              className="min-h-[34px] rounded-[4px] border border-line bg-surface-raised px-2 text-xs text-ink"
            >
              {events.length === 0 ? (
                <option value="">No flood events ingested</option>
              ) : (
                events.map((ev) => (
                  <option key={ev.id} value={ev.id}>
                    {ev.event_name}
                  </option>
                ))
              )}
            </select>
          </div>
          {timeline && timeline.snapshots.length > 0 ? (
            <ul className="space-y-1.5 text-xs">
              {timeline.snapshots.map((snap, i) => (
                <li
                  key={`${snap.timestamp}-${i}`}
                  className="flex items-center justify-between rounded-[4px] border border-line bg-surface-raised px-3 py-1.5"
                >
                  <span className="font-mono text-[11px] text-ink">{snap.timestamp}</span>
                  <span className="text-ink-muted">{snap.summary}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="rounded-[4px] border border-dashed border-line bg-surface-muted/40 p-3 text-xs text-ink-muted">
              {timeline?.empty_reason ??
                "No timestamped flood events or hydrometeorological frames available yet; SentinelAI never fabricates synthetic playback."}
            </p>
          )}
        </div>

        <div className="min-w-0 rounded-xl border border-line bg-surface p-4 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              <AlertTriangleIcon className="h-4 w-4 shrink-0 text-warn-fg" />
              <h3 className="text-sm font-semibold text-ink">
                Hydrodynamic Simulation Boundary Status
              </h3>
            </div>
            <span className="max-w-full break-all rounded-full border border-warn-border bg-warn-bg px-2.5 py-0.5 font-mono text-[10px] uppercase text-warn-fg">
              {twinState?.hydraulic_readiness.status ?? "blocked_missing_hydraulic_inputs"}
            </span>
          </div>
          <p className="text-xs leading-relaxed text-ink-muted">
            {twinState?.hydraulic_readiness.evidence_separation_notice}
          </p>
          <ul className="space-y-1 text-[11px] text-ink">
            {(twinState?.hydraulic_readiness.missing_hydraulic_inputs ?? []).map((item) => (
              <li key={item} className="rounded-[3px] border border-line bg-surface-muted/60 px-2.5 py-1">
                Missing: {item}
              </li>
            ))}
          </ul>
        </div>
      </section>
    </motion.div>
  );
}
