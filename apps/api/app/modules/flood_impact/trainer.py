"""Reproducible ML training, evaluation, calibration, and event scoring pipeline."""

from __future__ import annotations

import itertools
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session

from app.models.prediction import EventLocalityPrediction, PredictionModelRun
from app.modules.flood_impact.dataset_builder import (
    ALL_FEATURE_COLUMNS,
    FEATURE_SCHEMA_VERSION,
    EventLocalityFeatureRow,
    assert_event_holdout_split,
    assert_no_unknown_as_unaffected,
    feature_rows_to_matrix,
)
from app.modules.flood_impact.explainer import (
    DEFAULT_RISK_THRESHOLDS,
    explain_locality_prediction,
)

MODEL_FAMILIES: tuple[str, ...] = (
    "rules_baseline",
    "logistic_regression",
    "random_forest",
    "hist_gradient_boosting",
)


class _RulesImpactClassifier(ClassifierMixin, BaseEstimator):  # type: ignore[misc]
    """Transparent uncalibrated hydrology+HAND reference baseline (comparison only)."""

    def fit(self, X: np.ndarray, y: np.ndarray) -> _RulesImpactClassifier:
        self.classes_ = np.array([0, 1])
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        idx = {col: i for i, col in enumerate(ALL_FEATURE_COLUMNS)}
        r48 = np.nan_to_num(X[:, idx["rain_48h_mm"]], nan=0.0)
        hand = np.nan_to_num(X[:, idx["hand_mean_m"]], nan=10.0)
        rise = np.nan_to_num(X[:, idx["river_level_rise_24h_m"]], nan=0.0)
        # Sigmoid combination of 48h rainfall, river rise, and low HAND terrain exposure.
        logit = -2.2 + 0.015 * r48 + 0.65 * rise - 0.35 * hand
        p1 = 1.0 / (1.0 + np.exp(-np.clip(logit, -20.0, 20.0)))
        return np.column_stack([1.0 - p1, p1])


@dataclass
class TrainedModelBundle:
    """In-memory or serialized trained classifier + feature metadata."""

    model_family: str
    model_version: str
    feature_schema_version: str
    estimator: Any
    baseline_medians: np.ndarray
    risk_thresholds: dict[str, Any]
    limitations: list[str]

    def predict_positive_proba(self, X: np.ndarray) -> np.ndarray:
        probs = np.asarray(self.estimator.predict_proba(X), dtype=np.float64)
        return probs[:, 1]


def _build_base_estimator(model_family: str) -> Any:
    if model_family == "rules_baseline":
        return _RulesImpactClassifier()
    if model_family == "logistic_regression":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        class_weight="balanced", max_iter=1000, random_state=42
                    ),
                ),
            ]
        )
    if model_family == "random_forest":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=160,
                        min_samples_leaf=3,
                        class_weight="balanced_subsample",
                        random_state=42,
                        n_jobs=1,
                    ),
                ),
            ]
        )
    if model_family == "hist_gradient_boosting":
        return HistGradientBoostingClassifier(
            max_iter=120,
            max_depth=5,
            min_samples_leaf=10,
            class_weight="balanced",
            random_state=42,
        )
    raise ValueError(
        f"Unsupported model_family '{model_family}'. Expected one of {MODEL_FAMILIES}."
    )


def evaluate_binary_classifier(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    *,
    threshold: float = 0.5,
) -> dict[str, Any]:
    """Compute imbalanced-aware metrics, reliability bins, and confusion matrix."""
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    has_both_classes = len(np.unique(y_true)) == 2
    roc = float(roc_auc_score(y_true, y_prob)) if has_both_classes else None
    pr = float(average_precision_score(y_true, y_prob)) if has_both_classes else None

    bins = []
    edges = np.linspace(0.0, 1.0, 6)
    for lo, hi in itertools.pairwise(edges):
        if hi == 1.0:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        if np.any(mask):
            bins.append(
                {
                    "bin": f"{lo:.1f}-{hi:.1f}",
                    "count": int(np.sum(mask)),
                    "mean_predicted": round(float(np.mean(y_prob[mask])), 4),
                    "fraction_positive": round(float(np.mean(y_true[mask])), 4),
                }
            )

    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(roc, 4) if roc is not None else None,
        "pr_auc": round(pr, 4) if pr is not None else None,
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "calibration_bins": bins,
    }


