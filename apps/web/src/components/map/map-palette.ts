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
      bg: "#11130F",
      localityFill: "#1C1F19",
      localityOutline: "#4B5045",
      selectedFill: "#83B6C8",
      selectedOutline: "#A1C8D5",
      unassignedFill: "#F59E0B",
      districtOutline: "#ECEAE1",
      wardha: "#60A5FA",
      wainganga: "#2DD4BF",
      pranhita: "#818CF8",
      unclassifiedRiver: "#6F7368",
      stationFill: "#10B981",
      stationStroke: "#151713",
      osmOpacity: 0.28,
    };
  }
  return {
    bg: "#EAE4D8",
    localityFill: "#DDD5C5",
    localityOutline: "#8B8678",
    selectedFill: "#245C72",
    selectedOutline: "#19495D",
    unassignedFill: "#D97706",
    districtOutline: "#252820",
    wardha: "#1D4D8B",
    wainganga: "#0F766E",
    pranhita: "#4338CA",
    unclassifiedRiver: "#76756B",
    stationFill: "#047857",
    stationStroke: "#FFFCF5",
    osmOpacity: 0.4,
  };
}
