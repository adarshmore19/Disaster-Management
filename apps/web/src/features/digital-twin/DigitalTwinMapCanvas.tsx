"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Map as MapLibreMap,
  NavigationControl,
  ScaleControl,
  setWorkerUrl,
  type ExpressionSpecification,
  type GeoJSONSource,
  type MapLayerMouseEvent,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { ResetViewIcon } from "@/components/Icons";
import { useTheme } from "@/components/ThemeProvider";
import { getMapPalette } from "@/components/map/map-palette";
import type {
  DigitalTwinLocalityOverlayResponse,
  GeoJsonFeatureCollectionResponse,
  RiverSegmentProperties,
  StationProperties,
} from "@/types/api";

export type TwinColorMode = "hand" | "risk" | "identity";

export interface SelectedOpsMapFeature {
  kind: "incident" | "shelter" | "resource" | "road_closure";
  id: string;
  title: string;
  subtitle: string;
  verified: boolean;
}

export interface TwinMapProps {
  districts: GeoJsonFeatureCollectionResponse | null;
  overlay: DigitalTwinLocalityOverlayResponse | null;
  rivers: GeoJsonFeatureCollectionResponse<RiverSegmentProperties> | null;
  stations: GeoJsonFeatureCollectionResponse<StationProperties> | null;
  incidents?: GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null;
  shelters?: GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null;
  resources?: GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null;
  roadClosures?: GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null;
  colorMode: TwinColorMode;
  visibleLayers: Record<string, boolean>;
  selectedLocalityId: number | null;
  onSelectLocality: (localityId: number) => void;
  onSelectOpsFeature?: (feat: SelectedOpsMapFeature) => void;
}

type MapGeoJsonInput = Parameters<GeoJSONSource["setData"]>[0];

const DEFAULT_CENTER: [number, number] = [79.35, 20.0];
const DEFAULT_ZOOM = 8.3;

let workerConfigured = false;
function ensureMapLibreWorker(): void {
  if (typeof window !== "undefined" && !workerConfigured) {
    setWorkerUrl("/maplibre-gl-worker.mjs");
    workerConfigured = true;
  }
}

function emptyFc(): MapGeoJsonInput {
  return { type: "FeatureCollection", features: [] };
}

function buildLocalityFillExpression(
  mode: TwinColorMode,
  fallbackColor: string
): ExpressionSpecification | string {
  if (mode === "hand") {
    return [
      "case",
      ["==", ["get", "hand_mean_m"], null],
      fallbackColor,
      [
        "step",
        ["to-number", ["get", "hand_mean_m"], 99],
        "#DC2626",
        2.0,
        "#D97706",
        5.0,
        "#0284C7",
        12.0,
        "#475569",
      ],
    ];
  }
  if (mode === "risk") {
    return [
      "case",
      ["==", ["get", "risk_score"], null],
      fallbackColor,
      [
        "step",
        ["to-number", ["get", "risk_score"], 0],
        "#15803D",
        0.25,
        "#0284C7",
        0.5,
        "#D97706",
        0.75,
        "#B91C1C",
      ],
    ];
  }
  return [
    "case",
    ["==", ["get", "is_identity_unverified"], true],
    "#D97706",
    "#0D9488",
  ];
}

