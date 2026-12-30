"""SQLAlchemy models for event-specific flood labels, ML runs, predictions, and forecasts."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LocalityFloodLabel(Base):
    """Traceable locality-level ground-truth flood label for a specific flood event."""

    __tablename__ = "locality_flood_labels"
    __table_args__ = (
        UniqueConstraint(
            "flood_event_id",
            "locality_id",
            name="uq_locality_flood_labels_event_locality",
        ),
        Index("ix_locality_flood_labels_event_status", "flood_event_id", "label_status"),
        Index("ix_locality_flood_labels_locality", "locality_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flood_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("flood_events.id", ondelete="CASCADE"),
        nullable=False,
    )
    locality_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("localities.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Valid: confirmed_affected, confirmed_unaffected, unverified, unknown
    label_status: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[str] = mapped_column(String(32), nullable=False, default="low")
    evidence_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="SET NULL"),
        nullable=True,
    )
    evidence_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PredictionModelRun(Base):
    """Versioned ML training, evaluation, and calibration audit record."""

    __tablename__ = "prediction_model_runs"
    __table_args__ = (
        Index("ix_prediction_model_runs_status_created", "status", "created_at"),
        Index("ix_prediction_model_runs_dataset_kind", "dataset_kind"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_family: Mapped[str] = mapped_column(String(50), nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    # Strict segregation: 'real_chandrapur_labels' vs 'benchmark_fixture'
    dataset_kind: Mapped[str] = mapped_column(
        String(40), nullable=False, default="real_chandrapur_labels"
    )
    split_strategy: Mapped[str] = mapped_column(String(50), nullable=False)
    feature_schema_version: Mapped[str] = mapped_column(String(50), nullable=False)
    artifact_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    training_events_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    training_rows_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    positive_labels_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    negative_labels_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    feature_importance_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    risk_thresholds_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    limitations_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    trained_by: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class EventLocalityPrediction(Base):
    """Calibrated event-specific locality impact risk score and explanation."""

    __tablename__ = "event_locality_predictions"
    __table_args__ = (
        UniqueConstraint(
            "model_run_id",
            "flood_event_id",
            "locality_id",
            name="uq_event_locality_pred_run_event_loc",
        ),
        Index("ix_event_locality_predictions_event_score", "flood_event_id", "risk_score"),
        Index("ix_event_locality_predictions_locality", "locality_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("prediction_model_runs.id", name="fk_elp_model_run_id", ondelete="CASCADE"),
        nullable=False,
    )
    flood_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("flood_events.id", ondelete="CASCADE"),
        nullable=False,
    )
    locality_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("localities.id", ondelete="CASCADE"),
        nullable=False,
    )
    prediction_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    prediction_cutoff_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    uncertainty_interval: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    data_freshness_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    top_drivers_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    missing_data_warnings: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    evidence_references: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    explanation_summary: Mapped[str] = mapped_column(Text, nullable=False)


class HydrologicalForecast(Base):
    """Station river-level / discharge forecast with uncertainty bounds."""

    __tablename__ = "hydrological_forecasts"
    __table_args__ = (
        Index("ix_hydrological_forecasts_station_valid", "station_id", "valid_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    station_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("monitoring_stations.id", ondelete="CASCADE"),
        nullable=False,
    )
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    lead_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    predicted_level_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    predicted_discharge_cumecs: Mapped[float | None] = mapped_column(Float, nullable=True)
    lower_bound: Mapped[float | None] = mapped_column(Float, nullable=True)
    upper_bound: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_dataset: Mapped[str] = mapped_column(String(100), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(50), nullable=False)
