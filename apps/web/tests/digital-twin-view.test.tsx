import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ThemeProvider } from "@/components/ThemeProvider";
import { DigitalTwinConsoleView } from "@/features/digital-twin/DigitalTwinConsoleView";

describe("DigitalTwinConsoleView", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders 12-layer evidence manifest, HAND metrics dossier, and honest hydraulic blockers", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/digital-twin/state")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              district_name: "Chandrapur",
              storage_crs: "EPSG:32644",
              output_crs: "EPSG:4326",
              selected_event_id: null,
              selected_event_name: null,
              layers: [
                {
                  layer_id: "terrain_hand",
                  title: "Rust D8 HAND Drainage Susceptibility",
                  category: "terrain",
                  evidence_type: "terrain_susceptibility",
                  status: "available",
                  record_count: 1886,
                  source_dataset: "Copernicus DEM + sentinelai_hand_kernel",
                  freshness_timestamp: null,
                  endpoint: "/api/v1/digital-twin/localities/overlay",
                  notes: "Static terrain metric ONLY, not event flood prediction.",
                },
                {
                  layer_id: "critical_infrastructure",
                  title: "Critical Infrastructure & Shelters",
                  category: "infrastructure",
                  evidence_type: "exposure_infrastructure",
                  status: "unavailable",
                  record_count: 0,
                  source_dataset: "Pending",
                  freshness_timestamp: null,
                  endpoint: null,
                  notes: "Unavailable: no verified shelter/road datasets ingested.",
                },
              ],
              hydraulic_readiness: {
                engine_planned: "lisflood_fp_or_hec_ras_coupled",
                status: "blocked_missing_hydraulic_inputs",
                can_run_physical_simulation: false,
                missing_hydraulic_inputs: ["Surveyed channel bathymetry missing."],
                terrain_hand_ready: true,
                terrain_hand_engine: "rust_sentinelai_hand_kernel_d8",
                evidence_separation_notice:
                  "Rust D8 HAND is static terrain relief; hydraulic simulation requires bathymetry.",
              },
              recent_simulation_runs: [],
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/digital-twin/localities/overlay")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              type: "FeatureCollection",
              features: [
                {
                  type: "Feature",
                  id: 101,
                  geometry: {
                    type: "Polygon",
                    coordinates: [[[79.3, 19.9], [79.31, 19.9], [79.31, 19.91], [79.3, 19.9]]],
                  },
                  properties: {
                    id: 101,
                    name: "Bamni",
                    locality_type: "village",
                    taluka_name: "Ballarpur",
                    reconciliation_status: "confirmed_lgd",
                    is_identity_unverified: false,
                    area_sq_km: 4.5,
                    hand_mean_m: 1.85,
                    hand_le_2m_frac: 0.72,
                    elevation_mean_m: 178.4,
                    landcover_builtup_frac: 0.14,
                    risk_score: null,
                    risk_category: null,
                    confidence_tier: null,
                  },
                },
              ],
              pagination: { total: 1, limit: 2000, offset: 0 },
              metadata: {},
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/digital-twin/localities/101")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              locality_id: 101,
              name: "Bamni",
              locality_type: "village",
              taluka_name: "Ballarpur",
              reconciliation_status: "unverified",
              is_identity_unverified: true,
              lgd_code: null,
              area_sq_km: 4.5,
              centroid_lat: 19.9,
              centroid_lon: 79.3,
              terrain_metrics: { hand_mean_m: 1.85, hand_min_m: 0.2, hand_le_2m_frac: 0.72, elevation_mean_m: 178.4 },
              landcover_metrics: { builtup_frac: 0.14, cropland_frac: 0.65 },
              river_proximity: { dist_nearest_classified_river_m: 180.0 },
              ground_truth_label: null,
              event_prediction: null,
              evidence_separation_notes: ["HAND measures static relief above nearest river."],
            }),
            { status: 200 }
          )
        );
      }
      if (
        url.includes("/geography/") ||
        url.includes("/hydrometeorology/flood-events") ||
        url.includes("/geojson")
      ) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              type: "FeatureCollection",
              features: [],
              items: [],
              pagination: { total: 0, limit: 50, offset: 0 },
              metadata: {},
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(
      <ThemeProvider>
        <DigitalTwinConsoleView />
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Rust D8 HAND Drainage Susceptibility")).toBeInTheDocument();
    });
    expect(screen.getByText("Critical Infrastructure & Shelters")).toBeInTheDocument();
    expect(screen.getByText("blocked_missing_hydraulic_inputs")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Unverified Identity")).toBeInTheDocument();
    });
    expect(screen.getByText("1.85 m")).toBeInTheDocument();
  });
});