def train_event_impact_model(
    rows: list[EventLocalityFeatureRow],
    *,
    model_family: str = "random_forest",
    split_strategy: str = "temporal_event_holdout",
    model_version: str = "phase_b_v1",
    calibrate: bool = True,
) -> tuple[TrainedModelBundle, dict[str, Any], list[dict[str, Any]]]:
    """Train, cross-validate by event/taluka group, calibrate, and compute importance."""
    if not rows:
        raise ValueError("Cannot train event impact model on empty dataset.")
    statuses = [r.label_status or "unknown" for r in rows]
    y = np.array(assert_no_unknown_as_unaffected(statuses), dtype=int)
    X = feature_rows_to_matrix(rows)

    groups = (
        np.array([r.flood_event_id for r in rows])
        if split_strategy == "temporal_event_holdout"
        else np.array([str(r.taluka_id) for r in rows])
    )
    unique_groups = np.unique(groups)
    if len(unique_groups) < 2:
        raise ValueError(
            f"Split strategy '{split_strategy}' requires at least 2 distinct groups; "
            f"found {len(unique_groups)}."
        )

    n_splits = min(5, len(unique_groups))
    gkf = GroupKFold(n_splits=n_splits)
    oof_probs = np.zeros(len(rows), dtype=np.float64)
    oof_covered = np.zeros(len(rows), dtype=bool)
    evaluated_folds = 0

    for train_idx, val_idx in gkf.split(X, y, groups):
        train_rows_fold = [rows[i] for i in train_idx]
        eval_rows_fold = [rows[i] for i in val_idx]
        assert_event_holdout_split(train_rows_fold, eval_rows_fold, split_strategy=split_strategy)
        y_train_fold = y[train_idx]
        if len(np.unique(y_train_fold)) < 2:
            continue
        fold_est = _build_base_estimator(model_family)
        fold_est.fit(X[train_idx], y_train_fold)
        oof_probs[val_idx] = fold_est.predict_proba(X[val_idx])[:, 1]
        oof_covered[val_idx] = True
        evaluated_folds += 1

    if not np.any(oof_covered):
        raise ValueError("No holdout fold contained both positive and negative training labels.")

    metrics = evaluate_binary_classifier(y[oof_covered], oof_probs[oof_covered])
    metrics["evaluated_folds"] = evaluated_folds
    metrics["oof_rows_evaluated"] = int(np.sum(oof_covered))

    # Fit final estimator across all verified training rows (calibrated if enough samples exist).
    base_est = _build_base_estimator(model_family)
    min_class_count = int(min(np.sum(y == 1), np.sum(y == 0)))
    if calibrate and model_family != "rules_baseline" and min_class_count >= 15:
        final_est: Any = CalibratedClassifierCV(
            clone(base_est), method="sigmoid", cv=min(3, min_class_count)
        )
        final_est.fit(X, y)
    else:
        final_est = base_est
        final_est.fit(X, y)

    # Column-wise medians for perturbation explainability and missingness guards.
    with np.errstate(all="ignore"):
        medians = np.nanmedian(X, axis=0)
    medians = np.where(np.isfinite(medians), medians, 0.0)

    # Permutation importance on out-of-fold / final sample (deterministic seed).
    perm = permutation_importance(
        final_est,
        X,
        y,
        scoring="average_precision",
        n_repeats=5,
        random_state=42,
    )
    importance_rows: list[dict[str, Any]] = [
        {
            "feature": col,
            "importance_mean": round(float(perm.importances_mean[i]), 4),
            "importance_std": round(float(perm.importances_std[i]), 4),
        }
        for i, col in enumerate(ALL_FEATURE_COLUMNS)
    ]
    importance_list = sorted(
        importance_rows,
        key=lambda d: float(d["importance_mean"]),
        reverse=True,
    )

    limitations = [
        "Relative event impact risk scores across localities; NOT physical inundation depth.",
        "Model quality depends directly on verified village-level ground-truth label coverage.",
        "Requires officer supervision; must never trigger autonomous evacuation/dispatch.",
    ]

    bundle = TrainedModelBundle(
        model_family=model_family,
        model_version=model_version,
        feature_schema_version=FEATURE_SCHEMA_VERSION,
        estimator=final_est,
        baseline_medians=medians,
        risk_thresholds=DEFAULT_RISK_THRESHOLDS,
        limitations=limitations,
    )
    return bundle, metrics, importance_list


