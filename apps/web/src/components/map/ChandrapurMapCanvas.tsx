"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  Map as MapLibreMap,
  NavigationControl,
  setWorkerUrl,
  type FilterSpecification,
  type GeoJSONSource,
  type MapLayerMouseEvent,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { CrosshairIcon } from "@/components/Icons";
import { type ResolvedTheme, useTheme } from "@/components/ThemeProvider";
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

type MapGeoJsonInput = Parameters<GeoJSONSource["setData"]>[0];

interface ChandrapurMapCanvasProps {
  districts: GeoJsonFeatureCollectionResponse | null;
  localities: GeoJsonFeatureCollectionResponse<LocalitySummaryProperties> | null;
  rivers: GeoJsonFeatureCollectionResponse<RiverSegmentProperties> | null;
  stations: GeoJsonFeatureCollectionResponse<StationProperties> | null;
  visibility: MapLayerVisibility;
  selectedLocalityId: number | null;
  onSelectLocality: (localityId: number) => void;
}

interface HoverReadout {
  lat: number;
  lon: number;
  localityName: string | null;
  subDistrict: string | null;
}

function getMapPalette(theme: ResolvedTheme) {
  if (theme === "dark") {
    return {
      bg: "#121619",
      localityFill: "#283038",
      localityOutline: "#4B5563",
      selectedFill: "#60A5FA",
      selectedOutline: "#93C5FD",
      unassignedFill: "#F59E0B",
      districtOutline: "#CBD5E1",
      wardha: "#60A5FA",
      wainganga: "#2DD4BF",
      pranhita: "#818CF8",
      unclassifiedRiver: "#94A3B8",
      stationFill: "#F87171",
      stationStroke: "#14171A",
      osmOpacity: 0.3,
    };
  }
  return {
    bg: "#EDE8DD",
    localityFill: "#D9D2C4",
    localityOutline: "#6B7280",
    selectedFill: "#1D4D8B",
    selectedOutline: "#1E3A5F",
    unassignedFill: "#D97706",
    districtOutline: "#1B1F23",
    wardha: "#1D4D8B",
    wainganga: "#0F766E",
    pranhita: "#4338CA",
    unclassifiedRiver: "#64748B",
    stationFill: "#B91C1C",
    stationStroke: "#FFFFFF",
    osmOpacity: 0.45,
  };
}

function emptyFc(): MapGeoJsonInput {
  return { type: "FeatureCollection", features: [] } as unknown as MapGeoJsonInput;
}

function buildVerifiedStationsFc(
  stations: GeoJsonFeatureCollectionResponse<StationProperties> | null
): MapGeoJsonInput {
  if (!stations) return emptyFc();
  return {
    type: "FeatureCollection",
    features: stations.features.filter(
      (f) => f.geometry !== null && f.properties.verification_status === "verified_cwc"
    ),
  } as unknown as MapGeoJsonInput;
}

export function ChandrapurMapCanvas({
  districts,
  localities,
  rivers,
  stations,
  visibility,
  selectedLocalityId,
  onSelectLocality,
}: ChandrapurMapCanvasProps) {
  const { resolvedTheme } = useTheme();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const onSelectRef = useRef(onSelectLocality);
  onSelectRef.current = onSelectLocality;

  const [mapReady, setMapReady] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);
  const [hoverReadout, setHoverReadout] = useState<HoverReadout | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || mapRef.current) return;

    const palette = getMapPalette(resolvedTheme);
    let map: MapLibreMap;
    try {
      setWorkerUrl("/maplibre-gl-worker.mjs");
      map = new MapLibreMap({
        container,
        center: [79.35, 20.0],
        zoom: 8.3,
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
                "fill-opacity": 0.45,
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
                "fill-opacity": 0.36,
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
                "fill-opacity": 0.28,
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
                "line-width": 2.4,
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
                "circle-radius": 6.5,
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

    // Context-aware cursor: precision crosshair on active GIS map canvas, pointer on polygons, grabbing on pan.
    const canvas = map.getCanvas();
    if (canvas?.style) {
      canvas.style.cursor = "crosshair";
    }

    map.on("load", () => {
      setMapReady(true);
    });

    map.on("click", "localities-fill", (e: MapLayerMouseEvent) => {
      const feature = e.features?.[0];
      const id = feature?.properties?.id;
      if (typeof id === "number") {
        onSelectRef.current(id);
      }
    });

    map.on("mousemove", (e: MapLayerMouseEvent) => {
      const lngLat = e.lngLat;
      if (!lngLat) return;
      let localityName: string | null = null;
      let subDistrict: string | null = null;
      if (typeof map.queryRenderedFeatures === "function" && e.point) {
        const hits = map.queryRenderedFeatures(e.point, { layers: ["localities-fill"] });
        const props = hits?.[0]?.properties;
        if (props && typeof props.name === "string") {
          localityName = props.name;
          subDistrict = typeof props.sub_district_name === "string" ? props.sub_district_name : null;
        }
      }
      if (canvas?.style) {
        canvas.style.cursor = localityName ? "pointer" : "crosshair";
      }
      setHoverReadout({
        lat: lngLat.lat,
        lon: lngLat.lng,
        localityName,
        subDistrict,
      });
    });

    map.on("dragstart", () => {
      if (canvas?.style) canvas.style.cursor = "grabbing";
    });
    map.on("dragend", () => {
      if (canvas?.style) canvas.style.cursor = "crosshair";
    });
    map.on("mouseout", () => {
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
      map.remove();
      mapRef.current = null;
      setMapReady(false);
    };
    // Only initialize MapLibre instance once; theme, data, and visibility sync via dedicated effects.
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

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    const locSource = map.getSource("chandrapur-localities") as GeoJSONSource | undefined;
    if (locSource && localities) {
      locSource.setData(localities as unknown as MapGeoJsonInput);
    }

    const distSource = map.getSource("chandrapur-district") as GeoJSONSource | undefined;
    if (distSource && districts) {
      distSource.setData(districts as unknown as MapGeoJsonInput);
    }

    const riverSource = map.getSource("chandrapur-rivers") as GeoJSONSource | undefined;
    if (riverSource && rivers) {
      riverSource.setData(rivers as unknown as MapGeoJsonInput);
    }

    const stationSource = map.getSource("chandrapur-stations") as GeoJSONSource | undefined;
    if (stationSource) {
      stationSource.setData(buildVerifiedStationsFc(stations));
    }
  }, [mapReady, districts, localities, rivers, stations]);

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

  if (mapError) {
    return (
      <div
        role="alert"
        className="flex h-[520px] items-center justify-center rounded border border-[var(--warn-border)] bg-[var(--warn-bg)] p-6 text-center text-sm text-[var(--warn-fg)]"
      >
        {mapError}
      </div>
    );
  }

  return (
    <div className="relative h-[420px] w-full overflow-hidden rounded border border-line bg-surface-muted sm:h-[540px]">
      <div
        ref={containerRef}
        aria-label="Chandrapur GIS Operations Map"
        data-testid="chandrapur-map-canvas"
        className="h-full w-full"
      />
      <div
        aria-live="polite"
        className="pointer-events-none absolute bottom-2.5 left-2.5 z-10 inline-flex max-w-[calc(100%-5rem)] items-center gap-2 rounded-[3px] border border-line-strong bg-surface/95 px-2.5 py-1 font-mono text-[11px] tabular-nums text-ink shadow-sm backdrop-blur-sm"
      >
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
