"""Per-locality driver attribution, confidence tiers, and risk categorization."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from app.modules.flood_impact.dataset_builder import ALL_FEATURE_COLUMNS, EventLocalityFeatureRow

DEFAULT_RISK_THRESHOLDS: dict[str, Any] = {
    "low_max": 0.25,
    "moderate_max": 0.50,
    "high_max": 0.75,
    "interpretation_note": (
        "Calibrated event impact risk score (0-1) ranked relative to training events; "
        "NOT a physical inundation depth probability."
    ),
}

FEATURE_LABELS: dict[str, str] = {
    "rain_24h_mm": "24h Rainfall Accumulation (mm)",
    "rain_48h_mm": "48h Rainfall Accumulation (mm)",
    "rain_72h_mm": "72h Rainfall Accumulation (mm)",
    "rain_antecedent_7d_mm": "7d Antecedent Rainfall (mm)",
    "river_level_latest_m": "Latest River Level (m)",
    "river_level_rise_24h_m": "24h River Level Rise (m)",
    "river_discharge_latest_cumecs": "Latest River Discharge (cumecs)",
    "elevation_mean_m": "Mean Elevation (m MSL)",
    "elevation_min_m": "Minimum Elevation (m MSL)",
    "slope_mean_deg": "Mean Terrain Slope (deg)",
    "low_elevation_fraction": "Low-Elevation Band Fraction (<=190m)",
    "hand_mean_m": "Mean HAND (m)",
    "hand_min_m": "Minimum HAND (m)",
    "hand_le_2m_frac": "Fraction <= 2m HAND",
    "hand_le_5m_frac": "Fraction <= 5m HAND",
    "dist_nearest_classified_river_m": "Distance to Nearest River (m)",
    "dist_nearest_mainstem_river_m": "Distance to Mainstem River (m)",
    "landcover_builtup_frac": "Built-up Land Cover Share",
    "landcover_cropland_frac": "Cropland Share",
    "landcover_water_frac": "Permanent Water Share",
    "landcover_tree_cover_frac": "Tree Cover Share",
    "prior_verified_flood_count": "Prior Verified Flood Count",
    "monsoon_month_sin": "Seasonal Monsoon Phase (sin)",
    "monsoon_month_cos": "Seasonal Monsoon Phase (cos)",
}


def categorize_risk_score(
    score: float,
    thresholds: dict[str, Any] | None = None,
) -> str:
    """Map calibrated risk score [0, 1] into configurable categorical band."""
    cfg = thresholds or DEFAULT_RISK_THRESHOLDS
    if score < float(cfg["low_max"]):
        return "low"
    if score < float(cfg["moderate_max"]):
        return "moderate"
    if score < float(cfg["high_max"]):
        return "high"
    return "critical"


def _determine_confidence_tier(missing_features: list[str]) -> tuple[str, list[str]]:
    warnings: list[str] = []
    missing_set = set(missing_features)
    has_rain = not {"rain_24h_mm", "rain_48h_mm", "rain_72h_mm"}.issubset(missing_set)
    has_hydro = not {"river_level_latest_m", "river_discharge_latest_cumecs"}.issubset(missing_set)
    has_hand = "hand_mean_m" not in missing_set

    if not has_rain:
        warnings.append("Missing 24h-72h locality rainfall observations before prediction cutoff.")
    if not has_hydro:
        warnings.append("Missing upstream river level/discharge gauge readings before cutoff.")
    if not has_hand:
        warnings.append("HAND drainage elevation metrics unavailable for this locality.")

    if not has_rain and not has_hydro:
        return "insufficient_evidence", warnings
    if not has_rain or not has_hydro or len(missing_features) > 8:
        return "low", warnings
    if len(missing_features) > 3:
        return "moderate", warnings
    return "high", warnings


def explain_locality_prediction(
    row: EventLocalityFeatureRow,
    x_vec: np.ndarray,
    baseline_medians: np.ndarray,
    predict_proba_fn: Any,
    base_score: float,
    *,
    top_k: int = 5,
    thresholds: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute local sensitivity attributions and human-readable limitation summary."""
    drivers: list[dict[str, Any]] = []
    for idx, col in enumerate(ALL_FEATURE_COLUMNS):
        raw_val = row.features.get(col)
        if raw_val is None or not math.isfinite(float(raw_val)):
            continue
        perturbed = x_vec.copy()
        perturbed[0, idx] = baseline_medians[idx]
        ref_prob = float(predict_proba_fn(perturbed)[0])
        contrib = float(base_score - ref_prob)
        if abs(contrib) < 1e-4:
            continue
        drivers.append(
            {
                "feature": col,
                "label": FEATURE_LABELS.get(col, col),
                "value": round(float(raw_val), 4),
                "contribution": round(contrib, 4),
                "direction": "increases_risk" if contrib > 0 else "reduces_risk",
            }
        )

    drivers.sort(key=lambda d: abs(float(d["contribution"])), reverse=True)
    top_drivers = drivers[:top_k]

    confidence_tier, warnings = _determine_confidence_tier(row.missing_features)
    risk_category = categorize_risk_score(base_score, thresholds)

    # Conservative uncertainty half-width widens when key hydromet inputs are missing.
    half_width = 0.06 + 0.015 * min(len(row.missing_features), 10)
    if confidence_tier == "insufficient_evidence":
        half_width = max(half_width, 0.22)
    uncertainty = {
        "lower": round(max(0.0, base_score - half_width), 4),
        "upper": round(min(1.0, base_score + half_width), 4),
        "method": "missingness_adjusted_sensitivity_band",
    }

    if top_drivers:
        driver_phrase = ", ".join(
            f"{d['label']} ({d['contribution']:+.2f})" for d in top_drivers[:3]
        )
        summary = (
            f"{risk_category.upper()} event impact score ({base_score:.2f}, "
            f"confidence={confidence_tier}). "
            f"Leading statistical drivers: {driver_phrase}."
        )
    else:
        summary = (
            f"{risk_category.upper()} baseline risk score ({base_score:.2f}, "
            f"confidence={confidence_tier}); "
            "insufficient dynamic deviation from reference baseline."
        )
    if warnings:
        summary += " Limitations: " + " ".join(warnings)

    return {
        "risk_score": round(float(base_score), 4),
        "risk_category": risk_category,
        "confidence_tier": confidence_tier,
        "uncertainty_interval": uncertainty,
        "top_drivers": top_drivers,
        "missing_data_warnings": warnings,
        "explanation_summary": summary,
    }
