export const BRAND_CONFIG = {
  platformName: "SentinelAI",
  deploymentName: "Chandrapur Flood Action Console",
  regionLabel: "Chandrapur District · Godavari Basin",
  storageCrs: "EPSG:32644",
  outputCrs: "EPSG:4326",
  emergencyNumber: "112",
  activePhaseTag: "PHASE A–D",
  roadmapSummary: "Active: AI Triage, Digital Twin & Human-Supervised Response Coordination",
} as const;

export type BrandConfig = typeof BRAND_CONFIG;

