"""Pydantic schemas for event-specific flood impact prediction APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.geography import PaginationMeta


class TrainingReadinessResponse(BaseModel):
    """Empirical dataset and verified label readiness audit for ML training."""

    status: str
    can_train_supervised_model: bool
    feature_schema_version: str
    localities_total: int
    localities_with_static_terrain: int
    localities_with_hand: int
    flood_events_total: int
    verified_events_with_dates: int
    weather_observations_total: int
    hydrological_observations_total: int
    satellite_scenes_total: int
    label_counts: dict[str, int]
    minimum_required_events: int
    minimum_required_positive_labels: int
    minimum_required_negative_labels: int
    blockers: list[str]
    available_capabilities: list[str]


class PredictionModelRunItem(BaseModel):
    """Serialized ML model training/evaluation run summary."""

    id: str
    model_name: str
    model_family: str
    model_version: str
    status: str
    dataset_kind: str
    split_strategy: str
    feature_schema_version: str
    has_artifact: bool
    training_events_count: int
    training_rows_count: int
    positive_labels_count: int
    negative_labels_count: int
    metrics: dict[str, Any]
    feature_importance: list[dict[str, Any]]
    risk_thresholds: dict[str, Any]
    limitations: list[str]
    trained_by: str
    created_at: datetime


class PredictionModelRunListResponse(BaseModel):
    """List of recorded ML model training runs."""

    items: list[PredictionModelRunItem]
    supported_model_families: list[str]


class TrainModelRequest(BaseModel):
    """Operator request to launch supervised ML training on verified labels."""

    model_name: str = Field(default="chandrapur_event_impact", min_length=3, max_length=100)
    model_family: str = Field(default="random_forest")
    split_strategy: str = Field(default="temporal_event_holdout")


class TopDriverItem(BaseModel):
    """Single feature contribution toward an event locality prediction."""

    feature: str
    label: str
    value: float
    contribution: float
    direction: str


class EventLocalityPredictionItem(BaseModel):
    """Calibrated event-specific locality impact risk score and summary."""

    id: str
    model_run_id: str
    model_family: str
    model_version: str
    flood_event_id: str
    locality_id: int
    locality_name: str
    taluka_name: str | None
    prediction_timestamp: datetime
    prediction_cutoff_at: datetime
    risk_score: float
    risk_category: str
    confidence_tier: str
    uncertainty_interval: dict[str, Any] | None
    data_freshness: dict[str, Any]
    top_drivers: list[TopDriverItem]
    missing_data_warnings: list[str]
    evidence_references: list[str]
    explanation_summary: str


class EventPredictionsResponse(BaseModel):
    """Paginated event-specific predictions with risk band distribution and readiness metadata."""

    flood_event_id: str | None
    event_name: str | None
    model_run: PredictionModelRunItem | None
    risk_distribution: dict[str, int]
    readiness_status: str
    blockers: list[str]
    items: list[EventLocalityPredictionItem]
    pagination: PaginationMeta


class EventDatasetPreviewResponse(BaseModel):
    """Leakage-checked feature availability summary for a flood event."""

    flood_event_id: str
    event_name: str
    prediction_cutoff_at: datetime
    feature_schema_version: str
    localities_evaluated: int
    label_counts: dict[str, int]
    feature_columns: list[str]
    missing_hydromet_warning: str | None

