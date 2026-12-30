import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PredictionConsoleView } from "@/features/predictions/PredictionConsoleView";

describe("PredictionConsoleView", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("displays empirical blockers when verified training labels are absent", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/predictions/readiness")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "blocked_insufficient_labels",
              can_train_supervised_model: false,
              feature_schema_version: "phase_b_v1",
              localities_total: 1886,
              localities_with_static_terrain: 1886,
              localities_with_hand: 1886,
              flood_events_total: 0,
              verified_events_with_dates: 0,
              weather_observations_total: 0,
              hydrological_observations_total: 0,
              satellite_scenes_total: 0,
              label_counts: {
                confirmed_affected: 0,
                confirmed_unaffected: 0,
                unverified: 0,
                unknown: 0,
              },
              minimum_required_events: 3,
              minimum_required_positive_labels: 25,
              minimum_required_negative_labels: 25,
              blockers: [
                "Confirmed affected locality labels: 0 (minimum 25 required).",
                "Weather observations count is 0 in PostGIS.",
              ],
              available_capabilities: [
                "Rust-accelerated D8 HAND terrain metrics (1886/1886 localities)",
              ],
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/predictions/runs")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [],
              supported_model_families: ["rules_baseline", "logistic_regression", "random_forest"],
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({ items: [], pagination: { total: 0, limit: 50, offset: 0 } }),
          { status: 200 }
        )
      );
    });

    render(<PredictionConsoleView />);

    await waitFor(() => {
      expect(screen.getByText("blocked_insufficient_labels")).toBeInTheDocument();
    });
    expect(screen.getByText(/Confirmed affected locality labels: 0/)).toBeInTheDocument();
    expect(screen.getByText(/No calibrated event predictions generated yet/)).toBeInTheDocument();
  });

  it("renders event predictions table and locality driver explanation when available", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/predictions/readiness")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "ready",
              can_train_supervised_model: true,
              feature_schema_version: "phase_b_v1",
              localities_total: 1886,
              localities_with_static_terrain: 1886,
              localities_with_hand: 1886,
              flood_events_total: 3,
              verified_events_with_dates: 3,
              weather_observations_total: 500,
              hydrological_observations_total: 120,
              satellite_scenes_total: 4,
              label_counts: {
                confirmed_affected: 40,
                confirmed_unaffected: 80,
                unverified: 0,
                unknown: 10,
              },
              minimum_required_events: 3,
              minimum_required_positive_labels: 25,
              minimum_required_negative_labels: 25,
              blockers: [],
              available_capabilities: ["Verified labels loaded"],
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/predictions/runs")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  id: "run-1",
                  model_name: "chandrapur_rf",
                  model_family: "random_forest",
                  model_version: "phase_b_v1",
                  status: "completed",
                  dataset_kind: "real_chandrapur_labels",
                  split_strategy: "temporal_event_holdout",
                  feature_schema_version: "phase_b_v1",
                  has_artifact: true,
                  training_events_count: 3,
                  training_rows_count: 120,
                  positive_labels_count: 40,
                  negative_labels_count: 80,
                  metrics: { pr_auc: 0.84, recall: 0.88 },
                  feature_importance: [],
                  risk_thresholds: {},
                  limitations: [],
                  trained_by: "operator",
                  created_at: "2026-12-30T10:00:00Z",
                },
              ],
              supported_model_families: ["random_forest"],
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/hydrometeorology/flood-events")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  id: "ev-1",
                  event_name: "Wardha Monsoon Surge",
                  event_type: "riverine_flood",
                  start_date: "2023-07-22T00:00:00Z",
                  end_date: "2023-07-25T00:00:00Z",
                  district_id: 1,
                  evidence_confidence: "high",
                  verification_status: "verified",
                },
              ],
              pagination: { total: 1, limit: 50, offset: 0 },
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({
            flood_event_id: "ev-1",
            event_name: "Wardha Monsoon Surge",
            model_run: null,
            risk_distribution: { low: 0, moderate: 0, high: 1, critical: 1 },
            readiness_status: "ready",
            blockers: [],
            items: [
              {
                id: "pred-1",
                model_run_id: "run-1",
                model_family: "random_forest",
                model_version: "phase_b_v1",
                flood_event_id: "ev-1",
                locality_id: 101,
                locality_name: "Rajura Khurd",
                taluka_name: "Rajura",
                prediction_timestamp: "2023-07-22T00:00:00Z",
                prediction_cutoff_at: "2023-07-22T00:00:00Z",
                risk_score: 0.82,
                risk_category: "critical",
                confidence_tier: "high",
                uncertainty_interval: {
                  lower: 0.76,
                  upper: 0.88,
                  method: "missingness_adjusted_sensitivity_band",
                },
                data_freshness: {},
                top_drivers: [
                  {
                    feature: "hand_mean_m",
                    label: "Mean HAND (m)",
                    value: 1.1,
                    contribution: 0.24,
                    direction: "increases_risk",
                  },
                ],
                missing_data_warnings: [],
                evidence_references: ["locality_features"],
                explanation_summary: "CRITICAL event impact score driven by low HAND.",
              },
              {
                id: "pred-2",
                model_run_id: "run-1",
                model_family: "random_forest",
                model_version: "phase_b_v1",
                flood_event_id: "ev-1",
                locality_id: 102,
                locality_name: "Warora North",
                taluka_name: "Warora",
                prediction_timestamp: "2023-07-22T00:00:00Z",
                prediction_cutoff_at: "2023-07-22T00:00:00Z",
                risk_score: 0.61,
                risk_category: "high",
                confidence_tier: "moderate",
                uncertainty_interval: null,
                data_freshness: {},
                top_drivers: [
                  {
                    feature: "rain_48h_mm",
                    label: "48h Rainfall Accumulation (mm)",
                    value: 164.0,
                    contribution: 0.19,
                    direction: "increases_risk",
                  },
                ],
                missing_data_warnings: ["Missing CWC discharge"],
                evidence_references: [],
                explanation_summary: "HIGH event impact score driven by 48h rainfall.",
              },
            ],
            pagination: { total: 2, limit: 100, offset: 0 },
          }),
          { status: 200 }
        )
      );
    });

    render(<PredictionConsoleView />);

    await waitFor(() => {
      expect(screen.getAllByText("Rajura Khurd").length).toBeGreaterThanOrEqual(1);
    });
    expect(screen.getByText(/Mean HAND \(m\)/)).toBeInTheDocument();

    fireEvent.click(screen.getByText("Warora North"));
    await waitFor(() => {
      expect(screen.getByText(/48h Rainfall Accumulation/)).toBeInTheDocument();
    });
  });
});
