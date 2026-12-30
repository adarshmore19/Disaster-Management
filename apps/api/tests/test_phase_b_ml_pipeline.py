"""Tests for Phase B event-specific ML dataset leakage guards, training, explainability, and API."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.modules.flood_impact import (
    ALL_FEATURE_COLUMNS,
    EventLocalityFeatureRow,
    assert_event_holdout_split,
    assert_no_temporal_leakage,
    assert_no_unknown_as_unaffected,
    categorize_risk_score,
    explain_locality_prediction,
    train_event_impact_model,
)
from app.modules.flood_impact.dataset_builder import feature_rows_to_matrix
from tests.conftest import IntegrationTestEnv


def _make_benchmark_rows(num_events: int = 4, per_event: int = 24) -> list[EventLocalityFeatureRow]:
    """Build synthetic unit-test benchmark fixtures across multiple events and talukas."""
    rng = np.random.default_rng(123)
    base_time = datetime(2023, 7, 15, 6, 0, tzinfo=UTC)
    rows: list[EventLocalityFeatureRow] = []

    for ev_idx in range(num_events):
        event_id = f"00000000-0000-0000-0000-00000000000{ev_idx + 1}"
        cutoff = base_time + timedelta(days=30 * ev_idx)
        for loc_idx in range(per_event):
            # Vary rain and terrain so positive/negative classes are physically coherent.
            is_exposed = (loc_idx % 2 == 0 and ev_idx != 2) or (ev_idx == 2 and loc_idx % 3 == 0)
            rain48 = float(rng.uniform(135.0, 240.0) if is_exposed else rng.uniform(15.0, 85.0))
            hand_m = float(rng.uniform(0.3, 2.2) if is_exposed else rng.uniform(4.5, 14.0))
            rise24 = float(rng.uniform(1.4, 3.8) if is_exposed else rng.uniform(-0.2, 0.7))

            feats: dict[str, float | None] = {col: 0.0 for col in ALL_FEATURE_COLUMNS}
            feats.update(
                {
                    "rain_24h_mm": rain48 * 0.6,
                    "rain_48h_mm": rain48,
                    "rain_72h_mm": rain48 * 1.15,
                    "rain_antecedent_7d_mm": rain48 * 1.5,
                    "river_level_latest_m": 182.0 + rise24,
                    "river_level_rise_24h_m": rise24,
                    "river_discharge_latest_cumecs": 2800.0 if is_exposed else 900.0,
                    "elevation_mean_m": 178.0 if is_exposed else 210.0,
                    "elevation_min_m": 174.0 if is_exposed else 204.0,
                    "slope_mean_deg": 1.1 if is_exposed else 4.5,
                    "low_elevation_fraction": 0.9 if is_exposed else 0.1,
                    "hand_mean_m": hand_m,
                    "hand_min_m": max(0.0, hand_m - 0.3),
                    "hand_le_2m_frac": 0.85 if is_exposed else 0.05,
                    "hand_le_5m_frac": 0.98 if is_exposed else 0.25,
                    "dist_nearest_classified_river_m": 250.0 if is_exposed else 3400.0,
                    "dist_nearest_mainstem_river_m": 600.0 if is_exposed else 6200.0,
                    "landcover_builtup_frac": 0.15,
                    "landcover_cropland_frac": 0.65,
                    "landcover_water_frac": 0.05,
                    "landcover_tree_cover_frac": 0.15,
                    "prior_verified_flood_count": float(ev_idx if is_exposed else 0),
                    "monsoon_month_sin": -0.5,
                    "monsoon_month_cos": -0.86,
                }
            )
            rows.append(
                EventLocalityFeatureRow(
                    flood_event_id=event_id,
                    locality_id=loc_idx + 1,
                    locality_name=f"BenchmarkLoc-{loc_idx + 1}",
                    taluka_id=(loc_idx % 4) + 1,
                    prediction_cutoff_at=cutoff,
                    features=feats,
                    missing_features=[],
                    data_freshness={"prediction_cutoff_at": cutoff.isoformat()},
                    evidence_references=["unit_test_benchmark_fixture"],
                    label_status="confirmed_affected" if is_exposed else "confirmed_unaffected",
                    binary_target=1 if is_exposed else 0,
                )
            )
    return rows


def test_temporal_leakage_guard_rejects_post_cutoff_observation() -> None:
    cutoff = datetime(2023, 8, 1, 12, 0, tzinfo=UTC)
    assert_no_temporal_leakage(
        [datetime(2023, 8, 1, 11, 59, tzinfo=UTC)],
        cutoff,
        source_name="weather_observations",
    )
    with pytest.raises(ValueError, match="Temporal leakage detected"):
        assert_no_temporal_leakage(
            [datetime(2023, 8, 1, 12, 1, tzinfo=UTC)],
            cutoff,
            source_name="weather_observations",
        )


def test_unknown_labels_never_coerce_to_unaffected() -> None:
    assert assert_no_unknown_as_unaffected(["confirmed_affected", "confirmed_unaffected"]) == [1, 0]
    with pytest.raises(ValueError, match="never be mapped to negative class"):
        assert_no_unknown_as_unaffected(["confirmed_affected", "unknown"])
    with pytest.raises(ValueError, match="never be mapped to negative class"):
        assert_no_unknown_as_unaffected(["unverified"])


def test_event_and_spatial_holdout_guards() -> None:
    rows = _make_benchmark_rows(num_events=2, per_event=6)
    ev1 = [r for r in rows if r.flood_event_id.endswith("1")]
    ev2 = [r for r in rows if r.flood_event_id.endswith("2")]
    assert_event_holdout_split(ev1, ev2, split_strategy="temporal_event_holdout")
    with pytest.raises(ValueError, match="Event holdout leakage detected"):
        assert_event_holdout_split(ev1, ev1[:2] + ev2, split_strategy="temporal_event_holdout")

    tal1 = [r for r in rows if r.taluka_id in (1, 2)]
    tal2 = [r for r in rows if r.taluka_id in (3, 4)]
    assert_event_holdout_split(tal1, tal2, split_strategy="spatial_taluka_holdout")
    with pytest.raises(ValueError, match="Spatial taluka holdout leakage detected"):
        assert_event_holdout_split(tal1, tal1[:1] + tal2, split_strategy="spatial_taluka_holdout")


@pytest.mark.parametrize(
    "model_family",
    ["rules_baseline", "logistic_regression", "random_forest", "hist_gradient_boosting"],
)
def test_multi_model_training_calibration_and_explainability(model_family: str) -> None:
    rows = _make_benchmark_rows(num_events=4, per_event=24)
    bundle, metrics, importance = train_event_impact_model(
        rows,
        model_family=model_family,
        split_strategy="temporal_event_holdout",
    )
    assert metrics["pr_auc"] is not None
    assert metrics["roc_auc"] is not None
    assert 0.0 <= metrics["brier_score"] <= 1.0
    assert metrics["confusion_matrix"]["tp"] + metrics["confusion_matrix"]["fn"] > 0
    assert len(importance) == len(ALL_FEATURE_COLUMNS)

    X = feature_rows_to_matrix(rows[:1])
    score = float(bundle.predict_positive_proba(X)[0])
    exp = explain_locality_prediction(
        rows[0],
        X,
        bundle.baseline_medians,
        bundle.predict_positive_proba,
        score,
    )
    assert exp["risk_category"] == categorize_risk_score(score)
    assert exp["confidence_tier"] == "high"
    assert exp["uncertainty_interval"]["lower"] <= score <= exp["uncertainty_interval"]["upper"]
    assert len(exp["top_drivers"]) > 0


@pytest.mark.integration
def test_predictions_readiness_endpoint_blocks_when_labels_zero(
    integration_env: IntegrationTestEnv,
) -> None:
    app = create_app(integration_env.settings)
    client = TestClient(app)

    readiness_res = client.get("/api/v1/predictions/readiness")
    assert readiness_res.status_code == 200
    body = readiness_res.json()
    assert body["status"] == "blocked_insufficient_labels"
    assert body["can_train_supervised_model"] is False
    assert body["localities_total"] > 0
    assert len(body["blockers"]) >= 3

    runs_res = client.get("/api/v1/predictions/runs")
    assert runs_res.status_code == 200
    assert "random_forest" in runs_res.json()["supported_model_families"]

    train_res = client.post(
        "/api/v1/predictions/runs/train",
        json={"model_name": "blocked_check", "model_family": "random_forest"},
    )
    assert train_res.status_code == 422
    assert "insufficient" in train_res.json()["error"]["message"].lower()
