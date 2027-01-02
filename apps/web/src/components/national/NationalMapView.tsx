"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Map as MapLibreMap, NavigationControl, setWorkerUrl } from "maplibre-gl";
import type { GeoJSONSourceSpecification, StyleSpecification } from "maplibre-gl";
import { useTheme } from "@/components/ThemeProvider";
import { IncidentImageGallery } from "@/components/national/IncidentImageGallery";
import {
  HAZARD_CATEGORY_COLORS,
  HAZARD_CATEGORY_LABELS,
  formatNullableCount,
  severityTone,
  verificationTone,
} from "@/components/national/national-helpers";
import { Button, Card, EmptyState, PageHeading, StatusBadge } from "@/components/ui/Primitives";
import {
  fetchIncidentsGeoJson,
  fetchRoadClosuresGeoJson,
  fetchSheltersGeoJson,
} from "@/lib/api-client";
import {
  buildNationalMvtTileUrl,
  fetchHistoricalDisasterDetail,
  fetchHistoricalDisastersGeoJson,
  fetchNationalAdminUnitDetail,
  fetchNationalAdminUnits,
  fetchNationalBoundaries,
  fetchNationalMapLayer,
} from "@/lib/national-api";
import type {
  AdminUnitDetailResponse,
  AdminUnitSummary,
  HistoricalDisasterDetailResponse,
} from "@/types/national";

const INDIA_CENTER: [number, number] = [80.0, 21.6];
const INDIA_ZOOM = 4.05;
const CHANDRAPUR_CENTER: [number, number] = [79.32, 19.95];

let nationalWorkerReady = false;
function initWorker(): void {
  if (typeof window !== "undefined" && !nationalWorkerReady) {
    setWorkerUrl("/maplibre-gl-worker.mjs");
    nationalWorkerReady = true;
  }
}

function emptyFeatureCollection(): GeoJSONSourceSpecification["data"] {
  return { type: "FeatureCollection", features: [] };
}

function describeZoomTier(zoom: number): { label: string; notice: string } {
  if (zoom < 5.0) {
    return {
      label: `z${zoom.toFixed(1)} · Country & States (36 States/UTs)`,
      notice: "Zoom in past z≥5.0 to inspect 736 Districts & river/highway corridors.",
    };
  }
  if (zoom < 7.5) {
    return {
      label: `z${zoom.toFixed(1)} · State & District Mesh (736 Districts)`,
      notice: "District MVT boundaries, rivers & national roads active.",
    };
  }
  if (zoom < 9.5) {
    return {
      label: `z${zoom.toFixed(1)} · Regional Rail & City Network`,
      notice: "Authoritative village boundaries verified for Chandrapur pilot only; other districts show district tier.",
    };
  }
  return {
    label: `z${zoom.toFixed(1)} · Local Inspection Tier`,
    notice: "Village-level geometry exists for Chandrapur pilot (1,886 polygons); outside Chandrapur, coverage stops cleanly at District tier.",
  };
}

