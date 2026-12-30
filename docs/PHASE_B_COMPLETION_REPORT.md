# SentinelAI — Phase B Completion Report
## AI & Event-Specific Flood Impact Prediction

**Completed:** 2026-12-30  
**Scope:** Leakage-guarded event × locality dataset builder, verified ground-truth label schema, multi-model ML training/calibration/evaluation pipeline, driver explainability, Prediction APIs (`/api/v1/predictions/*`), and `/predictions` Next.js triage interface.

---

## 1. Implementation Summary & Key Design Principles

Phase B implements an **event-specific** locality impact modeling framework (an individual locality can be flagged in one flood event and unflagged in another depending on pre-cutoff rainfall accumulation, river rise, antecedent moisture, terrain relief/HAND, and seasonal context).

### Non-Negotiable Data & Modeling Guardrails Enforced in Code
- **No fabricated labels or training data:** When Chandrapur verified village-level flood labels (`locality_flood_labels`), weather observations (`weather_observations`), and hydrological observations (`hydrological_observations`) are absent (`0` rows), supervised model training refuses to proceed with HTTP `422` (`blocked_insufficient_labels`) and records a blocked audit row rather than faking a high-performing classifier.
- **No coercing unknown to unaffected:** `assert_no_unknown_as_unaffected()` explicitly raises `ValueError` if `"unknown"` or `"unverified"` records are mapped to `0`.
- **Zero temporal or group leakage:** `assert_no_temporal_leakage()` fails closed on any observation or historical prior-event timestamp exceeding `prediction_cutoff_at`, and `assert_event_holdout_split()` enforces zero shared `flood_event_id` (temporal holdout) or `taluka_id` (spatial holdout) across CV folds.
- **Strict dataset segregation:** `PredictionModelRun.dataset_kind` separates `"real_chandrapur_labels"` from unit-test `"benchmark_fixture"` evaluation runs.
- **Human supervision & uncertainty:** Outputs represent calibrated relative impact scores (`0–1`) with confidence tiers (`high`, `moderate`, `low`, `insufficient_evidence`), sensitivity intervals, and missing-data warnings—never physical inundation depth probabilities or autonomous evacuation commands.

---

## 2. Files Added & Modified

| Component | Path | Purpose |
| --- | --- | --- |
| ORM Models | [`apps/api/app/models/prediction.py`](../apps/api/app/models/prediction.py) | `LocalityFloodLabel`, `PredictionModelRun`, `EventLocalityPrediction`, `HydrologicalForecast` |
| Alembic Migration | [`apps/api/migrations/versions/0005_prediction_and_digital_twin.py`](../apps/api/migrations/versions/0005_prediction_and_digital_twin.py) | Creates prediction/label/forecast/simulation tables (`fk_elp_model_run_id` <=63 char constraint fix) |
| Dataset Builder | [`apps/api/app/modules/flood_impact/dataset_builder.py`](../apps/api/app/modules/flood_impact/dataset_builder.py) | 24-feature matrix (`phase_b_v1`), leakage guards, `assess_training_readiness()` |
| Trainer & Calibration | [`apps/api/app/modules/flood_impact/trainer.py`](../apps/api/app/modules/flood_impact/trainer.py) | `rules_baseline`, `logistic_regression`, `random_forest`, `hist_gradient_boosting`, `GroupKFold`, sigmoid calibration, PR-AUC/ROC-AUC/Recall/Brier/reliability bins |
| Explainer | [`apps/api/app/modules/flood_impact/explainer.py`](../apps/api/app/modules/flood_impact/explainer.py) | Local perturbation feature attributions, configurable risk bands, uncertainty bounds, missing-data warnings |
| Schemas & Routes | [`apps/api/app/schemas/prediction.py`](../apps/api/app/schemas/prediction.py), [`apps/api/app/api/v1/predictions.py`](../apps/api/app/api/v1/predictions.py) | `/readiness`, `/runs`, `POST /runs/train`, `/dataset/{event_id}`, `/events/{event_id}`, `/events/{event_id}/localities/{locality_id}`, `POST /events/{event_id}/score` |
| Dependencies | [`apps/api/pyproject.toml`](../apps/api/pyproject.toml), [`apps/api/uv.lock`](../apps/api/uv.lock) | Added `scikit-learn==1.10.0` (`scipy`, `threadpoolctl`, `narwhals`) and `joblib==1.6.0` |
| Frontend & Types | [`packages/shared-types/src/index.ts`](../packages/shared-types/src/index.ts), [`apps/web/src/features/predictions/PredictionConsoleView.tsx`](../apps/web/src/features/predictions/PredictionConsoleView.tsx), [`apps/web/src/app/predictions/page.tsx`](../apps/web/src/app/predictions/page.tsx) | Readiness/blocker UI, model audit table, event selector, locality risk table & driver explanation panel |
| Tests | [`apps/api/tests/test_phase_b_ml_pipeline.py`](../apps/api/tests/test_phase_b_ml_pipeline.py), [`apps/web/tests/predictions-view.test.tsx`](../apps/web/tests/predictions-view.test.tsx) | Leakage tests, 4-model benchmark training/calibration tests, blocked-readiness DB API test, React Vitest suite |

---

## 3. Feature Architecture (`phase_b_v1`, 24 Features)

1. **Hydrometeorological (`<= prediction_cutoff_at`):** `rain_24h_mm`, `rain_48h_mm`, `rain_72h_mm`, `rain_antecedent_7d_mm`, `river_level_latest_m`, `river_level_rise_24h_m`, `river_discharge_latest_cumecs`
2. **Terrain & Rust D8 HAND (populated across 1,886/1,886 localities):** `elevation_mean_m`, `elevation_min_m`, `slope_mean_deg`, `low_elevation_fraction`, `hand_mean_m`, `hand_min_m`, `hand_le_2m_frac`, `hand_le_5m_frac`, `dist_nearest_classified_river_m`, `dist_nearest_mainstem_river_m`
3. **ESA WorldCover Exposure (1,886/1,886 localities):** `landcover_builtup_frac`, `landcover_cropland_frac`, `landcover_water_frac`, `landcover_tree_cover_frac`
4. **Historical & Seasonality (`< event.start_date`):** `prior_verified_flood_count`, `monsoon_month_sin`, `monsoon_month_cos`

---

## 4. Verification & Honest Blockers

- **Implemented & Verified:**
  - All 8 Phase B backend tests (`test_phase_b_ml_pipeline.py`) pass across leakage rejection, 4 model families on benchmark fixtures, and live PostGIS `blocked_insufficient_labels` enforcement (`422` on `/runs/train`).
  - Frontend `predictions-view.test.tsx` (2 tests) passes; live Playwright audit against `127.0.0.1:3010/predictions` + `127.0.0.1:8010` confirmed real empirical counts (`1,886 / 1,886` HAND localities, `0` verified labels/rainfall/gauges) render cleanly with zero console errors.
- **External Data Blockers Preventing Live Model Weights:**
  - `flood_events`: `0` dated Chandrapur events (minimum `3` required for temporal holdout).
  - `locality_flood_labels`: `0 confirmed_affected`, `0 confirmed_unaffected` (minimum `25` each required from official DDMA/verified Sentinel-1 records).
  - `weather_observations` & `hydrological_observations`: `0` rows awaiting IMD/GPM/CWC ingestion.

