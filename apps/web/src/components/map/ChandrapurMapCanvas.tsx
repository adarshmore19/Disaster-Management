"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Map as MapLibreMap,
  NavigationControl,
  ScaleControl,
  setWorkerUrl,
  type FilterSpecification,
  type GeoJSONSource,
  type MapLayerMouseEvent,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { CrosshairIcon, ResetViewIcon } from "@/components/Icons";
import { useTheme } from "@/components/ThemeProvider";
import { getMapPalette } from "@/components/map/map-palette";
import type {
  GeoJsonFeatureCollectionResponse,
  LocalitySummaryProperties,
  RiverSegmentProperties,
  StationProperties,
} from "@/types/api";

export interface MapLayerVisibility {
  osmBasemap: boolean;
  district: boolean;
  localities: boolean;
  unassignedHighlight: boolean;
  riversAttributed: boolean;
  riversUnclassified: boolean;
  stations: boolean;
}

export interface LocalityFocusTarget {
  id: number;
  lat: number;
  lon: number;
}

type MapGeoJsonInput = Parameters<GeoJSONSource["setData"]>[0];

interface ChandrapurMapCanvasProps {
  districts: GeoJsonFeatureCollectionResponse | null;
  localities: GeoJsonFeatureCollectionResponse<LocalitySummaryProperties> | null;
  rivers: GeoJsonFeatureCollectionResponse<RiverSegmentProperties> | null;
  stations: GeoJsonFeatureCollectionResponse<StationProperties> | null;
  visibility: MapLayerVisibility;
  selectedLocalityId: number | null;
  focusTarget?: LocalityFocusTarget | null;
  onSelectLocality: (localityId: number) => void;
  onSelectStation?: (stationCode: string) => void;
}

interface HoverReadout {
  lat: number;
  lon: number;
  localityName: string | null;
  subDistrict: string | null;
}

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

function toMapGeoJson<TProps>(
  fc: GeoJsonFeatureCollectionResponse<TProps> | null
): MapGeoJsonInput {
  if (!fc) return emptyFc();
  return {
    type: "FeatureCollection",
    features: fc.features.map((feature) => ({
      type: "Feature",
      id: feature.id,
      geometry: feature.geometry as MapGeoJsonInput extends { features: Array<{ geometry: infer G }> }
        ? G
        : never,
      properties: feature.properties as Record<string, unknown>,
    })),
  } as MapGeoJsonInput;
}

function buildVerifiedStationsFc(
  stations: GeoJsonFeatureCollectionResponse<StationProperties> | null
): MapGeoJsonInput {
  if (!stations) return emptyFc();
  return toMapGeoJson({
    ...stations,
    features: stations.features.filter(
      (f) => f.geometry !== null && f.properties.verification_status === "verified_cwc"
    ),
  });
}

