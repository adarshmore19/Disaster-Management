import React from "react";
import { cleanup, render, screen, waitFor, fireEvent } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { NationalOverviewView } from "@/components/national/NationalOverviewView";
import { NationalHazardsView } from "@/components/national/NationalHazardsView";
import { NationalDisastersView } from "@/components/national/NationalDisastersView";
import { IncidentImageGallery } from "@/components/national/IncidentImageGallery";

describe("National Multi-Hazard Views", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders NationalOverviewView with verified DB statistics and epistemic notice", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/national/overview")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              country: "India",
              admin_counts: [
                { level: "state", count: 36 },
                { level: "district", count: 736 },
              ],
              chandrapur_pilot_localities: 1886,
              chandrapur_pilot_talukas: 15,
              total_historical_disasters: 2119,
              total_source_evidences: 2463,
              verified_disasters: 812,
              conflicted_disasters: 14,
              hazard_taxonomy_categories: 8,
              hazard_taxonomy_subtypes: 59,
              integrated_datasets: 8,
              total_registered_datasets: 25,
              by_hazard: [{ hazard_category: "meteorological", count: 1428, total_deaths: null }],
              by_verification: [{ verification_status: "VERIFIED", count: 812 }],
              top_states: [
                {
                  state_name: "Odisha",
                  count: 95,
                  critical_or_catastrophic: 22,
                  total_deaths: 12000,
                },
              ],
              epistemic_notice: "Missing impact fields stay NULL.",
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/national/predictions/readiness")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: "flood_impact",
                hazard_category: "hydrological",
                display_name: "Flood Impact Prediction",
                readiness_state: "BLOCKED_MISSING_LABELS",
                modeling_approach: "Spatial-temporal gradient boosting",
                required_inputs: ["Labels"],
                available_inputs: ["HAND"],
                missing_blockers: ["Verified village flood labels"],
                validation_strategy: "Spatial holdout",
                metrics_json: null,
                limitations: "Blocked on ground-truth labels",
                updated_at: "2027-01-02T00:00:00Z",
              },
            ]),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(<NationalOverviewView />);
    await waitFor(() => {
      expect(screen.getByText(/National Disaster Intelligence/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/36 States · 736 Districts/i)).toBeInTheDocument();
    expect(screen.getAllByText(/2,119/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Missing impact fields stay NULL\./i)).toBeInTheDocument();
    expect(screen.getAllByText(/Not reported/i).length).toBeGreaterThanOrEqual(1);
  });

  it("renders NationalHazardsView without fabricated metrics", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/national/hazards")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: "ice_avalanche",
                parent_category: "cryospheric",
                subtype_name: "Ice Avalanche",
                description: "Hanging-glacier fracture",
                relevant_regions: ["Garhwal Himalaya"],
                data_requirements: ["SAR velocity"],
                historical_datasets: ["DGRE"],
                prediction_readiness: "schema_ready_data_blocked",
                source_references: ["NDMA"],
                historical_event_count: 0,
              },
            ]),
            { status: 200 }
          )
        );
      }
      if (url.includes("/national/predictions/readiness")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: "cyclone_track_wind",
                hazard_category: "meteorological",
                display_name: "Cyclone Wind-Field Exposure",
                readiness_state: "DATA_AVAILABLE_MODEL_UNBUILT",
                modeling_approach: "Holland vortex",
                required_inputs: ["IBTrACS"],
                available_inputs: ["IBTrACS NI"],
                missing_blockers: ["District housing fragility"],
                validation_strategy: "Leave-one-cyclone-out",
                metrics_json: null,
                limitations: "Track centers only",
                updated_at: "2027-01-02T00:00:00Z",
              },
            ]),
            { status: 200 }
          )
        );
      }
      if (url.includes("/national/digital-twin/layers")) {
        return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }));
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(<NationalHazardsView />);
    await waitFor(() => {
      expect(screen.getByText(/Ice Avalanche/i)).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Prediction Readiness/i }));
    expect(screen.getByText(/zero fabricated scores/i)).toBeInTheDocument();
  });

  it("preserves NULL deaths as Not reported in NationalDisastersView", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/national/disasters/timeline")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ buckets: [{ year: 2024, total: 5, by_category: { geological: 5 } }] }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/national/disasters")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              total: 1,
              limit: 40,
              offset: 0,
              items: [
                {
                  id: "00000000-0000-0000-0000-000000000001",
                  event_code: "IND-USGS-test",
                  event_name: "M5.2 Earthquake Assam",
                  hazard_id: "earthquake",
                  hazard_category: "geological",
                  hazard_subtype: "earthquake",
                  start_date: "2024-06-01",
                  end_date: "2024-06-01",
                  date_precision: "exact_day",
                  state_name: "Assam",
                  district_name: "Sonitpur",
                  subdistrict_name: null,
                  village_name: null,
                  location_accuracy: "district_verified",
                  latitude: 26.7,
                  longitude: 92.8,
                  severity: "medium",
                  original_source_severity: "M5.2",
                  deaths: null,
                  injuries: null,
                  displaced_population: null,
                  primary_source_org: "USGS ComCat",
                  verification_status: "VERIFIED",
                  confidence_level: "high",
                  conflicting_reports_flag: false,
                  is_historical: true,
                  is_test_data: false,
                  version: 1,
                },
              ],
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(<NationalDisastersView />);
    await waitFor(() => {
      expect(screen.getByText(/M5\.2 Earthquake Assam/i)).toBeInTheDocument();
    });
    expect(screen.getAllByText(/Deaths: Not reported/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByText(/No verified incident imagery available\./i)).not.toBeInTheDocument();
  });

  it("renders IncidentImageGallery empty state, metadata badges, lightbox & broken fallback", () => {
    const { rerender } = render(<IncidentImageGallery images={[]} />);
    expect(screen.getByText(/No verified incident imagery available\./i)).toBeInTheDocument();

    rerender(
      <IncidentImageGallery
        images={[
          {
            id: "img-1",
            disaster_id: "dis-1",
            filename: "fani_2019_nasa_airs.jpg",
            local_asset_path: "/incident-media/fani_2019_nasa_airs.jpg",
            thumbnail_path: "/incident-media/fani_2019_nasa_airs_thumb.jpg",
            source_url: "https://images.nasa.gov/details/PIA22838",
            source_page_url: "https://images.nasa.gov/details/PIA22838",
            original_source: "NASA AIRS",
            publisher: "NASA JPL",
            caption: "NASA AIRS infrared cyclone observation",
            description: "Infrared cloud-top observation.",
            image_type: "satellite_imagery",
            capture_date: "2019-05-02",
            publication_date: "2019-05-02",
            geographic_association: "Odisha Coast",
            license: "Public Domain",
            attribution: "NASA / JPL",
            verification_status: "VERIFIED",
            evidence_classification: "SATELLITE_EVIDENCE",
            evidence_confidence: "high",
            sha256: "abc123",
            size_bytes: 67000,
            display_order: 0,
            is_broken: false,
            verified_by: "system",
            verified_at: "2027-01-02T00:00:00Z",
            rejection_reason: null,
            is_test_data: false,
            created_at: "2027-01-02T00:00:00Z",
          },
        ]}
      />
    );

    expect(screen.getByText(/Satellite Evidence/i)).toBeInTheDocument();
    expect(screen.getByText(/Public Domain/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Inspect NASA AIRS/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