def run_training_and_persist(
    session: Session,
    rows: list[EventLocalityFeatureRow],
    *,
    model_name: str,
    model_family: str,
    split_strategy: str,
    dataset_kind: str,
    trained_by: str,
    artifact_dir: Path,
) -> tuple[PredictionModelRun, TrainedModelBundle]:
    """Train model bundle, save serialized artifact under artifact_dir, and record DB audit row."""
    run_id = uuid.uuid4()
    bundle, metrics, importance_list = train_event_impact_model(
        rows,
        model_family=model_family,
        split_strategy=split_strategy,
    )
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact_filename = f"{run_id}.joblib"
    joblib.dump(bundle, artifact_dir / artifact_filename)

    positives = sum(1 for r in rows if r.label_status == "confirmed_affected")
    negatives = sum(1 for r in rows if r.label_status == "confirmed_unaffected")
    event_count = len({r.flood_event_id for r in rows})

    run_record = PredictionModelRun(
        id=run_id,
        model_name=model_name,
        model_family=model_family,
        model_version=bundle.model_version,
        status="completed",
        dataset_kind=dataset_kind,
        split_strategy=split_strategy,
        feature_schema_version=bundle.feature_schema_version,
        artifact_ref=artifact_filename,
        training_events_count=event_count,
        training_rows_count=len(rows),
        positive_labels_count=positives,
        negative_labels_count=negatives,
        metrics_json=metrics,
        feature_importance_json=importance_list,
        risk_thresholds_json=bundle.risk_thresholds,
        limitations_json=bundle.limitations,
        trained_by=trained_by,
        created_at=datetime.now(UTC),
    )
    session.add(run_record)
    session.commit()
    session.refresh(run_record)
    return run_record, bundle


def score_event_localities(
    session: Session,
    model_run: PredictionModelRun,
    bundle: TrainedModelBundle,
    rows: list[EventLocalityFeatureRow],
    *,
    prediction_timestamp: datetime | None = None,
) -> list[EventLocalityPrediction]:
    """Score event x locality rows and persist calibrated risk predictions with explanations."""
    if not rows:
        return []

    X = feature_rows_to_matrix(rows)
    probs = bundle.predict_positive_proba(X)
    ts = prediction_timestamp or datetime.now(UTC)

    created: list[EventLocalityPrediction] = []
    for idx, row in enumerate(rows):
        x_single = X[idx : idx + 1]
        exp = explain_locality_prediction(
            row,
            x_single,
            bundle.baseline_medians,
            bundle.predict_positive_proba,
            float(probs[idx]),
            thresholds=bundle.risk_thresholds,
        )
        rec = EventLocalityPrediction(
            model_run_id=model_run.id,
            flood_event_id=uuid.UUID(row.flood_event_id),
            locality_id=row.locality_id,
            prediction_timestamp=ts,
            prediction_cutoff_at=row.prediction_cutoff_at,
            risk_score=exp["risk_score"],
            risk_category=exp["risk_category"],
            confidence_tier=exp["confidence_tier"],
            uncertainty_interval=exp["uncertainty_interval"],
            data_freshness_json=row.data_freshness,
            top_drivers_json=exp["top_drivers"],
            missing_data_warnings=exp["missing_data_warnings"],
            evidence_references=row.evidence_references,
            explanation_summary=exp["explanation_summary"],
        )
        session.add(rec)
        created.append(rec)

    session.commit()
    return created