function prefersReducedMotion(): boolean {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
    return false;
  }
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function ChandrapurMapCanvas({
  districts,
  localities,
  rivers,
  stations,
  visibility,
  selectedLocalityId,
  focusTarget,
  onSelectLocality,
  onSelectStation,
}: ChandrapurMapCanvasProps) {
  const { resolvedTheme } = useTheme();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const onSelectRef = useRef(onSelectLocality);
  onSelectRef.current = onSelectLocality;
  const onSelectStationRef = useRef(onSelectStation);
  onSelectStationRef.current = onSelectStation;

  const hoverRafRef = useRef<number | null>(null);
  const lastHoverKeyRef = useRef<string>("");

  const [mapReady, setMapReady] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);
  const [hoverReadout, setHoverReadout] = useState<HoverReadout | null>(null);

  const verifiedStationsFc = useMemo(() => buildVerifiedStationsFc(stations), [stations]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || mapRef.current) return;

    const palette = getMapPalette(resolvedTheme);
    let map: MapLibreMap;
    try {
      ensureMapLibreWorker();
      map = new MapLibreMap({
        container,
        center: DEFAULT_CENTER,
        zoom: DEFAULT_ZOOM,
        attributionControl: { compact: true },
        style: {
          version: 8,
          sources: {
            "osm-tiles": {
              type: "raster",
              tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
              tileSize: 256,
              attribution: "&copy; OpenStreetMap contributors",
            },
            "chandrapur-localities": {
              type: "geojson",
              data: emptyFc(),
            },
            "chandrapur-district": {
              type: "geojson",
              data: emptyFc(),
            },
            "chandrapur-rivers": {
              type: "geojson",
              data: emptyFc(),
            },
            "chandrapur-stations": {
              type: "geojson",
              data: emptyFc(),
            },
          },
          layers: [
            {
              id: "background-neutral",
              type: "background",
              paint: { "background-color": palette.bg },
            },
            {
              id: "osm-basemap",
              type: "raster",
              source: "osm-tiles",
              layout: { visibility: visibility.osmBasemap ? "visible" : "none" },
              paint: { "raster-opacity": palette.osmOpacity },
            },
            {
              id: "localities-fill",
              type: "fill",
              source: "chandrapur-localities",
              layout: { visibility: visibility.localities ? "visible" : "none" },
              paint: {
                "fill-color": palette.localityFill,
                "fill-opacity": 0.42,
              },
            },
            {
              id: "localities-selected-fill",
              type: "fill",
              source: "chandrapur-localities",
              filter: ["==", ["get", "id"], -1],
              layout: { visibility: visibility.localities ? "visible" : "none" },
              paint: {
                "fill-color": palette.selectedFill,
                "fill-opacity": 0.3,
              },
            },
            {
              id: "localities-outline",
              type: "line",
              source: "chandrapur-localities",
              layout: { visibility: visibility.localities ? "visible" : "none" },
              paint: {
                "line-color": palette.localityOutline,
                "line-width": 0.7,
              },
            },
            {
              id: "localities-unassigned-fill",
              type: "fill",
              source: "chandrapur-localities",
              filter: ["==", ["get", "locality_type"], "unassigned_polygon"],
              layout: {
                visibility:
                  visibility.localities && visibility.unassignedHighlight ? "visible" : "none",
              },
              paint: {
                "fill-color": palette.unassignedFill,
                "fill-opacity": 0.24,
              },
            },
            {
              id: "localities-selected-outline",
              type: "line",
              source: "chandrapur-localities",
              filter: ["==", ["get", "id"], -1],
              layout: { visibility: visibility.localities ? "visible" : "none" },
              paint: {
                "line-color": palette.selectedOutline,
                "line-width": 2.5,
              },
            },
            {
              id: "district-outline",
              type: "line",
              source: "chandrapur-district",
              layout: { visibility: visibility.district ? "visible" : "none" },
              paint: {
                "line-color": palette.districtOutline,
                "line-width": 2.2,
              },
            },
            {
              id: "rivers-attributed-line",
              type: "line",
              source: "chandrapur-rivers",
              filter: ["!=", ["coalesce", ["get", "river_system"], ""], ""],
              layout: { visibility: visibility.riversAttributed ? "visible" : "none" },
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
                  palette.wardha,
                ],
                "line-width": [
                  "case",
                  ["==", ["get", "river_role"], "mainstem"],
                  3.2,
                  [
                    "interpolate",
                    ["linear"],
                    ["coalesce", ["get", "river_order"], 1],
                    1,
                    0.8,
                    4,
                    1.4,
                    7,
                    2.2,
                  ],
                ],
              },
            },
            {
              id: "rivers-unclassified-line",
              type: "line",
              source: "chandrapur-rivers",
              filter: ["==", ["coalesce", ["get", "river_system"], ""], ""],
              layout: { visibility: visibility.riversUnclassified ? "visible" : "none" },
              paint: {
                "line-color": palette.unclassifiedRiver,
                "line-dasharray": [2, 2],
                "line-width": 1.1,
              },
            },
            {
              id: "stations-circle",
              type: "circle",
              source: "chandrapur-stations",
              layout: { visibility: visibility.stations ? "visible" : "none" },
              paint: {
                "circle-radius": 7,
                "circle-color": palette.stationFill,
                "circle-stroke-width": 2,
                "circle-stroke-color": palette.stationStroke,
              },
            },
          ],
        },
      });
    } catch (error) {
      setMapError(
        error instanceof Error
          ? `Interactive map unavailable (${error.message}). Table and inspector remain usable.`
          : "Interactive map unavailable in this browser. Table and inspector remain usable."
      );
      return;
    }

    mapRef.current = map;
    map.addControl(new NavigationControl(), "top-right");
    if (typeof ScaleControl === "function") {
      map.addControl(new ScaleControl({ unit: "metric" }), "bottom-right");
    }

    const canvas = map.getCanvas();
    if (canvas?.style) {
      canvas.style.cursor = "crosshair";
    }

    map.on("load", () => {
      setMapReady(true);
    });

    map.on("click", "localities-fill", (e: MapLayerMouseEvent) => {
      const feature = e.features?.[0];
      const rawId = feature?.properties?.id ?? feature?.id;
      const numericId = Number(rawId);
      if (Number.isFinite(numericId)) {
        onSelectRef.current(numericId);
      }
    });

    map.on("click", "stations-circle", (e: MapLayerMouseEvent) => {
      const stationCode = e.features?.[0]?.properties?.station_code;
      if (typeof stationCode === "string" && onSelectStationRef.current) {
        onSelectStationRef.current(stationCode);
      }
    });

    map.on("mousemove", (e: MapLayerMouseEvent) => {
      const lngLat = e.lngLat;
      if (!lngLat) return;
      const point = e.point;
      if (hoverRafRef.current !== null && typeof cancelAnimationFrame === "function") {
        cancelAnimationFrame(hoverRafRef.current);
      }
      const schedule =
        typeof requestAnimationFrame === "function"
          ? requestAnimationFrame
          : (cb: FrameRequestCallback) => {
              cb(0);
              return 0;
            };
      hoverRafRef.current = schedule(() => {
        let localityName: string | null = null;
        let subDistrict: string | null = null;
        let isInteractiveHit = false;
        if (typeof map.queryRenderedFeatures === "function" && point) {
          const stationHits = map.queryRenderedFeatures(point, { layers: ["stations-circle"] });
          if (stationHits && stationHits.length > 0) {
            isInteractiveHit = true;
            const stName = stationHits[0]?.properties?.name;
            if (typeof stName === "string") {
              localityName = `Gauge: ${stName}`;
            }
          } else {
            const hits = map.queryRenderedFeatures(point, { layers: ["localities-fill"] });
            const props = hits?.[0]?.properties;
            if (props && typeof props.name === "string") {
              isInteractiveHit = true;
              localityName = props.name;
              subDistrict =
                typeof props.sub_district_name === "string" ? props.sub_district_name : null;
            }
          }
        }
        if (canvas?.style) {
          canvas.style.cursor = isInteractiveHit ? "pointer" : "crosshair";
        }
        const key = `${lngLat.lat.toFixed(4)}|${lngLat.lng.toFixed(4)}|${localityName ?? ""}`;
        if (key !== lastHoverKeyRef.current) {
          lastHoverKeyRef.current = key;
          setHoverReadout({
            lat: lngLat.lat,
            lon: lngLat.lng,
            localityName,
            subDistrict,
          });
        }
      });
    });

    map.on("dragstart", () => {
      if (canvas?.style) canvas.style.cursor = "grabbing";
    });
    map.on("dragend", () => {
      if (canvas?.style) canvas.style.cursor = "crosshair";
    });
    map.on("mouseout", () => {
      if (hoverRafRef.current !== null && typeof cancelAnimationFrame === "function") {
        cancelAnimationFrame(hoverRafRef.current);
      }
      lastHoverKeyRef.current = "";
      setHoverReadout(null);
      if (canvas?.style) canvas.style.cursor = "crosshair";
    });

    map.on("error", (ev: { sourceId?: string; error?: { message?: string } }) => {
      if (ev.sourceId === "osm-tiles") return;
      if (ev.error?.message) {
        setMapError(ev.error.message);
      }
    });

    return () => {
      if (hoverRafRef.current !== null && typeof cancelAnimationFrame === "function") {
        cancelAnimationFrame(hoverRafRef.current);
      }
      map.remove();
      mapRef.current = null;
      setMapReady(false);
    };
    // Initialize MapLibre instance once; theme, data, and visibility sync via dedicated effects.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || typeof map.setPaintProperty !== "function") return;
    const p = getMapPalette(resolvedTheme);

    const setPaint = (
      layerId: string,
      prop: Parameters<MapLibreMap["setPaintProperty"]>[1],
      val: Parameters<MapLibreMap["setPaintProperty"]>[2]
    ) => {
      if (map.getLayer(layerId)) {
        map.setPaintProperty(layerId, prop, val);
      }
    };

    setPaint("background-neutral", "background-color", p.bg);
    setPaint("osm-basemap", "raster-opacity", p.osmOpacity);
    setPaint("localities-fill", "fill-color", p.localityFill);
    setPaint("localities-outline", "line-color", p.localityOutline);
    setPaint("localities-selected-fill", "fill-color", p.selectedFill);
    setPaint("localities-selected-outline", "line-color", p.selectedOutline);
    setPaint("localities-unassigned-fill", "fill-color", p.unassignedFill);
    setPaint("district-outline", "line-color", p.districtOutline);
    setPaint("rivers-attributed-line", "line-color", [
      "match",
      ["get", "river_system"],
      "Wardha",
      p.wardha,
      "Wainganga",
      p.wainganga,
      "Pranhita",
      p.pranhita,
      p.wardha,
    ]);
    setPaint("rivers-unclassified-line", "line-color", p.unclassifiedRiver);
    setPaint("stations-circle", "circle-color", p.stationFill);
    setPaint("stations-circle", "circle-stroke-color", p.stationStroke);
  }, [mapReady, resolvedTheme]);

  // Per-source GeoJSON updates avoid re-serializing unrelated layers
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !districts) return;
    const distSource = map.getSource("chandrapur-district") as GeoJSONSource | undefined;
    distSource?.setData(toMapGeoJson(districts));
  }, [mapReady, districts]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !localities) return;
    const locSource = map.getSource("chandrapur-localities") as GeoJSONSource | undefined;
    locSource?.setData(toMapGeoJson(localities));
  }, [mapReady, localities]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !rivers) return;
    const riverSource = map.getSource("chandrapur-rivers") as GeoJSONSource | undefined;
    riverSource?.setData(toMapGeoJson(rivers));
  }, [mapReady, rivers]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const stationSource = map.getSource("chandrapur-stations") as GeoJSONSource | undefined;
    stationSource?.setData(verifiedStationsFc);
  }, [mapReady, verifiedStationsFc]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    const setVis = (layerId: string, visible: boolean) => {
      if (map.getLayer(layerId)) {
        map.setLayoutProperty(layerId, "visibility", visible ? "visible" : "none");
      }
    };

    setVis("osm-basemap", visibility.osmBasemap);
    setVis("district-outline", visibility.district);
    setVis("localities-fill", visibility.localities);
    setVis(
      "localities-unassigned-fill",
      visibility.localities && visibility.unassignedHighlight
    );
    setVis("localities-selected-fill", visibility.localities);
    setVis("localities-outline", visibility.localities);
    setVis("localities-selected-outline", visibility.localities);
    setVis("rivers-attributed-line", visibility.riversAttributed);
    setVis("rivers-unclassified-line", visibility.riversUnclassified);
    setVis("stations-circle", visibility.stations);
  }, [mapReady, visibility]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const filterExpr: FilterSpecification = [
      "==",
      ["get", "id"],
      selectedLocalityId ?? -1,
    ];
    if (map.getLayer("localities-selected-fill")) {
      map.setFilter("localities-selected-fill", filterExpr);
    }
    if (map.getLayer("localities-selected-outline")) {
      map.setFilter("localities-selected-outline", filterExpr);
    }
  }, [mapReady, selectedLocalityId]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !focusTarget) return;
    const targetZoom = typeof map.getZoom === "function" ? Math.max(map.getZoom(), 11.2) : 11.2;
    if (prefersReducedMotion() && typeof map.jumpTo === "function") {
      map.jumpTo({ center: [focusTarget.lon, focusTarget.lat], zoom: targetZoom });
    } else if (typeof map.flyTo === "function") {
      map.flyTo({
        center: [focusTarget.lon, focusTarget.lat],
        zoom: targetZoom,
        duration: 600,
      });
    }
  }, [mapReady, focusTarget]);

  const handleResetView = useCallback(() => {
    const map = mapRef.current;
    if (!map) return;
    if (prefersReducedMotion() && typeof map.jumpTo === "function") {
      map.jumpTo({ center: DEFAULT_CENTER, zoom: DEFAULT_ZOOM });
    } else if (typeof map.flyTo === "function") {
      map.flyTo({ center: DEFAULT_CENTER, zoom: DEFAULT_ZOOM, duration: 500 });
    }
  }, []);

  if (mapError) {
    return (
      <div
        role="alert"
        className="flex h-[52dvh] min-h-[360px] items-center justify-center rounded-[6px] border border-warn-border bg-warn-bg p-6 text-center text-sm text-warn-fg lg:h-[calc(100dvh-220px)] lg:min-h-[520px]"
      >
        {mapError}
      </div>
    );
  }

  return (
    <div className="relative h-[52dvh] min-h-[360px] w-full overflow-hidden rounded-[6px] border border-line bg-surface-muted lg:h-[calc(100dvh-220px)] lg:min-h-[520px]">
      <div
        ref={containerRef}
        aria-label="Chandrapur GIS Operations Map"
        data-testid="chandrapur-map-canvas"
        className="h-full w-full"
      />

      <button
        type="button"
        onClick={handleResetView}
        aria-label="Reset District View"
        className="absolute left-2.5 top-2.5 z-10 inline-flex min-h-[36px] items-center gap-1.5 rounded-[4px] border border-line-strong bg-surface/95 px-2.5 py-1 font-mono text-[11px] font-medium text-ink shadow-sm backdrop-blur-sm transition-colors hover:bg-surface-hover"
      >
        <ResetViewIcon className="h-3.5 w-3.5 text-accent" />
        <span>Reset View</span>
      </button>

      {/* Visual mouse coordinate readout without aria-live to prevent screen-reader flood */}
      <div className="pointer-events-none absolute bottom-2.5 left-2.5 z-10 inline-flex max-w-[calc(100%-5rem)] items-center gap-2 rounded-[4px] border border-line-strong bg-surface/95 px-2.5 py-1 font-mono text-[11px] tabular-nums text-ink shadow-sm backdrop-blur-sm">
        <CrosshairIcon className="h-3.5 w-3.5 shrink-0 text-accent" />
        {hoverReadout ? (
          <span className="truncate">
            {hoverReadout.lat.toFixed(4)}°N, {hoverReadout.lon.toFixed(4)}°E
            {hoverReadout.localityName
              ? ` · ${hoverReadout.localityName}${
                  hoverReadout.subDistrict ? ` (${hoverReadout.subDistrict})` : ""
                }`
              : ""}
          </span>
        ) : (
          <span>
            EPSG:4326 <span className="hidden sm:inline">· Crosshair active · Click polygon</span>
          </span>
        )}
      </div>
    </div>
  );
}
