export interface BrandPillar {
  readonly key: "predict" | "visualize" | "coordinate" | "respond";
  readonly label: string;
  readonly href: string;
  readonly hex: string;
  readonly description: string;
}

export const BRAND_CONFIG = {
  platformName: "SentinelAI",
  tagline: "AI-Powered National Disaster Intelligence Platform",
  deploymentName: "National Disaster Intelligence Platform",
  regionLabel: "India · Multi-Hazard National Network (Chandrapur Pilot)",
  storageCrs: "EPSG:32644",
  outputCrs: "EPSG:4326",
  emergencyNumber: "112",
  activePhaseTag: "NATIONAL + PILOT",
  roadmapSummary: "Active: India Multi-Hazard Intelligence, Digital Twin & Public Operations",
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
      href: "/national/hazards",
      hex: "#FF5722",
      description:
        "10 multi-hazard ML readiness pipelines across India — strict temporal leakage guards & uncertainty honesty.",
    },
    {
      key: "visualize",
      label: "VISUALIZE",
      href: "/national/map",
      hex: "#00B4D8",
      description:
        "India GIS layers (36 States/UTs, 736 Districts, Natural Earth rivers/roads/rail) & Chandrapur HAND digital twin.",
    },
    {
      key: "coordinate",
      label: "COORDINATE",
      href: "/operations",
      hex: "#0B192C",
      description:
        "Public read-only operations overview, citizen report queue, verified shelters & immutable audit ledger.",
    },
    {
      key: "respond",
      label: "RESPOND",
      href: "/incidents",
      hex: "#FFA000",
      description:
        "Human-approved responder dispatch, verified road closures, and operational coordination.",
    },
  ] satisfies readonly BrandPillar[],
} as const;

export type BrandConfig = typeof BRAND_CONFIG;
