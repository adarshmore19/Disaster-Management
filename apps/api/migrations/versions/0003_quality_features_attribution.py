"""Add river attribution, station quality fields, LGD decisions, and locality_features.

Revision ID: 0003_quality_features_attr
Revises: 0002_chandrapur_gis_foundation
Create Date: 2026-12-25 07:30:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_quality_features_attr"
down_revision: str | Sequence[str] | None = "0002_chandrapur_gis_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("river_segments", sa.Column("river_system", sa.String(length=64), nullable=True))
    op.add_column(
        "river_segments",
        sa.Column(
            "river_role",
            sa.String(length=32),
            nullable=False,
            server_default="unclassified",
        ),
    )
    op.add_column(
        "river_segments",
        sa.Column(
            "attribution_confidence",
            sa.String(length=32),
            nullable=False,
            server_default="unclassified",
        ),
    )
    op.add_column(
        "river_segments",
        sa.Column("attribution_method", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "river_segments",
        sa.Column("attribution_provenance", sa.Text(), nullable=True),
    )
    op.add_column(
        "river_segments",
        sa.Column(
            "hydrological_scope",
            sa.String(length=32),
            nullable=False,
            server_default="chandrapur_local",
        ),
    )
    op.create_index("ix_river_segments_river_system", "river_segments", ["river_system"])

    op.add_column(
        "monitoring_stations", sa.Column("admin_district", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "monitoring_stations", sa.Column("source_crs", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "monitoring_stations",
        sa.Column(
            "historical_data_availability",
            sa.Text(),
            nullable=False,
            server_default="Unverified",
        ),
    )
    op.add_column(
        "monitoring_stations",
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "lgd_reconciliation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("lgd_reference_status", sa.String(length=64), nullable=False),
        sa.Column("lgd_file_name", sa.String(length=255), nullable=True),
        sa.Column("lgd_file_checksum", sa.String(length=128), nullable=True),
        sa.Column("total_localities", sa.Integer(), nullable=False),
        sa.Column("lgd_total_rows", sa.Integer(), nullable=True),
        sa.Column("exact_matches", sa.Integer(), nullable=False),
        sa.Column("probable_matches", sa.Integer(), nullable=False),
        sa.Column("ambiguous_matches", sa.Integer(), nullable=False),
        sa.Column("unmatched_localities", sa.Integer(), nullable=False),
        sa.Column("unmatched_lgd", sa.Integer(), nullable=False),
        sa.Column("report_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_by", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_lgd_reconciliation_runs"),
    )

    op.create_table(
        "lgd_reconciliation_decisions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=False),
        sa.Column("match_category", sa.String(length=32), nullable=False),
        sa.Column("candidate_lgd_code", sa.String(length=32), nullable=True),
        sa.Column("candidate_village_name", sa.String(length=200), nullable=True),
        sa.Column("candidate_sub_district", sa.String(length=128), nullable=True),
        sa.Column("matching_rule", sa.String(length=128), nullable=False),
        sa.Column("decision_status", sa.String(length=32), nullable=False),
        sa.Column("decided_by", sa.String(length=128), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_lgd_reconciliation_decisions_locality_id_localities",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["lgd_reconciliation_runs.id"],
            name="fk_lgd_reconciliation_decisions_run_id_lgd_reconciliation_runs",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_lgd_reconciliation_decisions"),
    )
    op.create_index(
        "ix_lgd_reconciliation_decisions_run_id", "lgd_reconciliation_decisions", ["run_id"]
    )
    op.create_index(
        "ix_lgd_reconciliation_decisions_locality_id",
        "lgd_reconciliation_decisions",
        ["locality_id"],
    )

    op.create_table(
        "locality_features",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=False),
        sa.Column("feature_name", sa.String(length=100), nullable=False),
        sa.Column("feature_value", sa.Float(), nullable=True),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column("source_dataset", sa.String(length=200), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("processing_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processing_version", sa.String(length=64), nullable=False),
        sa.Column("validity_status", sa.String(length=32), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_locality_features_locality_id_localities",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name="fk_locality_features_source_id_data_sources",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_locality_features"),
        sa.UniqueConstraint(
            "locality_id",
            "feature_name",
            "processing_version",
            name="uq_locality_features_loc_name_ver",
        ),
    )
    op.create_index("ix_locality_features_locality_id", "locality_features", ["locality_id"])
    op.create_index("ix_locality_features_feature_name", "locality_features", ["feature_name"])


def downgrade() -> None:
    op.drop_table("locality_features")
    op.drop_table("lgd_reconciliation_decisions")
    op.drop_table("lgd_reconciliation_runs")
    op.drop_column("monitoring_stations", "last_verified_at")
    op.drop_column("monitoring_stations", "historical_data_availability")
    op.drop_column("monitoring_stations", "source_crs")
    op.drop_column("monitoring_stations", "admin_district")
    op.drop_index("ix_river_segments_river_system", table_name="river_segments")
    op.drop_column("river_segments", "hydrological_scope")
    op.drop_column("river_segments", "attribution_provenance")
    op.drop_column("river_segments", "attribution_method")
    op.drop_column("river_segments", "attribution_confidence")
    op.drop_column("river_segments", "river_role")
    op.drop_column("river_segments", "river_system")
