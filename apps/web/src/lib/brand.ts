export interface BrandPillar {
  readonly key: "predict" | "visualize" | "coordinate" | "respond";
  readonly label: string;
  readonly href: string;
  readonly hex: string;
  readonly description: string;
}

export const BRAND_CONFIG = {
  platformName: "SentinelAI",
  tagline: "AI-Powered Disaster Management Platform",
  deploymentName: "Chandrapur Flood Action Console",
  regionLabel: "Chandrapur District · Godavari Basin",
  storageCrs: "EPSG:32644",
  outputCrs: "EPSG:4326",
  emergencyNumber: "112",
  activePhaseTag: "PHASE A–D",
  roadmapSummary: "Active: AI Triage, Digital Twin & Human-Supervised Response Coordination",
  colors: {
    navy: "#0B192C",
    white: "#FFFFFF",
    orange: "#FF5722",
    amber: "#FFA000",
    cyan: "#00B4D8",
  },
  pillars: [
    {
      key: "predict",
      label: "PREDICT",
      href: "/predictions",
      hex: "#FF5722",
      description:
        "Event-specific locality impact modeling, temporal leakage guards, and uncertainty reporting.",
    },
    {
      key: "visualize",
      label: "VISUALIZE",
      href: "/digital-twin",
      hex: "#00B4D8",
      description:
        "Chandrapur MapLibre GIS layers, HydroRIVERS DAG topology, and 12-layer Rust HAND digital twin.",
    },
    {
      key: "coordinate",
      label: "COORDINATE",
      href: "/operations",
      hex: "#0B192C",
      description:
        "RBAC incident triage, verified shelter occupancy, resource locks, and immutable audit ledger.",
    },
    {
      key: "respond",
      label: "RESPOND",
      href: "/assignments",
      hex: "#FFA000",
      description:
        "Human-approved responder dispatch, verified road closures, and operational field tracking.",
    },
  ] satisfies readonly BrandPillar[],
} as const;

export type BrandConfig = typeof BRAND_CONFIG;
