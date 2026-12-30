import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { GeographyWorkspace } from "@/components/map/GeographyWorkspace";

vi.mock("maplibre-gl", () => {
  class MockMap {
    addControl = vi.fn();
    on = vi.fn((event: string, cb: () => void) => {
      if (event === "load") {
        setTimeout(() => cb(), 0);
      }
    });
    remove = vi.fn();
    getSource = vi.fn(() => ({ setData: vi.fn() }));
    getLayer = vi.fn(() => ({ id: "layer" }));
    setLayoutProperty = vi.fn();
    setFilter = vi.fn();
    getZoom = vi.fn(() => 8.3);
    flyTo = vi.fn();
    jumpTo = vi.fn();
    getCanvas = vi.fn(() => ({ style: { cursor: "" } }));
  }
  return {
    Map: MockMap,
    NavigationControl: vi.fn(),
    ScaleControl: vi.fn(),
    setWorkerUrl: vi.fn(),
  };
});

function buildBamniDetail(id = 42, name = "Bamni") {
  return {
    id,
    district_id: 1,
    taluka_id: 2,
    name,
    locality_type: "village",
    census_2011_code: "541500",
    census_2001_code: "1645000",
    lgd_code: null,
    sub_district_name: "Ballarpur",
    source_record_id: `datameet-ch-feat-${id}`,
    reconciliation_status: "unreconciled_no_lgd",
    is_duplicate_name_in_taluka: false,
    is_geometry_repaired: false,
    geometry_repair_note: null,
    area_sq_km: 4.125,
    centroid_lat: 19.81,
    centroid_lon: 79.38,
    source: {
      id: "src-1",
      provider: "DataMeet Community",
      dataset_name: "Indian Village Boundaries",
      source_url: "https://example.org",
      downloaded_at: "2026-12-25T06:00:00Z",
      retrieval_method: "github_raw_https",
      license: "ODbL",
      source_crs: "EPSG:4326",
      target_crs: "EPSG:32644",
      dataset_version: "Census-2011",
      file_checksum: "sha256:abc",
      geographic_coverage: "Chandrapur",
      temporal_coverage: "2011",
      validation_status: "validated",
      record_count: 1886,
    },
    geometry: { type: "MultiPolygon", coordinates: [] },
    features: [
      {
        feature_name: "dem_valid_pixel_ratio",
        feature_value: 1.0,
        unit: "ratio",
        source_dataset: "Copernicus DEM",
        source_id: "src-dem",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "elevation_mean_m",
        feature_value: 174.5,
        unit: "m",
        source_dataset: "Copernicus DEM",
        source_id: "src-dem",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "elevation_min_m",
        feature_value: 170.0,
        unit: "m",
        source_dataset: "Copernicus DEM",
        source_id: "src-dem",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "elevation_max_m",
        feature_value: 181.0,
        unit: "m",
        source_dataset: "Copernicus DEM",
        source_id: "src-dem",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "elevation_range_m",
        feature_value: 11.0,
        unit: "m",
        source_dataset: "Copernicus DEM",
        source_id: "src-dem",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "slope_mean_deg",
        feature_value: 1.42,
        unit: "deg",
        source_dataset: "Copernicus DEM",
        source_id: "src-dem",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "low_elevation_fraction",
        feature_value: 1.0,
        unit: "ratio",
        source_dataset: "Copernicus DEM",
        source_id: "src-dem",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "dist_nearest_classified_river_m",
        feature_value: 620.0,
        unit: "m",
        source_dataset: "HydroRIVERS",
        source_id: "src-riv",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "dist_nearest_mainstem_river_m",
        feature_value: 620.0,
        unit: "m",
        source_dataset: "HydroRIVERS",
        source_id: "src-riv",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "worldcover_valid_pixel_ratio",
        feature_value: 1.0,
        unit: "ratio",
        source_dataset: "ESA WorldCover",
        source_id: "src-wc",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "landcover_cropland_frac",
        feature_value: 0.75,
        unit: "ratio",
        source_dataset: "ESA WorldCover",
        source_id: "src-wc",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
      {
        feature_name: "landcover_tree_cover_frac",
        feature_value: 0.25,
        unit: "ratio",
        source_dataset: "ESA WorldCover",
        source_id: "src-wc",
        processing_timestamp: "2026-12-25T07:30:00Z",
        processing_version: "phase1_2_v1",
        validity_status: "valid",
        metadata_json: {},
      },
    ],
    latest_reconciliation_decision: null,
  };
}

function mockGeographyApi(options?: { shouldFailAll?: boolean; failRastersOnly?: boolean }) {
  return vi.fn().mockImplementation((input: RequestInfo | URL, init?: RequestInit) => {
    if (options?.shouldFailAll) {
      return Promise.reject(new TypeError("network failure"));
    }
    const url = String(input);
    if (options?.failRastersOnly && url.includes("/geography/rasters")) {
      return Promise.resolve(new Response(JSON.stringify({ error: { message: "Rasters offline" } }), { status: 503 }));
    }
    if (url.includes("/geography/districts")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            type: "FeatureCollection",
            features: [
              {
                type: "Feature",
                id: 1,
                geometry: { type: "MultiPolygon", coordinates: [] },
                properties: { id: 1, name: "Chandrapur" },
              },
            ],
            pagination: { total: 1, limit: 10, offset: 0 },
            metadata: {},
          }),
          { status: 200 }
        )
      );
    }
    if (url.includes("/geography/localities/42")) {
      return Promise.resolve(new Response(JSON.stringify(buildBamniDetail(42, "Bamni")), { status: 200 }));
    }
    if (url.includes("/geography/localities")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            type: "FeatureCollection",
            features: [
              {
                type: "Feature",
                id: 42,
                geometry: { type: "MultiPolygon", coordinates: [] },
                properties: {
                  id: 42,
                  district_id: 1,
                  taluka_id: 2,
                  name: "Bamni",
                  locality_type: "village",
                  census_2011_code: "541500",
                  lgd_code: null,
                  sub_district_name: "Ballarpur",
                  reconciliation_status: "unreconciled_no_lgd",
                  is_duplicate_name_in_taluka: false,
                  is_geometry_repaired: false,
                  area_sq_km: 4.125,
                  centroid_lat: 19.81,
                  centroid_lon: 79.38,
                  source_id: "src-1",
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
    if (url.includes("/geography/rivers")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            type: "FeatureCollection",
            features: [
              {
                type: "Feature",
                id: 1,
                geometry: { type: "MultiLineString", coordinates: [] },
                properties: {
                  id: 1,
                  source_river_id: "41195109",
                  main_river_id: "41275841",
                  next_down_id: "41195110",
                  name: "Wardha",
                  river_system: "Wardha",
                  river_role: "mainstem",
                  attribution_confidence: "verified_anchor_topology",
                  attribution_method: "cwc_anchor_dag_trace",
                  attribution_provenance: "Bamni anchor",
                  hydrological_scope: "chandrapur_local",
                  river_order: 6,
                  stream_order_type: "strahler_ord_stra",
                  length_km: 2.1,
                  catchment_sq_km: 46317.4,
                  source_id: "src-riv",
                },
              },
              {
                type: "Feature",
                id: 2,
                geometry: { type: "MultiLineString", coordinates: [] },
                properties: {
                  id: 2,
                  source_river_id: "99999999",
                  main_river_id: "41275841",
                  next_down_id: "0",
                  name: null,
                  river_system: null,
                  river_role: "unclassified",
                  attribution_confidence: "unclassified",
                  attribution_method: null,
                  attribution_provenance: "Unclassified",
                  hydrological_scope: "chandrapur_local",
                  river_order: 2,
                  stream_order_type: "strahler_ord_stra",
                  length_km: 0.8,
                  catchment_sq_km: 20.0,
                  source_id: "src-riv",
                },
              },
            ],
            pagination: { total: 2, limit: 2500, offset: 0 },
            metadata: {},
          }),
          { status: 200 }
        )
      );
    }
    if (url.includes("/geography/reconciliation/summary")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            latest_run_id: "run-1",
            lgd_reference_status: "BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED",
            lgd_file_name: null,
            lgd_file_checksum: null,
            last_run_at: "2026-12-25T07:30:00Z",
            total_locality_polygons: 1886,
            unnamed_polygons_count: 73,
            confirmed_lgd_count: 0,
            unreconciled_count: 1886,
            duplicate_census_code_count: 21,
            duplicate_name_in_taluka_count: 142,
            exact_matches: 0,
            probable_matches: 0,
            ambiguous_matches: 0,
            unmatched_localities: 1886,
            unmatched_lgd: 0,
            pending_review_count: 1886,
            confirmed_decisions_count: 0,
            rejected_decisions_count: 0,
          }),
          { status: 200 }
        )
      );
    }
    if (url.includes("/geography/reconciliation/decisions/10") && init?.method === "POST") {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            id: 10,
            run_id: "run-1",
            locality_id: 42,
            locality_name: "Bamni",
            sub_district_name: "Ballarpur",
            census_2011_code: "541500",
            assigned_lgd_code: "541500",
            match_category: "exact",
            candidate_lgd_code: "541500",
            candidate_village_name: "Bamni",
            candidate_sub_district: "Ballarpur",
            matching_rule: "census_code",
            decision_status: "confirmed",
            decided_by: "console_operator",
            decided_at: "2026-12-30T10:00:00Z",
            decision_note: "Operator confirm via console review",
          }),
          { status: 200 }
        )
      );
    }
    if (url.includes("/geography/reconciliation/decisions")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            items: [
              {
                id: 10,
                run_id: "run-1",
                locality_id: 42,
                locality_name: "Bamni",
                sub_district_name: "Ballarpur",
                census_2011_code: "541500",
                assigned_lgd_code: null,
                match_category: "probable",
                candidate_lgd_code: "541500",
                candidate_village_name: "Bamni",
                candidate_sub_district: "Ballarpur",
                matching_rule: "name_taluka",
                decision_status: "pending_review",
                decided_by: null,
                decided_at: null,
                decision_note: null,
              },
            ],
            pagination: { total: 1, limit: 15, offset: 0 },
          }),
          { status: 200 }
        )
      );
    }
    if (url.includes("/geography/stations")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            type: "FeatureCollection",
            features: [
              {
                type: "Feature",
                id: 1,
                geometry: { type: "Point", coordinates: [79.38, 19.81] },
                properties: {
                  id: 1,
                  station_code: "INDOFLOODS-gauge-609",
                  name: "Bamni (balharsha)",
                  river_name: "Wardha",
                  basin_name: "Godavari",
                  admin_district: "Chandrapur",
                  station_type: "cwc_level_forecast",
                  verification_status: "verified_cwc",
                  is_inside_chandrapur: true,
                  source_crs: "EPSG:4326",
                  latitude: 19.81,
                  longitude: 79.38,
                  warning_level_m: 171.5,
                  danger_level_m: 174.0,
                  high_flood_level_m: 176.45,
                  historical_data_availability: "INDOFLOODS 1965-2020",
                  last_verified_at: "2026-12-25T00:00:00Z",
                  provenance_note: "INDOFLOODS",
                  source_id: "src-2",
                },
              },
              {
                type: "Feature",
                id: 2,
                geometry: null,
                properties: {
                  id: 2,
                  station_code: "CWC-UNVERIFIED-GHUGUS",
                  name: "Ghugus",
                  river_name: "Wardha",
                  basin_name: "Godavari",
                  admin_district: "Chandrapur (point location unverified)",
                  station_type: "cwc_hydromet_telemetry",
                  verification_status: "unverified_location",
                  is_inside_chandrapur: true,
                  source_crs: null,
                  latitude: null,
                  longitude: null,
                  warning_level_m: null,
                  danger_level_m: null,
                  high_flood_level_m: null,
                  historical_data_availability: "Telemetry listing only; no public history",
                  last_verified_at: "2026-12-25T00:00:00Z",
                  provenance_note: "Unverified",
                  source_id: "src-2",
                },
              },
            ],
            pagination: { total: 2, limit: 100, offset: 0 },
            metadata: {},
          }),
          { status: 200 }
        )
      );
    }
    return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }));
  });
}