export function DigitalTwinMapCanvas({
  districts,
  overlay,
  rivers,
  stations,
  incidents,
  shelters,
  resources,
  roadClosures,
  colorMode,
  visibleLayers,
  selectedLocalityId,
  onSelectLocality,
  onSelectOpsFeature,
}: TwinMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const [webglUnsupported, setWebglUnsupported] = useState(false);
  const [hoverInfo, setHoverInfo] = useState<{
    name: string;
    handMean: number | null;
    riskScore: number | null;
  } | null>(null);

  const { resolvedTheme } = useTheme();
  const palette = useMemo(() => getMapPalette(resolvedTheme), [resolvedTheme]);

  const onSelectRef = useRef(onSelectLocality);
  useEffect(() => {
    onSelectRef.current = onSelectLocality;
  }, [onSelectLocality]);

  const onSelectOpsRef = useRef(onSelectOpsFeature);
  useEffect(() => {
    onSelectOpsRef.current = onSelectOpsFeature;
  }, [onSelectOpsFeature]);

  const districtGeoJson = useMemo<MapGeoJsonInput>(() => {
    if (!districts) return emptyFc();
    return {
      type: "FeatureCollection",
      features: districts.features.map((f) => ({
        type: "Feature" as const,
        id: f.id,
        geometry: f.geometry as never,
        properties: f.properties as Record<string, unknown>,
      })),
    };
  }, [districts]);

  const overlayGeoJson = useMemo<MapGeoJsonInput>(() => {
    if (!overlay) return emptyFc();
    return {
      type: "FeatureCollection",
      features: overlay.features.map((f) => ({
        type: "Feature" as const,
        id: f.id,
        geometry: f.geometry as never,
        properties: f.properties as unknown as Record<string, unknown>,
      })),
    };
  }, [overlay]);

  const riversGeoJson = useMemo<MapGeoJsonInput>(() => {
    if (!rivers) return emptyFc();
    return {
      type: "FeatureCollection",
      features: rivers.features.map((f) => ({
        type: "Feature" as const,
        id: f.id,
        geometry: f.geometry as never,
        properties: f.properties as unknown as Record<string, unknown>,
      })),
    };
  }, [rivers]);

  const stationsGeoJson = useMemo<MapGeoJsonInput>(() => {
    if (!stations) return emptyFc();
    return {
      type: "FeatureCollection",
      features: stations.features
        .filter((f) => f.geometry?.type === "Point")
        .map((f) => ({
          type: "Feature" as const,
          id: f.id,
          geometry: f.geometry as never,
          properties: f.properties as unknown as Record<string, unknown>,
        })),
    };
  }, [stations]);

  const toGenericFc = useCallback(
    (fc?: GeoJsonFeatureCollectionResponse<Record<string, unknown>> | null): MapGeoJsonInput => {
      if (!fc) return emptyFc();
      return {
        type: "FeatureCollection",
        features: fc.features.map((f) => ({
          type: "Feature" as const,
          id: f.id,
          geometry: f.geometry as never,
          properties: f.properties as Record<string, unknown>,
        })),
      };
    },
    []
  );

  const incidentsGeoJson = useMemo(() => toGenericFc(incidents), [incidents, toGenericFc]);
  const sheltersGeoJson = useMemo(() => toGenericFc(shelters), [shelters, toGenericFc]);
  const resourcesGeoJson = useMemo(() => toGenericFc(resources), [resources, toGenericFc]);
  const closuresGeoJson = useMemo(() => toGenericFc(roadClosures), [roadClosures, toGenericFc]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    ensureMapLibreWorker();

    try {
      const map = new MapLibreMap({
        container: containerRef.current,
        center: DEFAULT_CENTER,
        zoom: DEFAULT_ZOOM,
        style: {
          version: 8,
          sources: {
            "twin-district": { type: "geojson", data: emptyFc() },
            "twin-localities": { type: "geojson", data: emptyFc() },
            "twin-rivers": { type: "geojson", data: emptyFc() },
            "twin-stations": { type: "geojson", data: emptyFc() },
            "ops-closures": { type: "geojson", data: emptyFc() },
            "ops-shelters": { type: "geojson", data: emptyFc() },
            "ops-resources": { type: "geojson", data: emptyFc() },
            "ops-incidents": { type: "geojson", data: emptyFc() },
          },
          layers: [
            { id: "twin-bg", type: "background", paint: { "background-color": palette.bg } },
            {
              id: "twin-localities-fill",
              type: "fill",
              source: "twin-localities",
              paint: {
                "fill-color": buildLocalityFillExpression(colorMode, palette.localityFill),
                "fill-opacity": 0.62,
              },
            },
            {
              id: "twin-localities-outline",
              type: "line",
              source: "twin-localities",
              paint: { "line-color": palette.localityOutline, "line-width": 0.65 },
            },
            {
              id: "twin-localities-selected",
              type: "line",
              source: "twin-localities",
              filter: ["==", ["get", "id"], -1],
              paint: { "line-color": palette.selectedOutline, "line-width": 2.6 },
            },
            {
              id: "twin-district-line",
              type: "line",
              source: "twin-district",
              paint: { "line-color": palette.districtOutline, "line-width": 2.2 },
            },
            {
              id: "twin-rivers-line",
              type: "line",
              source: "twin-rivers",
              paint: {
                "line-color": [
                  "match",
                  ["get", "river_system"],
                  "Wardha",
                  palette.wardha,
                  "Wainganga",
                  palette.wainganga,
                  "Pranhita",
                  palette.pranhita,
                  palette.unclassifiedRiver,
                ],
                "line-width": ["case", ["==", ["get", "river_role"], "mainstem"], 2.3, 1.0],
              },
            },
            {
              id: "twin-stations-circle",
              type: "circle",
              source: "twin-stations",
              paint: {
                "circle-radius": 5,
                "circle-color": palette.stationFill,
                "circle-stroke-color": palette.stationStroke,
                "circle-stroke-width": 1.5,
              },
            },
            {
              id: "ops-closures-line",
              type: "line",
              source: "ops-closures",
              paint: {
                "line-color": ["case", ["==", ["get", "is_verified"], true], "#EF4444", "#F59E0B"],
                "line-width": 3.5,
                "line-dasharray": [2, 1.5],
              },
            },
            {
              id: "ops-closures-circle",
              type: "circle",
              source: "ops-closures",
              filter: ["==", ["geometry-type"], "Point"],
              paint: {
                "circle-radius": 6,
                "circle-color": ["case", ["==", ["get", "is_verified"], true], "#EF4444", "#F59E0B"],
                "circle-stroke-color": "#FFFFFF",
                "circle-stroke-width": 1.5,
              },
            },
            {
              id: "ops-shelters-circle",
              type: "circle",
              source: "ops-shelters",
              paint: {
                "circle-radius": 6,
                "circle-color": ["case", ["==", ["get", "is_verified"], true], "#10B981", "#F59E0B"],
                "circle-stroke-color": "#FFFFFF",
                "circle-stroke-width": 1.5,
              },
            },
            {
              id: "ops-resources-circle",
              type: "circle",
              source: "ops-resources",
              paint: {
                "circle-radius": 5.5,
                "circle-color": "#06B6D4",
                "circle-stroke-color": "#FFFFFF",
                "circle-stroke-width": 1.5,
              },
            },
            {
              id: "ops-incidents-circle",
              type: "circle",
              source: "ops-incidents",
              paint: {
                "circle-radius": 6.5,
                "circle-color": ["case", ["==", ["get", "is_verified"], true], "#DC2626", "#F59E0B"],
                "circle-stroke-color": "#FFFFFF",
                "circle-stroke-width": 1.75,
              },
            },
          ],
        },
      });

      map.addControl(new NavigationControl({ showCompass: false }), "top-right");
      if (typeof ScaleControl === "function") {
        map.addControl(new ScaleControl({ unit: "metric" }), "bottom-right");
      }

      map.on("load", () => setMapReady(true));
      map.on("click", "twin-localities-fill", (e: MapLayerMouseEvent) => {
        const feat = e.features?.[0];
        const rawId = feat?.properties?.id;
        if (rawId !== undefined) {
          onSelectRef.current(Number(rawId));
        }
      });
      map.on("click", "ops-incidents-circle", (e: MapLayerMouseEvent) => {
        const p = e.features?.[0]?.properties;
        if (p && onSelectOpsRef.current) {
          onSelectOpsRef.current({
            kind: "incident",
            id: String(p.id),
            title: String(p.title ?? "Incident"),
            subtitle: `${String(p.severity)} · ${String(p.status)}`,
            verified: Boolean(p.is_verified),
          });
        }
      });
      map.on("click", "ops-shelters-circle", (e: MapLayerMouseEvent) => {
        const p = e.features?.[0]?.properties;
        if (p && onSelectOpsRef.current) {
          onSelectOpsRef.current({
            kind: "shelter",
            id: String(p.id),
            title: String(p.name ?? "Shelter"),
            subtitle: `Occ ${String(p.current_occupancy)}/${String(p.capacity)} · ${String(p.operational_status)}`,
            verified: Boolean(p.is_verified),
          });
        }
      });
      map.on("click", "ops-resources-circle", (e: MapLayerMouseEvent) => {
        const p = e.features?.[0]?.properties;
        if (p && onSelectOpsRef.current) {
          onSelectOpsRef.current({
            kind: "resource",
            id: String(p.id),
            title: String(p.name ?? "Resource"),
            subtitle: `${String(p.category)} · ${String(p.availability_status)}`,
            verified: true,
          });
        }
      });
      map.on("click", "ops-closures-circle", (e: MapLayerMouseEvent) => {
        const p = e.features?.[0]?.properties;
        if (p && onSelectOpsRef.current) {
          onSelectOpsRef.current({
            kind: "road_closure",
            id: String(p.id),
            title: String(p.road_identifier ?? "Road Closure"),
            subtitle: `${String(p.status)} · ${String(p.reason)}`,
            verified: Boolean(p.is_verified),
          });
        }
      });
      map.on("mousemove", "twin-localities-fill", (e: MapLayerMouseEvent) => {
        map.getCanvas().style.cursor = "pointer";
        const props = e.features?.[0]?.properties;
        if (props) {
          setHoverInfo({
            name: String(props.name ?? "Unknown"),
            handMean:
              props.hand_mean_m !== null && props.hand_mean_m !== undefined
                ? Number(props.hand_mean_m)
                : null,
            riskScore:
              props.risk_score !== null && props.risk_score !== undefined
                ? Number(props.risk_score)
                : null,
          });
        }
      });
      map.on("mouseleave", "twin-localities-fill", () => {
        map.getCanvas().style.cursor = "";
        setHoverInfo(null);
      });

      mapRef.current = map;
      return () => {
        map.remove();
        mapRef.current = null;
      };
    } catch {
      setWebglUnsupported(true);
      return undefined;
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    (map.getSource("twin-district") as GeoJSONSource | undefined)?.setData(districtGeoJson);
    (map.getSource("twin-localities") as GeoJSONSource | undefined)?.setData(overlayGeoJson);
    (map.getSource("twin-rivers") as GeoJSONSource | undefined)?.setData(riversGeoJson);
    (map.getSource("twin-stations") as GeoJSONSource | undefined)?.setData(stationsGeoJson);
    (map.getSource("ops-incidents") as GeoJSONSource | undefined)?.setData(incidentsGeoJson);
    (map.getSource("ops-shelters") as GeoJSONSource | undefined)?.setData(sheltersGeoJson);
    (map.getSource("ops-resources") as GeoJSONSource | undefined)?.setData(resourcesGeoJson);
    (map.getSource("ops-closures") as GeoJSONSource | undefined)?.setData(closuresGeoJson);
  }, [
    mapReady,
    districtGeoJson,
    overlayGeoJson,
    riversGeoJson,
    stationsGeoJson,
    incidentsGeoJson,
    sheltersGeoJson,
    resourcesGeoJson,
    closuresGeoJson,
  ]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    map.setPaintProperty("twin-bg", "background-color", palette.bg);
    map.setPaintProperty(
      "twin-localities-fill",
      "fill-color",
      buildLocalityFillExpression(colorMode, palette.localityFill)
    );
    map.setPaintProperty("twin-localities-outline", "line-color", palette.localityOutline);
    map.setPaintProperty("twin-district-line", "line-color", palette.districtOutline);
    map.setFilter("twin-localities-selected", [
      "==",
      ["get", "id"],
      selectedLocalityId ?? -1,
    ]);

    const showLocalities =
      (visibleLayers.locality_polygons ?? true) || (visibleLayers.terrain_hand ?? true);
    map.setLayoutProperty("twin-localities-fill", "visibility", showLocalities ? "visible" : "none");
    map.setLayoutProperty(
      "twin-localities-outline",
      "visibility",
      visibleLayers.locality_polygons ?? true ? "visible" : "none"
    );
    map.setLayoutProperty(
      "twin-district-line",
      "visibility",
      visibleLayers.district_boundary ?? true ? "visible" : "none"
    );
    map.setLayoutProperty(
      "twin-rivers-line",
      "visibility",
      visibleLayers.river_networks ?? true ? "visible" : "none"
    );
    map.setLayoutProperty(
      "twin-stations-circle",
      "visibility",
      visibleLayers.monitoring_stations ?? true ? "visible" : "none"
    );
    map.setLayoutProperty(
      "ops-incidents-circle",
      "visibility",
      visibleLayers.ops_incidents ?? true ? "visible" : "none"
    );
    map.setLayoutProperty(
      "ops-shelters-circle",
      "visibility",
      visibleLayers.ops_shelters ?? true ? "visible" : "none"
    );
    map.setLayoutProperty(
      "ops-resources-circle",
      "visibility",
      visibleLayers.ops_resources ?? true ? "visible" : "none"
    );
    map.setLayoutProperty(
      "ops-closures-line",
      "visibility",
      visibleLayers.ops_closures ?? true ? "visible" : "none"
    );
    map.setLayoutProperty(
      "ops-closures-circle",
      "visibility",
      visibleLayers.ops_closures ?? true ? "visible" : "none"
    );
  }, [mapReady, palette, colorMode, visibleLayers, selectedLocalityId]);

  const handleFitBounds = useCallback(() => {
    const reducedMotion =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reducedMotion) {
      mapRef.current?.jumpTo({ center: DEFAULT_CENTER, zoom: DEFAULT_ZOOM });
    } else {
      mapRef.current?.flyTo({ center: DEFAULT_CENTER, zoom: DEFAULT_ZOOM, duration: 500 });
    }
  }, []);

  if (webglUnsupported) {
    return (
      <div className="flex h-[380px] flex-col items-center justify-center rounded-[6px] border border-line bg-surface-muted p-6 text-center sm:h-[480px] lg:h-[560px]">
        <p className="text-sm font-medium text-ink">
          Interactive WebGL Map Unavailable in Headless Environment
        </p>
        <p className="mt-1 max-w-md text-xs text-ink-muted">
          Loaded {overlay?.features.length ?? 0} Chandrapur localities,{" "}
          {rivers?.features.length ?? 0} HydroRIVERS segments, and{" "}
          {stations?.features.length ?? 0} stations. Use the locality search list to inspect
          dossiers.
        </p>
      </div>
    );
  }

  return (
    <div className="relative h-[380px] w-full overflow-hidden rounded-[6px] border border-line bg-surface-muted sm:h-[480px] lg:h-[560px]">
      <div ref={containerRef} className="h-full w-full" />

      <div className="pointer-events-none absolute left-3 top-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={handleFitBounds}
          className="pointer-events-auto inline-flex items-center gap-1.5 rounded-[4px] border border-line bg-surface/95 px-2.5 py-1.5 text-[11px] font-medium text-ink shadow-sm backdrop-blur-sm hover:border-line-strong"
        >
          <ResetViewIcon className="h-3.5 w-3.5" />
          Fit Chandrapur
        </button>

        {hoverInfo && (
          <div className="rounded-[4px] border border-line bg-surface/95 px-2.5 py-1 text-[11px] text-ink shadow-sm backdrop-blur-sm">
            <span className="font-semibold">{hoverInfo.name}</span>
            {hoverInfo.handMean !== null && (
              <span className="ml-2 font-mono text-ink-muted tabular-nums">
                HAND {hoverInfo.handMean.toFixed(1)}m
              </span>
            )}
            {hoverInfo.riskScore !== null && (
              <span className="ml-2 font-mono text-ink-muted tabular-nums">
                Risk {hoverInfo.riskScore.toFixed(2)}
              </span>
            )}
          </div>
        )}
      </div>

      {/* Bottom-left Dynamic Evidence Legend */}
      <div className="absolute bottom-3 left-3 rounded-[4px] border border-line bg-surface/95 px-3 py-2 text-[11px] shadow-sm backdrop-blur-sm">
        <p className="font-mono text-[10px] font-semibold uppercase tracking-wider text-ink-muted">
          {colorMode === "hand"
            ? "Rust D8 HAND Relief (Terrain Only)"
            : colorMode === "risk"
              ? "ML Event Impact Risk"
              : "LGD Identity Audit"}
        </p>
        <div className="mt-1.5 flex flex-wrap items-center gap-2.5 text-[10px] text-ink">
          {colorMode === "hand" ? (
            <>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#DC2626]" /> &lt;2m
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#D97706]" /> 2–5m
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#0284C7]" /> 5–12m
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#475569]" /> &gt;12m
              </span>
            </>
          ) : colorMode === "risk" ? (
            <>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#B91C1C]" /> Critical
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#D97706]" /> High
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#0284C7]" /> Moderate
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#15803D]" /> Low
              </span>
            </>
          ) : (
            <>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#0D9488]" /> LGD Confirmed
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="h-2.5 w-2.5 rounded-[2px] bg-[#D97706]" /> Unverified Identity
              </span>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
