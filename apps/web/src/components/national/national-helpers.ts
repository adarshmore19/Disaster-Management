export function severityTone(
  severity: string
): "neutral" | "info" | "warning" | "critical" | "verified" {
  switch (severity.toLowerCase()) {
    case "catastrophic":
    case "critical":
      return "critical";
    case "high":
      return "warning";
    case "medium":
      return "info";
    default:
      return "neutral";
  }
}

export function verificationTone(
  status: string
): "neutral" | "info" | "warning" | "critical" | "verified" {
  switch (status.toUpperCase()) {
    case "VERIFIED":
    case "INTEGRATED":
    case "READY":
    case "PILOT_READY":
      return "verified";
    case "PARTIALLY_VERIFIED":
    case "ACQUIRED_METADATA":
    case "DATA_AVAILABLE_MODEL_UNBUILT":
      return "info";
    case "NEEDS_REVIEW":
    case "CONFLICTED":
    case "DISCOVERED_OPEN_PORTAL":
    case "BLOCKED_MISSING_LABELS":
    case "BLOCKED_MISSING_DATA":
      return "warning";
    case "REJECTED":
    case "CAPTCHA_BLOCKED":
    case "GATED_AUTH_REQUIRED":
    case "UNAVAILABLE_NOT_SIMULATED":
      return "critical";
    default:
      return "neutral";
  }
}

export const HAZARD_CATEGORY_LABELS: Record<string, string> = {
  hydrological: "Hydrological",
  geological: "Geological",
  cryospheric: "Cryospheric",
  meteorological: "Meteorological",
  wildfire: "Wildfire",
  agricultural_climatic: "Agricultural & Climatic",
  coastal_marine: "Coastal & Marine",
  other_hazards: "Other & Technological",
};

export const HAZARD_CATEGORY_COLORS = {
  hydrological: "#245C72",
  geological: "#B45309",
  cryospheric: "#0EA5E9",
  meteorological: "#4F46E5",
  wildfire: "#C2410C",
  agricultural_climatic: "#65A30D",
  coastal_marine: "#0F766E",
  other_hazards: "#6B7280",
} as const;

export function formatNullableCount(val: number | null | undefined, suffix = ""): string {
  if (val === null || val === undefined) return "Not reported";
  return `${val.toLocaleString()}${suffix}`;
}