describe("GeographyWorkspace GIS Map & Inspector", () => {
  afterEach(() => {
    window.history.replaceState(null, "", "/");
    vi.restoreAllMocks();
  });

  it("uses Locality polygons label, directory count, quick filters, tabs, and inspects terrain/land-cover features", async () => {
    const fetchMock = mockGeographyApi();
    vi.stubGlobal("fetch", fetchMock);
    render(<GeographyWorkspace />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Bamni/i })).toBeInTheDocument();
    });

    expect(await screen.findByText(/Crosshair active/i)).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: /Locality polygons \(1\)/i })).toBeChecked();
    expect(screen.getByText("Showing 1 of 1")).toBeInTheDocument();
    expect(screen.getByText("BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Download Report \(CSV\)/i })).toHaveAttribute(
      "href",
      expect.stringContaining("/api/v1/geography/reconciliation/report?format=csv")
    );

    // Confirm LGD candidate action submits POST decision
    const confirmBtn = screen.getByRole("button", { name: "Confirm" });
    fireEvent.click(confirmBtn);
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining("/api/v1/geography/reconciliation/decisions/10"),
        expect.objectContaining({ method: "POST" })
      );
    });

    // Quick filter Unnamed hides Bamni, All restores it
    fireEvent.click(screen.getByRole("button", { name: "Unnamed" }));
    expect(screen.getByText("Showing 0 of 0")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "All" }));
    expect(screen.getByText("Showing 1 of 1")).toBeInTheDocument();

    const stationsTab = screen.getByRole("tab", { name: /Monitoring Stations/i });
    fireEvent.click(stationsTab);
    expect(await screen.findByText("VERIFIED CWC")).toBeInTheDocument();
    expect(screen.getByText("UNVERIFIED LOCATION")).toBeInTheDocument();
    expect(screen.getByText(/NULL \(not plotted\)/i)).toBeInTheDocument();

    const sourcesTab = screen.getByRole("tab", { name: /Rasters & Data Sources/i });
    fireEvent.click(sourcesTab);
    expect(sourcesTab).toHaveAttribute("aria-selected", "true");
    expect(
      await screen.findByRole("heading", { name: /Registered Data Sources & Raster Derivatives/i })
    ).toBeInTheDocument();

    const attributedRiversCb = screen.getByRole("checkbox", { name: /Attributed Rivers/i });
    const unclassifiedRiversCb = screen.getByRole("checkbox", { name: /Unclassified Rivers/i });
    expect(attributedRiversCb).toBeChecked();
    expect(unclassifiedRiversCb).toBeChecked();
    fireEvent.click(unclassifiedRiversCb);
    expect(unclassifiedRiversCb).not.toBeChecked();

    fireEvent.click(screen.getByRole("button", { name: /Bamni/i }));

    await waitFor(() => {
      expect(screen.getByText("4.125 km²")).toBeInTheDocument();
      expect(screen.getByText("unreconciled_no_lgd")).toBeInTheDocument();
      expect(screen.getByText(/174\.5 m/i)).toBeInTheDocument();
      expect(screen.getByText("Cropland (40)")).toBeInTheDocument();
      expect(screen.getByText("75.0%")).toBeInTheDocument();
      expect(screen.getAllByText("100.0%").length).toBeGreaterThanOrEqual(2);
    });
  });

  it("keeps GIS map usable when secondary endpoints fail (Promise.allSettled resilience)", async () => {
    vi.stubGlobal("fetch", mockGeographyApi({ failRastersOnly: true }));
    render(<GeographyWorkspace />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Bamni/i })).toBeInTheDocument();
    });
    expect(screen.getByRole("status")).toHaveTextContent(/Raster catalog unavailable/i);
  });

  it("renders accessible error state when all geography endpoints fail", async () => {
    vi.stubGlobal("fetch", mockGeographyApi({ shouldFailAll: true }));
    render(<GeographyWorkspace />);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Unable to reach backend API/i);
    });
  });
});
