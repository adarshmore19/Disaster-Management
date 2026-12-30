"""Create prediction, ground-truth label, forecast, and digital twin scenario tables.

Revision ID: 0005_pred_digital_twin
Revises: 0004_hydromet_foundation
Create Date: 2026-12-30 20:10:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_pred_digital_twin"
down_revision: str | Sequence[str] | None = "0004_hydromet_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "locality_flood_labels",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("flood_event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=False),
        sa.Column("label_status", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.String(length=32), nullable=False),
        sa.Column("evidence_type", sa.String(length=64), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("evidence_reference", sa.Text(), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["flood_event_id"],
            ["flood_events.id"],
            name="fk_locality_flood_labels_flood_event_id_flood_events",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_locality_flood_labels_locality_id_localities",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name="fk_locality_flood_labels_source_id_data_sources",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_locality_flood_labels"),
        sa.UniqueConstraint(
            "flood_event_id",
            "locality_id",
            name="uq_locality_flood_labels_event_locality",
        ),
    )
    op.create_index(
        "ix_locality_flood_labels_event_status",
        "locality_flood_labels",
        ["flood_event_id", "label_status"],
    )
    op.create_index(
        "ix_locality_flood_labels_locality",
        "locality_flood_labels",
        ["locality_id"],
    )

    op.create_table(
        "prediction_model_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("model_family", sa.String(length=50), nullable=False),
        sa.Column("model_version", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("dataset_kind", sa.String(length=40), nullable=False),
        sa.Column("split_strategy", sa.String(length=50), nullable=False),
        sa.Column("feature_schema_version", sa.String(length=50), nullable=False),
        sa.Column("artifact_ref", sa.String(length=255), nullable=True),
        sa.Column("training_events_count", sa.Integer(), nullable=False),
        sa.Column("training_rows_count", sa.Integer(), nullable=False),
        sa.Column("positive_labels_count", sa.Integer(), nullable=False),
        sa.Column("negative_labels_count", sa.Integer(), nullable=False),
        sa.Column("metrics_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "feature_importance_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("risk_thresholds_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("limitations_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("trained_by", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_prediction_model_runs"),
    )
    op.create_index(
        "ix_prediction_model_runs_status_created",
        "prediction_model_runs",
        ["status", "created_at"],
    )
    op.create_index(
        "ix_prediction_model_runs_dataset_kind",
        "prediction_model_runs",
        ["dataset_kind"],
    )

    op.create_table(
        "event_locality_predictions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("flood_event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=False),
        sa.Column("prediction_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("prediction_cutoff_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=False),
        sa.Column("risk_category", sa.String(length=32), nullable=False),
        sa.Column("confidence_tier", sa.String(length=32), nullable=False),
        sa.Column("uncertainty_interval", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("data_freshness_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("top_drivers_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("missing_data_warnings", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation_summary", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["model_run_id"],
            ["prediction_model_runs.id"],
            name="fk_elp_model_run_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["flood_event_id"],
            ["flood_events.id"],
            name="fk_event_locality_predictions_flood_event_id_flood_events",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_event_locality_predictions_locality_id_localities",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_event_locality_predictions"),
        sa.UniqueConstraint(
            "model_run_id",
            "flood_event_id",
            "locality_id",
            name="uq_event_locality_pred_run_event_loc",
        ),
    )
    op.create_index(
        "ix_event_locality_predictions_event_score",
        "event_locality_predictions",
        ["flood_event_id", "risk_score"],
    )
    op.create_index(
        "ix_event_locality_predictions_locality",
        "event_locality_predictions",
        ["locality_id"],
    )

    op.create_table(
        "hydrological_forecasts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("station_id", sa.Integer(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lead_hours", sa.Integer(), nullable=False),
        sa.Column("predicted_level_m", sa.Float(), nullable=True),
        sa.Column("predicted_discharge_cumecs", sa.Float(), nullable=True),
        sa.Column("lower_bound", sa.Float(), nullable=True),
        sa.Column("upper_bound", sa.Float(), nullable=True),
        sa.Column("source_dataset", sa.String(length=100), nullable=False),
        sa.Column("verification_status", sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(
            ["station_id"],
            ["monitoring_stations.id"],
            name="fk_hydrological_forecasts_station_id_monitoring_stations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_hydrological_forecasts"),
    )
    op.create_index(
        "ix_hydrological_forecasts_station_valid",
        "hydrological_forecasts",
        ["station_id", "valid_at"],
    )

    op.create_table(
        "digital_twin_simulation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("flood_event_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("scenario_name", sa.String(length=120), nullable=False),
        sa.Column("simulation_kind", sa.String(length=64), nullable=False),
        sa.Column("engine_name", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=48), nullable=False),
        sa.Column("parameters_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("summary_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("limitations_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["flood_event_id"],
            ["flood_events.id"],
            name="fk_digital_twin_sim_runs_flood_event_id_flood_events",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_digital_twin_simulation_runs"),
    )
    op.create_index(
        "ix_digital_twin_sim_runs_event_created",
        "digital_twin_simulation_runs",
        ["flood_event_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_digital_twin_sim_runs_event_created", table_name="digital_twin_simulation_runs"
    )
    op.drop_table("digital_twin_simulation_runs")
    op.drop_index("ix_hydrological_forecasts_station_valid", table_name="hydrological_forecasts")
    op.drop_table("hydrological_forecasts")
    op.drop_index("ix_event_locality_predictions_locality", table_name="event_locality_predictions")
    op.drop_index(
        "ix_event_locality_predictions_event_score", table_name="event_locality_predictions"
    )
    op.drop_table("event_locality_predictions")
    op.drop_index("ix_prediction_model_runs_dataset_kind", table_name="prediction_model_runs")
    op.drop_index("ix_prediction_model_runs_status_created", table_name="prediction_model_runs")
    op.drop_table("prediction_model_runs")
    op.drop_index("ix_locality_flood_labels_locality", table_name="locality_flood_labels")
    op.drop_index("ix_locality_flood_labels_event_status", table_name="locality_flood_labels")
    op.drop_table("locality_flood_labels")
