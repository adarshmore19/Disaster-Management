"""Create hydrometeorology and flood event provenance foundation tables.

Revision ID: 0004_hydromet_foundation
Revises: 0003_quality_features_attr
Create Date: 2026-12-30 00:00:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_hydromet_foundation"
down_revision: str | Sequence[str] | None = "0003_quality_features_attr"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "data_ingestion_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_name", sa.String(length=100), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("summary_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_data_ingestion_runs"),
        sa.UniqueConstraint("run_name", "started_at", name="uq_ingestion_run_name_time"),
    )

    op.create_table(
        "weather_observations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("data_source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("observation_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=True),
        sa.Column("raw_value_mm", sa.Float(), nullable=True),
        sa.Column("value_mm", sa.Float(), nullable=True),
        sa.Column("source_dataset", sa.String(length=100), nullable=False),
        sa.Column("grid_coverage_fraction", sa.Float(), nullable=True),
        sa.Column("quality_flag", sa.String(length=50), nullable=True),
        sa.Column("validation_status", sa.String(length=50), nullable=False),
        sa.Column("processing_version", sa.String(length=50), nullable=False),
        sa.Column("ingestion_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name="fk_weather_observations_data_source_id_data_sources",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["data_ingestion_runs.id"],
            name="fk_weather_observations_ingestion_run_id_data_ingestion_runs",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_weather_observations_locality_id_localities",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_weather_observations"),
        sa.UniqueConstraint(
            "data_source_id",
            "observation_date",
            "locality_id",
            name="uq_weather_observation_source_date_locality",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(
        "ix_weather_observations_locality_date",
        "weather_observations",
        ["locality_id", "observation_date"],
    )

    op.create_table(
        "hydrological_observations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("data_source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("monitoring_station_id", sa.Integer(), nullable=True),
        sa.Column("observation_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("measurement_type", sa.String(length=50), nullable=False),
        sa.Column("raw_value", sa.Float(), nullable=True),
        sa.Column("value", sa.Float(), nullable=True),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.Column("normalized_unit", sa.String(length=20), nullable=False),
        sa.Column("verification_status", sa.String(length=50), nullable=False),
        sa.Column("quality_flag", sa.String(length=50), nullable=True),
        sa.Column("processing_version", sa.String(length=50), nullable=False),
        sa.Column("ingestion_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name="fk_hydrological_observations_data_source_id_data_sources",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["data_ingestion_runs.id"],
            name="fk_hydro_obs_ingestion_run",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["monitoring_station_id"],
            ["monitoring_stations.id"],
            name="fk_hydro_obs_station",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_hydrological_observations"),
        sa.UniqueConstraint(
            "data_source_id",
            "monitoring_station_id",
            "observation_time",
            "measurement_type",
            name="uq_hydro_observation_source_station_time_type",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(
        "ix_hydro_observations_station_type_time",
        "hydrological_observations",
        ["monitoring_station_id", "measurement_type", "observation_time"],
    )

    op.create_table(
        "flood_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_name", sa.String(length=255), nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("district_id", sa.Integer(), nullable=True),
        sa.Column("source_record_id", sa.String(length=255), nullable=True),
        sa.Column("source_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence_confidence", sa.String(length=50), nullable=False),
        sa.Column("verification_status", sa.String(length=50), nullable=False),
        sa.Column("processing_version", sa.String(length=50), nullable=False),
        sa.Column("ingestion_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["district_id"],
            ["districts.id"],
            name="fk_flood_events_district_id_districts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["data_ingestion_runs.id"],
            name="fk_flood_events_ingestion_run_id_data_ingestion_runs",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_flood_events"),
        sa.UniqueConstraint(
            "event_name",
            "source_record_id",
            name="uq_flood_event_name_source_record",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index("ix_flood_events_district_id", "flood_events", ["district_id"])

    op.create_table(
        "flood_event_evidence",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("flood_event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_type", sa.String(length=50), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_record_id", sa.String(length=255), nullable=True),
        sa.Column("evidence_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confidence", sa.String(length=50), nullable=False),
        sa.Column("verification_status", sa.String(length=50), nullable=False),
        sa.Column("processing_version", sa.String(length=50), nullable=False),
        sa.Column("ingestion_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["flood_event_id"],
            ["flood_events.id"],
            name="fk_flood_event_evidence_flood_event_id_flood_events",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["data_ingestion_runs.id"],
            name="fk_flood_event_evidence_ingestion_run_id_data_ingestion_runs",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name="fk_flood_event_evidence_source_id_data_sources",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_flood_event_evidence"),
        sa.UniqueConstraint(
            "flood_event_id",
            "source_id",
            "source_record_id",
            name="uq_event_evidence_source",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(
        "ix_flood_event_evidence_flood_event_id",
        "flood_event_evidence",
        ["flood_event_id"],
    )

    op.create_table(
        "satellite_scenes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("data_source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("scene_id", sa.String(length=100), nullable=False),
        sa.Column("acquisition_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("orbit", sa.String(length=50), nullable=True),
        sa.Column(
            "footprint",
            geoalchemy2.types.Geometry(
                geometry_type="MULTIPOLYGON", srid=32644, spatial_index=False
            ),
            nullable=True,
        ),
        sa.Column("polarization", sa.String(length=20), nullable=True),
        sa.Column("product_type", sa.String(length=50), nullable=False),
        sa.Column("processing_status", sa.String(length=50), nullable=False),
        sa.Column("flood_extent_available", sa.Boolean(), nullable=False),
        sa.Column("processing_version", sa.String(length=50), nullable=False),
        sa.Column("ingestion_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name="fk_satellite_scenes_data_source_id_data_sources",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["data_ingestion_runs.id"],
            name="fk_satellite_scenes_ingestion_run_id_data_ingestion_runs",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_satellite_scenes"),
        sa.UniqueConstraint("data_source_id", "scene_id", name="uq_satellite_scene_source_id"),
    )
    op.create_index(
        "idx_satellite_scenes_footprint",
        "satellite_scenes",
        ["footprint"],
        postgresql_using="gist",
    )


def downgrade() -> None:
    op.drop_index("idx_satellite_scenes_footprint", table_name="satellite_scenes")
    op.drop_table("satellite_scenes")
    op.drop_index("ix_flood_event_evidence_flood_event_id", table_name="flood_event_evidence")
    op.drop_table("flood_event_evidence")
    op.drop_index("ix_flood_events_district_id", table_name="flood_events")
    op.drop_table("flood_events")
    op.drop_index("ix_hydro_observations_station_type_time", table_name="hydrological_observations")
    op.drop_table("hydrological_observations")
    op.drop_index("ix_weather_observations_locality_date", table_name="weather_observations")
    op.drop_table("weather_observations")
    op.drop_table("data_ingestion_runs")