export function NationalMapView() {
  const { resolvedTheme } = useTheme();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapWrapperRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const [zoomLevel, setZoomLevel] = useState(INDIA_ZOOM);

  const [category, setCategory] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [severity, setSeverity] = useState("");
  const [verStatus, setVerStatus] = useState("");
  const [yearFrom, setYearFrom] = useState("");
  const [verifiedImagesOnly, setVerifiedImagesOnly] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<AdminUnitSummary[]>([]);

  const [showStates, setShowStates] = useState(true);
  const [showDistrictMvt, setShowDistrictMvt] = useState(true);
  const [showRivers, setShowRivers] = useState(true);
  const [showRoadsRail, setShowRoadsRail] = useState(true);
  const [showCities, setShowCities] = useState(true);
  const [showTerrain, setShowTerrain] = useState(false);
  const [showEvents, setShowEvents] = useState(true);
  const [showTracks, setShowTracks] = useState(true);
  const [showOpsLayer, setShowOpsLayer] = useState(true);
  const [eventOpacity, setEventOpacity] = useState(0.9);

  const [counts, setCounts] = useState({
    states: 0,
    events: 0,
    tracks: 0,
    rivers: 0,
    roads: 0,
    shelters: 0,
    incidents: 0,
    closures: 0,
  });
  const [selectedDisaster, setSelectedDisaster] =
    useState<HistoricalDisasterDetailResponse | null>(null);
  const [selectedUnit, setSelectedUnit] = useState<AdminUnitDetailResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || mapRef.current) return;

    const isDark = resolvedTheme === "dark";
    const initialStyle: StyleSpecification = {
      version: 8,
      sources: {
        "nat-dem": {
          type: "raster-dem",
          tiles: ["https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"],
          encoding: "terrarium",
          tileSize: 256,
          maxzoom: 12,
        },
        "nat-states": { type: "geojson", data: emptyFeatureCollection() },
        "nat-districts-mvt": {
          type: "vector",
          tiles: [buildNationalMvtTileUrl("district")],
          minzoom: 4,
          maxzoom: 12,
        },
        "nat-lakes": { type: "geojson", data: emptyFeatureCollection() },
        "nat-rivers": { type: "geojson", data: emptyFeatureCollection() },
        "nat-roads": { type: "geojson", data: emptyFeatureCollection() },
        "nat-railroads": { type: "geojson", data: emptyFeatureCollection() },
        "nat-cities": { type: "geojson", data: emptyFeatureCollection() },
        "nat-tracks": { type: "geojson", data: emptyFeatureCollection() },
        "nat-ops-shelters": { type: "geojson", data: emptyFeatureCollection() },
        "nat-ops-closures": { type: "geojson", data: emptyFeatureCollection() },
        "nat-ops-incidents": { type: "geojson", data: emptyFeatureCollection() },
        "nat-events": {
          type: "geojson",
          data: emptyFeatureCollection(),
          cluster: true,
          clusterMaxZoom: 6,
          clusterRadius: 34,
        },
      },
      layers: [
        {
          id: "nat-bg",
          type: "background",
          paint: { "background-color": isDark ? "#121410" : "#EAE4D8" },
        },
        {
          id: "nat-states-fill",
          type: "fill",
          source: "nat-states",
          paint: {
            "fill-color": isDark ? "#1E221B" : "#FAF6EE",
            "fill-opacity": 0.92,
          },
        },
        {
          id: "nat-hillshade",
          type: "hillshade",
          source: "nat-dem",
          layout: { visibility: "none" },
          paint: {
            "hillshade-exaggeration": 0.35,
            "hillshade-shadow-color": isDark ? "#0A0C08" : "#8B8170",
            "hillshade-highlight-color": isDark ? "#33392E" : "#FFFDF8",
          },
        },
        {
          id: "nat-lakes-fill",
          type: "fill",
          source: "nat-lakes",
          minzoom: 4,
          paint: {
            "fill-color": isDark ? "#1B3F52" : "#B8DCEB",
            "fill-opacity": 0.75,
          },
        },
        {
          id: "nat-rivers-line",
          type: "line",
          source: "nat-rivers",
          minzoom: 4,
          paint: {
            "line-color": isDark ? "#3898B8" : "#2B7A9B",
            "line-width": ["interpolate", ["linear"], ["zoom"], 4, 0.85, 8, 1.8],
            "line-opacity": 0.72,
          },
        },
        {
          id: "nat-railroads-line",
          type: "line",
          source: "nat-railroads",
          minzoom: 5.5,
          paint: {
            "line-color": isDark ? "#666B5E" : "#8C8577",
            "line-width": 0.8,
            "line-dasharray": [3, 2],
            "line-opacity": 0.65,
          },
        },
        {
          id: "nat-roads-line",
          type: "line",
          source: "nat-roads",
          minzoom: 4.8,
          paint: {
            "line-color": isDark ? "#B08952" : "#B87C3B",
            "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.85, 9, 1.9],
            "line-opacity": 0.6,
          },
        },
        {
          id: "nat-districts-line",
          type: "line",
          source: "nat-districts-mvt",
          "source-layer": "district",
          minzoom: 5,
          paint: {
            "line-color": isDark ? "#383D33" : "#CFC6B6",
            "line-width": 0.75,
          },
        },
        {
          id: "nat-states-line",
          type: "line",
          source: "nat-states",
          paint: {
            "line-color": isDark ? "#6B7263" : "#7B7568",
            "line-width": 1.3,
          },
        },
        {
          id: "nat-tracks-line",
          type: "line",
          source: "nat-tracks",
          paint: {
            "line-color": "#4F46E5",
            "line-width": 1.15,
            "line-opacity": 0.28,
          },
        },
        {
          id: "nat-cities-circle",
          type: "circle",
          source: "nat-cities",
          minzoom: 4.5,
          paint: {
            "circle-radius": ["interpolate", ["linear"], ["zoom"], 4.5, 2.1, 8, 4.2],
            "circle-color": isDark ? "#ECEAE1" : "#252820",
            "circle-stroke-width": 1,
            "circle-stroke-color": isDark ? "#151713" : "#FFFCF5",
          },
        },
        {
          id: "nat-ops-closures-line",
          type: "line",
          source: "nat-ops-closures",
          paint: { "line-color": "#DC2626", "line-width": 2.4 },
        },
        {
          id: "nat-ops-shelters-point",
          type: "circle",
          source: "nat-ops-shelters",
          paint: {
            "circle-radius": 5.5,
            "circle-color": "#16A34A",
            "circle-stroke-width": 1.4,
            "circle-stroke-color": "#FFFFFF",
          },
        },
        {
          id: "nat-ops-incidents-point",
          type: "circle",
          source: "nat-ops-incidents",
          paint: {
            "circle-radius": 6,
            "circle-color": "#F59E0B",
            "circle-stroke-width": 1.4,
            "circle-stroke-color": "#151713",
          },
        },
        {
          id: "nat-events-clusters",
          type: "circle",
          source: "nat-events",
          filter: ["has", "point_count"],
          paint: {
            "circle-color": isDark ? "#83B6C8" : "#245C72",
            "circle-radius": ["step", ["get", "point_count"], 14, 25, 19, 100, 25],
            "circle-stroke-width": 1.5,
            "circle-stroke-color": isDark ? "#151713" : "#FFFCF5",
            "circle-opacity": 0.9,
          },
        },
        {
          id: "nat-events-points",
          type: "circle",
          source: "nat-events",
          filter: ["!", ["has", "point_count"]],
          paint: {
            "circle-radius": [
              "case",
              [">", ["coalesce", ["get", "image_count"], 0], 0],
              8.5,
              ["match", ["get", "severity"], "catastrophic", 7.5, "critical", 6.5, "high", 5.5, 4.5],
            ],
            "circle-color": [
              "match",
              ["get", "hazard_category"],
              "hydrological",
              HAZARD_CATEGORY_COLORS.hydrological,
              "geological",
              HAZARD_CATEGORY_COLORS.geological,
              "meteorological",
              HAZARD_CATEGORY_COLORS.meteorological,
              "wildfire",
              HAZARD_CATEGORY_COLORS.wildfire,
              "coastal_marine",
              HAZARD_CATEGORY_COLORS.coastal_marine,
              "cryospheric",
              HAZARD_CATEGORY_COLORS.cryospheric,
              "#6B7280",
            ],
            "circle-stroke-width": [
              "case",
              [">", ["coalesce", ["get", "image_count"], 0], 0],
              2.4,
              1.2,
            ],
            "circle-stroke-color": [
              "case",
              [">", ["coalesce", ["get", "image_count"], 0], 0],
              "#FBBF24",
              isDark ? "#151713" : "#FFFFFF",
            ],
            "circle-opacity": 0.9,
          },
        },
      ],
    };

    try {
      initWorker();
      const map = new MapLibreMap({
        container,
        center: INDIA_CENTER,
        zoom: INDIA_ZOOM,
        style: initialStyle,
        attributionControl: false,
      });
      map.addControl(new NavigationControl({ showCompass: false }), "top-right");

      map.on("load", () => setMapReady(true));
      map.on("zoom", () => setZoomLevel(map.getZoom()));
      map.on("click", "nat-events-points", (ev) => {
        const feat = ev.features?.[0];
        const did = feat?.properties?.id;
        if (typeof did === "string") {
          setSelectedUnit(null);
          void fetchHistoricalDisasterDetail(did).then(setSelectedDisaster).catch(() => {});
        }
      });
      map.on("click", "nat-states-fill", (ev) => {
        const eventFeatures = map.queryRenderedFeatures(ev.point, {
          layers: ["nat-events-points", "nat-events-clusters"],
        });
        if (eventFeatures.length > 0) return;
        const feat = ev.features?.[0];
        const uid = feat?.properties?.id;
        if (typeof uid === "number") {
          setSelectedDisaster(null);
          void fetchNationalAdminUnitDetail(uid).then(setSelectedUnit).catch(() => {});
        }
      });
      map.on("click", "nat-events-clusters", (ev) => {
        const feat = ev.features?.[0];
        if (!feat || feat.geometry.type !== "Point") return;
        map.easeTo({
          center: feat.geometry.coordinates as [number, number],
          zoom: Math.min(8, map.getZoom() + 1.8),
        });
      });

      mapRef.current = map;
      return () => {
        map.remove();
        mapRef.current = null;
      };
    } catch (err) {
      setError(err instanceof Error ? err.message : "MapLibre failed to initialize");
      return undefined;
    }
  }, [resolvedTheme]);

  // Load state polygons + Natural Earth India base detail layers + public ops overlays
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const ctrl = new AbortController();
    const setSourceData = (sourceId: string, data: unknown) => {
      const src = map.getSource(sourceId);
      if (src && "setData" in src) {
        (src as { setData: (d: unknown) => void }).setData(data);
      }
    };

    void Promise.allSettled([
      fetchNationalBoundaries({ level: "state", simplify_deg: 0.025, limit: 100 }, undefined, ctrl.signal),
      fetchNationalMapLayer("rivers", undefined, 1500, undefined, ctrl.signal),
      fetchNationalMapLayer("lakes", undefined, 500, undefined, ctrl.signal),
      fetchNationalMapLayer("roads", undefined, 2500, undefined, ctrl.signal),
      fetchNationalMapLayer("railroads", undefined, 1500, undefined, ctrl.signal),
      fetchNationalMapLayer("populated_places", undefined, 500, undefined, ctrl.signal),
      fetchSheltersGeoJson(true, undefined, ctrl.signal),
      fetchIncidentsGeoJson(false, undefined, ctrl.signal),
      fetchRoadClosuresGeoJson(true, undefined, ctrl.signal),
    ]).then(([st, rv, lk, rd, rr, ct, sh, inc, rc]) => {
      if (ctrl.signal.aborted) return;
      if (st.status === "fulfilled") {
        setSourceData("nat-states", st.value);
        setCounts((p) => ({ ...p, states: st.value.features.length }));
      }
      if (rv.status === "fulfilled") {
        setSourceData("nat-rivers", rv.value);
        setCounts((p) => ({ ...p, rivers: rv.value.features.length }));
      }
      if (lk.status === "fulfilled") setSourceData("nat-lakes", lk.value);
      if (rd.status === "fulfilled") {
        setSourceData("nat-roads", rd.value);
        setCounts((p) => ({ ...p, roads: rd.value.features.length }));
      }
      if (rr.status === "fulfilled") setSourceData("nat-railroads", rr.value);
      if (ct.status === "fulfilled") setSourceData("nat-cities", ct.value);
      if (sh.status === "fulfilled") {
        setSourceData("nat-ops-shelters", sh.value);
        setCounts((p) => ({ ...p, shelters: sh.value.features.length }));
      }
      if (inc.status === "fulfilled") {
        setSourceData("nat-ops-incidents", inc.value);
        setCounts((p) => ({ ...p, incidents: inc.value.features.length }));
      }
      if (rc.status === "fulfilled") {
        setSourceData("nat-ops-closures", rc.value);
        setCounts((p) => ({ ...p, closures: rc.value.features.length }));
      }
    });

    return () => ctrl.abort();
  }, [mapReady]);

  // Load filtered disasters GeoJSON
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const ctrl = new AbortController();
    fetchHistoricalDisastersGeoJson(
      {
        hazard_category: category || undefined,
        state_name: stateFilter.trim() || undefined,
        severity: severity || undefined,
        verification_status: verStatus || undefined,
        year_from: yearFrom ? Number(yearFrom) : undefined,
        verified_images_only: verifiedImagesOnly || undefined,
        include_tracks: true,
        limit: 1800,
      },
      undefined,
      ctrl.signal
    )
      .then((fc) => {
        const evSrc = map.getSource("nat-events");
        if (evSrc && "setData" in evSrc) {
          (evSrc as { setData: (d: unknown) => void }).setData({
            type: "FeatureCollection",
            features: fc.features,
          });
        }
        const trSrc = map.getSource("nat-tracks");
        if (trSrc && "setData" in trSrc) {
          (trSrc as { setData: (d: unknown) => void }).setData({
            type: "FeatureCollection",
            features: fc.track_features ?? [],
          });
        }
        setCounts((prev) => ({
          ...prev,
          events: fc.features.length,
          tracks: fc.track_features?.length ?? 0,
        }));
      })
      .catch((err) => {
        if (!ctrl.signal.aborted) {
          setError(err instanceof Error ? err.message : "Failed to load events");
        }
      });
    return () => ctrl.abort();
  }, [mapReady, category, stateFilter, severity, verStatus, yearFrom, verifiedImagesOnly]);

  // Sync layer visibility & event opacity
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const setVis = (id: string, visible: boolean) => {
      if (map.getLayer(id)) {
        map.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
      }
    };
    setVis("nat-states-fill", showStates);
    setVis("nat-states-line", showStates);
    setVis("nat-districts-line", showDistrictMvt);
    setVis("nat-rivers-line", showRivers);
    setVis("nat-lakes-fill", showRivers);
    setVis("nat-roads-line", showRoadsRail);
    setVis("nat-railroads-line", showRoadsRail);
    setVis("nat-cities-circle", showCities);
    setVis("nat-hillshade", showTerrain);
    setVis("nat-events-points", showEvents);
    setVis("nat-events-clusters", showEvents);
    setVis("nat-tracks-line", showTracks);
    setVis("nat-ops-shelters-point", showOpsLayer);
    setVis("nat-ops-incidents-point", showOpsLayer);
    setVis("nat-ops-closures-line", showOpsLayer);

    if (map.getLayer("nat-events-points")) {
      map.setPaintProperty("nat-events-points", "circle-opacity", eventOpacity);
    }
    if (map.getLayer("nat-events-clusters")) {
      map.setPaintProperty("nat-events-clusters", "circle-opacity", eventOpacity);
    }
  }, [
    mapReady,
    showStates,
    showDistrictMvt,
    showRivers,
    showRoadsRail,
    showCities,
    showTerrain,
    showEvents,
    showTracks,
    showOpsLayer,
    eventOpacity,
  ]);

  // Geographic quick search across India admin units
  useEffect(() => {
    const q = searchQuery.trim();
    if (q.length < 2) {
      setSearchResults([]);
      return;
    }
    const ctrl = new AbortController();
    const timer = setTimeout(() => {
      void fetchNationalAdminUnits({ q, limit: 6 }, undefined, ctrl.signal)
        .then((res) => setSearchResults(res.items))
        .catch(() => {});
    }, 220);
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [searchQuery]);

  const zoomTier = describeZoomTier(zoomLevel);

  return (
    <div className="space-y-4">
      <PageHeading
        eyebrow="SENTINELAI INDIA · EPSG:4326 VECTOR TILES, BASE HYDROLOGY & EVIDENCE IMAGERY"
        title="India National Disaster Intelligence Map"
        description="Interactive India-wide MapLibre workspace featuring 36 State boundaries, zoom-activated 736 District MVT tiles, Natural Earth rivers/roads/rail/cities, public operations overlays, and verified event photo galleries."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="secondary"
              onClick={() => mapRef.current?.flyTo({ center: CHANDRAPUR_CENTER, zoom: 8.6 })}
            >
              Fly to Chandrapur Pilot
            </Button>
            <Button
              variant="secondary"
              onClick={() => mapRef.current?.flyTo({ center: INDIA_CENTER, zoom: INDIA_ZOOM })}
            >
              Reset India View
            </Button>
            <Button
              variant="secondary"
              onClick={() => {
                const el = mapWrapperRef.current;
                if (!el) return;
                if (document.fullscreenElement) {
                  void document.exitFullscreen();
                } else if (el.requestFullscreen) {
                  void el.requestFullscreen();
                }
              }}
            >
              Fullscreen
            </Button>
          </div>
        }
      />

      <Card className="space-y-3 p-3.5">
        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-6">
          <div className="relative">
            <input
              type="search"
              aria-label="Search India state or district"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search State / District..."
              className="min-h-9 w-full rounded-lg border border-line bg-surface px-2.5 text-xs text-ink"
            />
            {searchResults.length > 0 && (
              <div className="absolute left-0 right-0 top-10 z-30 max-h-48 overflow-y-auto rounded-lg border border-line-strong bg-surface shadow-lg">
                {searchResults.map((u) => (
                  <button
                    key={u.id}
                    type="button"
                    onClick={() => {
                      setSearchResults([]);
                      setSearchQuery(u.name);
                      if (u.centroid_lon !== null && u.centroid_lat !== null) {
                        mapRef.current?.flyTo({
                          center: [u.centroid_lon, u.centroid_lat],
                          zoom: u.level === "state" || u.level === "union_territory" ? 6.2 : 8.2,
                        });
                      }
                      void fetchNationalAdminUnitDetail(u.id).then(setSelectedUnit).catch(() => {});
                    }}
                    className="block w-full border-b border-line px-3 py-2 text-left text-xs hover:bg-surface-hover"
                  >
                    <span className="font-medium text-ink">{u.name}</span>{" "}
                    <span className="font-mono text-[10px] text-ink-muted">
                      ({u.level}{u.state_name ? ` · ${u.state_name}` : ""})
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>
          <select
            aria-label="Map hazard filter"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="min-h-9 rounded-lg border border-line bg-surface px-2.5 text-xs text-ink"
          >
            <option value="">All Hazards</option>
            {Object.entries(HAZARD_CATEGORY_LABELS).map(([k, lbl]) => (
              <option key={k} value={k}>
                {lbl}
              </option>
            ))}
          </select>
          <input
            type="text"
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            placeholder="Filter State (e.g. Odisha)"
            className="min-h-9 rounded-lg border border-line bg-surface px-2.5 text-xs text-ink"
          />
          <select
            aria-label="Map severity filter"
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
            className="min-h-9 rounded-lg border border-line bg-surface px-2.5 text-xs text-ink"
          >
            <option value="">All Severities</option>
            <option value="catastrophic">Catastrophic</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
          </select>
          <select
            aria-label="Map verification filter"
            value={verStatus}
            onChange={(e) => setVerStatus(e.target.value)}
            className="min-h-9 rounded-lg border border-line bg-surface px-2.5 text-xs text-ink"
          >
            <option value="">All Verification States</option>
            <option value="VERIFIED">Verified</option>
            <option value="PARTIALLY_VERIFIED">Partially Verified</option>
            <option value="CONFLICTED">Conflicted</option>
          </select>
          <input
            type="number"
            aria-label="Minimum year"
            value={yearFrom}
            onChange={(e) => setYearFrom(e.target.value)}
            placeholder="From Year (e.g. 2000)"
            className="min-h-9 rounded-lg border border-line bg-surface px-2.5 text-xs text-ink"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-2.5 text-xs text-ink">
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showStates} onChange={(e) => setShowStates(e.target.checked)} />
              States ({counts.states})
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showDistrictMvt} onChange={(e) => setShowDistrictMvt(e.target.checked)} />
              Districts MVT (z≥5)
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showRivers} onChange={(e) => setShowRivers(e.target.checked)} />
              Rivers &amp; Lakes ({counts.rivers})
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showRoadsRail} onChange={(e) => setShowRoadsRail(e.target.checked)} />
              Roads &amp; Rail ({counts.roads})
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showCities} onChange={(e) => setShowCities(e.target.checked)} />
              Cities
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showTerrain} onChange={(e) => setShowTerrain(e.target.checked)} />
              DEM Relief
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showEvents} onChange={(e) => setShowEvents(e.target.checked)} />
              Events ({counts.events})
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showTracks} onChange={(e) => setShowTracks(e.target.checked)} />
              Cyclone Tracks ({counts.tracks})
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={showOpsLayer} onChange={(e) => setShowOpsLayer(e.target.checked)} />
              Live Ops ({counts.incidents + counts.shelters + counts.closures})
            </label>
            <label className="flex items-center gap-1.5 font-medium text-accent">
              <input
                type="checkbox"
                checked={verifiedImagesOnly}
                onChange={(e) => setVerifiedImagesOnly(e.target.checked)}
              />
              With Verified Imagery
            </label>
          </div>
          <label className="flex items-center gap-2 font-mono text-[11px] text-ink-muted">
            <span>Opacity</span>
            <input
              type="range"
              min="0.25"
              max="1"
              step="0.05"
              aria-label="Hazard layer opacity"
              value={eventOpacity}
              onChange={(e) => setEventOpacity(Number(e.target.value))}
              className="w-20"
            />
          </label>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-surface-muted/40 px-3 py-1.5 text-[11px]">
          <span className="font-mono font-medium text-ink">{zoomTier.label}</span>
          <span className="text-ink-muted">{zoomTier.notice}</span>
        </div>
      </Card>

      {error && <Card className="p-3 text-xs text-danger-fg">{error}</Card>}

      <div ref={mapWrapperRef} className="grid gap-4 lg:grid-cols-12">
        <div className="relative h-[580px] overflow-hidden rounded-2xl border border-line bg-surface lg:col-span-8">
          <div ref={containerRef} className="h-full w-full" aria-label="India multi-hazard map" />
          <div className="pointer-events-none absolute bottom-3 left-3 max-w-[92%] rounded-lg border border-line bg-surface/92 px-3 py-2 text-[10px] text-ink shadow-sm backdrop-blur-sm">
            <div className="flex flex-wrap items-center gap-3">
              {Object.entries(HAZARD_CATEGORY_COLORS)
                .slice(0, 6)
                .map(([k, color]) => (
                  <span key={k} className="flex items-center gap-1.5">
                    <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color }} />
                    {HAZARD_CATEGORY_LABELS[k] ?? k}
                  </span>
                ))}
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full border-2 border-[#FBBF24] bg-transparent" />
                Has Verified Photo Evidence
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                Verified Shelter
              </span>
            </div>
          </div>
        </div>

        <Card className="flex h-[580px] flex-col justify-between overflow-y-auto p-5 lg:col-span-4">
          {selectedDisaster ? (
            <div className="space-y-3 text-xs">
              <p className="font-mono text-[10px] text-ink-muted">
                {selectedDisaster.disaster.event_code} · {selectedDisaster.disaster.location_accuracy}
              </p>
              <h3 className="font-display text-lg font-semibold text-ink">
                {selectedDisaster.disaster.event_name}
              </h3>
              <div className="flex flex-wrap gap-1.5">
                <StatusBadge tone={severityTone(selectedDisaster.disaster.severity)}>
                  {selectedDisaster.disaster.severity}
                </StatusBadge>
                <StatusBadge tone={verificationTone(selectedDisaster.disaster.verification_status)}>
                  {selectedDisaster.disaster.verification_status}
                </StatusBadge>
              </div>
              <div className="space-y-1.5 border-t border-line pt-3">
                <p>
                  <strong className="text-ink">Location:</strong>{" "}
                  {[selectedDisaster.disaster.district_name, selectedDisaster.disaster.state_name]
                    .filter(Boolean)
                    .join(", ") || "Offshore / Regional"}
                </p>
                <p>
                  <strong className="text-ink">Date:</strong>{" "}
                  {selectedDisaster.disaster.start_date ?? "NULL"}
                </p>
                <p>
                  <strong className="text-ink">Deaths:</strong>{" "}
                  {formatNullableCount(selectedDisaster.disaster.deaths)}
                </p>
                <p>
                  <strong className="text-ink">Sources ({selectedDisaster.sources.length}):</strong>{" "}
                  {selectedDisaster.sources.map((s) => s.source_org).join(", ")}
                </p>
              </div>

              <div className="border-t border-line pt-3">
                <IncidentImageGallery images={selectedDisaster.images ?? []} />
              </div>

              <Link href="/national/disasters" className="block pt-2">
                <Button variant="secondary" className="w-full">
                  Open Full Registry &amp; Officer Review
                </Button>
              </Link>
            </div>
          ) : selectedUnit ? (
            <div className="space-y-3 text-xs">
              <p className="font-mono text-[10px] uppercase text-ink-muted">
                {selectedUnit.unit.level} · {selectedUnit.unit.canonical_code}
              </p>
              <h3 className="font-display text-lg font-semibold text-ink">
                {selectedUnit.unit.name}
              </h3>
              <p className="text-ink-muted">
                Districts/Children: {selectedUnit.children_total} · Geo-Attributed Disasters:{" "}
                <strong className="text-ink">{selectedUnit.disaster_count}</strong>
              </p>
              <p className="rounded-md bg-surface-muted/40 p-2 text-[11px] text-ink-muted">
                Coverage note:{" "}
                {selectedUnit.unit.state_name === "Maharashtra"
                  ? "Chandrapur district inside Maharashtra includes 1,886 verified village boundaries; remaining districts stop at District level."
                  : "State & District boundaries mapped nationwide; village boundaries not yet supplied for this state."}
              </p>
              {selectedUnit.recent_disasters.length > 0 && (
                <div className="space-y-1.5 border-t border-line pt-3">
                  <p className="font-medium text-ink">Recent Attributed Events</p>
                  {selectedUnit.recent_disasters.slice(0, 6).map((d) => (
                    <button
                      key={d.id}
                      type="button"
                      onClick={() => {
                        setSelectedUnit(null);
                        void fetchHistoricalDisasterDetail(d.id)
                          .then(setSelectedDisaster)
                          .catch(() => {});
                      }}
                      className="block w-full rounded-lg border border-line p-2 text-left hover:bg-surface-hover/50"
                    >
                      <p className="font-medium text-ink">{d.event_name}</p>
                      <p className="font-mono text-[10px] text-ink-muted">
                        {d.start_date ?? "Undated"} · {d.hazard_id} · {d.severity}
                      </p>
                    </button>
                  ))}
                </div>
              )}
              {selectedUnit.unit.state_name === "Maharashtra" && (
                <Link href="/map" className="block pt-2">
                  <Button variant="primary" className="w-full">
                    Open Chandrapur 1,886-Village Pilot GIS
                  </Button>
                </Link>
              )}
            </div>
          ) : (
            <EmptyState
              title="Click State or Event on Map"
              description="Toggle Rivers, Roads, Rail, DEM Relief & Live Ops overlays. Gold-ringed disaster markers include verified open-license photos & satellite scenes."
            />
          )}
        </Card>
      </div>
    </div>
  );
}
