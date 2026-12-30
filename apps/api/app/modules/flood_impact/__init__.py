"""Event-specific flood impact prediction dataset builder, trainer, and explainer."""

from app.modules.flood_impact.dataset_builder import (
    ALL_FEATURE_COLUMNS,
    FEATURE_SCHEMA_VERSION,
    EventLocalityFeatureRow,
    TrainingReadinessReport,
    assert_event_holdout_split,
    assert_no_temporal_leakage,
    assert_no_unknown_as_unaffected,
    assess_training_readiness,
    build_event_feature_matrix,
)
from app.modules.flood_impact.explainer import (
    DEFAULT_RISK_THRESHOLDS,
    categorize_risk_score,
    explain_locality_prediction,
)
from app.modules.flood_impact.trainer import (
    MODEL_FAMILIES,
    TrainedModelBundle,
    evaluate_binary_classifier,
    run_training_and_persist,
    score_event_localities,
    train_event_impact_model,
)

__all__ = [
    "ALL_FEATURE_COLUMNS",
    "DEFAULT_RISK_THRESHOLDS",
    "FEATURE_SCHEMA_VERSION",
    "MODEL_FAMILIES",
    "EventLocalityFeatureRow",
    "TrainedModelBundle",
    "TrainingReadinessReport",
    "assert_event_holdout_split",
    "assert_no_temporal_leakage",
    "assert_no_unknown_as_unaffected",
    "assess_training_readiness",
    "build_event_feature_matrix",
    "categorize_risk_score",
    "evaluate_binary_classifier",
    "explain_locality_prediction",
    "run_training_and_persist",
    "score_event_localities",
    "train_event_impact_model",
]
