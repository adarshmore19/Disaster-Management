import type { ResolvedTheme } from "@/components/ThemeProvider";

export interface MapPalette {
  bg: string;
  localityFill: string;
  localityOutline: string;
  selectedFill: string;
  selectedOutline: string;
  unassignedFill: string;
  districtOutline: string;
  wardha: string;
  wainganga: string;
  pranhita: string;
  unclassifiedRiver: string;
  stationFill: string;
  stationStroke: string;
  osmOpacity: number;
}

export function getMapPalette(theme: ResolvedTheme): MapPalette {
  if (theme === "dark") {
    return {
      bg: "#090E12",
      localityFill: "#1A242C",
      localityOutline: "#3E505E",
      selectedFill: "#38BDF8",
      selectedOutline: "#7DD3FC",
      unassignedFill: "#F59E0B",
      districtOutline: "#E2E8F0",
      wardha: "#60A5FA",
      wainganga: "#2DD4BF",
      pranhita: "#818CF8",
      unclassifiedRiver: "#64748B",
      stationFill: "#10B981",
      stationStroke: "#0B1014",
      osmOpacity: 0.28,
    };
  }
  return {
    bg: "#EBE6DA",
    localityFill: "#D9D2C3",
    localityOutline: "#6E746C",
    selectedFill: "#0E4C63",
    selectedOutline: "#093647",
    unassignedFill: "#D97706",
    districtOutline: "#141A1F",
    wardha: "#1D4ED8",
    wainganga: "#0F766E",
    pranhita: "#4338CA",
    unclassifiedRiver: "#64748B",
    stationFill: "#047857",
    stationStroke: "#FFFFFF",
    osmOpacity: 0.42,
  };
}

