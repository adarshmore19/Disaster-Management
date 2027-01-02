"""Add National India multi-hazard disaster intelligence tables (EPSG:4326).

Revision ID: 0008_national_multi_hazard
Revises: 0007_phase_d1_imports_contacts
Create Date: 2027-01-02 17:10:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008_national_multi_hazard"
down_revision: str | Sequence[str] | None = "0007_phase_d1_imports_contacts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "admin_units",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("level", sa.String(length=32), nullable=False),
        sa.Column("country_iso3", sa.String(length=3), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("canonical_code", sa.String(length=128), nullable=False),
        sa.Column("lgd_code", sa.String(length=64), nullable=True),
        sa.Column("census_2011_code", sa.String(length=32), nullable=True),
        sa.Column("state_name", sa.String(length=128), nullable=True),
        sa.Column("district_name", sa.String(length=128), nullable=True),
        sa.Column("subdistrict_name", sa.String(length=128), nullable=True),
        sa.Column("alternate_names", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("local_names", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("area_sq_km", sa.Float(), nullable=True),
        sa.Column("centroid_lat", sa.Float(), nullable=True),
        sa.Column("centroid_lon", sa.Float(), nullable=True),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(
                geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False
            ),
            nullable=True,
        ),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("is_current", sa.Boolean(), nullable=False),
        sa.Column("version_tag", sa.String(length=64), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("reference_date", sa.Date(), nullable=True),
        sa.Column("pilot_district_id", sa.Integer(), nullable=True),
        sa.Column("pilot_taluka_id", sa.Integer(), nullable=True),
        sa.Column("pilot_locality_id", sa.Integer(), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["parent_id"], ["admin_units.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_id"], ["data_sources.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["pilot_district_id"], ["districts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["pilot_taluka_id"], ["talukas.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["pilot_locality_id"], ["localities.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_admin_units"),
        sa.UniqueConstraint(
            "country_iso3",
            "level",
            "canonical_code",
            "version_tag",
            name="uq_admin_units_canonical_version",
        ),
    )
    op.create_index("ix_admin_units_parent_id", "admin_units", ["parent_id"])
    op.create_index("ix_admin_units_level", "admin_units", ["level"])
    op.create_index("ix_admin_units_country_iso3", "admin_units", ["country_iso3"])
    op.create_index("ix_admin_units_canonical_code", "admin_units", ["canonical_code"])
    op.create_index("ix_admin_units_lgd_code", "admin_units", ["lgd_code"])
    op.create_index("ix_admin_units_census_2011_code", "admin_units", ["census_2011_code"])
    op.create_index("ix_admin_units_state_name", "admin_units", ["state_name"])
    op.create_index("ix_admin_units_district_name", "admin_units", ["district_name"])
    op.create_index("ix_admin_units_name_lower", "admin_units", ["name"])
    op.create_index("ix_admin_units_level_state", "admin_units", ["level", "state_name"])
    op.create_index("idx_admin_units_geom", "admin_units", ["geom"], postgresql_using="gist")

    op.create_table(
        "admin_boundary_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("admin_unit_id", sa.Integer(), nullable=False),
        sa.Column("predecessor_unit_id", sa.Integer(), nullable=True),
        sa.Column("change_type", sa.String(length=32), nullable=False),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("reference_note", sa.Text(), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["admin_unit_id"], ["admin_units.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["predecessor_unit_id"], ["admin_units.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_id"], ["data_sources.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_admin_boundary_versions"),
    )
    op.create_index(
        "ix_admin_boundary_versions_admin_unit_id", "admin_boundary_versions", ["admin_unit_id"]
    )

    op.create_table(
        "hazard_taxonomy",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("parent_category", sa.String(length=64), nullable=False),
        sa.Column("subtype_name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("relevant_regions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("data_requirements", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("historical_datasets", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("prediction_readiness", sa.String(length=48), nullable=False),
        sa.Column("source_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_hazard_taxonomy"),
    )
    op.create_index("ix_hazard_taxonomy_parent_category", "hazard_taxonomy", ["parent_category"])

    op.create_table(
        "national_dataset_registry",
        sa.Column("id", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("scope", sa.String(length=24), nullable=False),
        sa.Column("publisher", sa.String(length=200), nullable=False),
        sa.Column("access_method", sa.String(length=160), nullable=False),
        sa.Column("coverage", sa.String(length=200), nullable=False),
        sa.Column("historical_period", sa.String(length=120), nullable=False),
        sa.Column("spatial_resolution", sa.String(length=120), nullable=False),
        sa.Column("granularity", sa.String(length=120), nullable=False),
        sa.Column("license", sa.String(length=200), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("restrictions", sa.Text(), nullable=True),
        sa.Column("data_quality_notes", sa.Text(), nullable=False),
        sa.Column("integration_status", sa.String(length=32), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("data_source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["data_source_id"], ["data_sources.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_national_dataset_registry"),
    )
    op.create_index(
        "ix_national_dataset_registry_scope", "national_dataset_registry", ["scope"]
    )
    op.create_index(
        "ix_national_dataset_registry_integration_status",
        "national_dataset_registry",
        ["integration_status"],
    )

    op.create_table(
        "historical_ingestion_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_name", sa.String(length=160), nullable=False),
        sa.Column("source_format", sa.String(length=24), nullable=False),
        sa.Column("pipeline_stage", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("file_checksum_sha256", sa.String(length=64), nullable=True),
        sa.Column("total_records", sa.Integer(), nullable=False),
        sa.Column("inserted_records", sa.Integer(), nullable=False),
        sa.Column("deduplicated_records", sa.Integer(), nullable=False),
        sa.Column("conflict_records", sa.Integer(), nullable=False),
        sa.Column("invalid_records", sa.Integer(), nullable=False),
        sa.Column(
            "validation_errors_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "normalized_preview_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("initiated_by", sa.String(length=120), nullable=False),
        sa.Column("approved_by", sa.String(length=120), nullable=True),
        sa.Column("rolled_back_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_test_data", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_historical_ingestion_jobs"),
    )

    op.create_table(
        "historical_disasters",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_code", sa.String(length=160), nullable=False),
        sa.Column("event_name", sa.String(length=300), nullable=False),
        sa.Column("hazard_id", sa.String(length=64), nullable=False),
        sa.Column("hazard_category", sa.String(length=64), nullable=False),
        sa.Column("hazard_subtype", sa.String(length=128), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("date_precision", sa.String(length=24), nullable=False),
        sa.Column("country_iso3", sa.String(length=3), nullable=False),
        sa.Column("primary_admin_unit_id", sa.Integer(), nullable=True),
        sa.Column("state_name", sa.String(length=128), nullable=True),
        sa.Column("district_name", sa.String(length=128), nullable=True),
        sa.Column("subdistrict_name", sa.String(length=128), nullable=True),
        sa.Column("village_name", sa.String(length=200), nullable=True),
        sa.Column("location_accuracy", sa.String(length=48), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column(
            "point_geom",
            geoalchemy2.types.Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=True,
        ),
        sa.Column(
            "footprint_geom",
            geoalchemy2.types.Geometry(geometry_type="GEOMETRY", srid=4326, spatial_index=False),
            nullable=True,
        ),
        sa.Column(
            "affected_areas_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("original_source_severity", sa.String(length=160), nullable=True),
        sa.Column("deaths", sa.Integer(), nullable=True),
        sa.Column("injuries", sa.Integer(), nullable=True),
        sa.Column("missing_persons", sa.Integer(), nullable=True),
        sa.Column("displaced_population", sa.Integer(), nullable=True),
        sa.Column("affected_households", sa.Integer(), nullable=True),
        sa.Column("affected_villages", sa.Integer(), nullable=True),
        sa.Column("building_damage", sa.String(length=200), nullable=True),
        sa.Column("road_damage", sa.String(length=200), nullable=True),
        sa.Column("bridge_damage", sa.String(length=200), nullable=True),
        sa.Column("infrastructure_damage", sa.Text(), nullable=True),
        sa.Column("agricultural_damage_ha", sa.Float(), nullable=True),
        sa.Column("livestock_losses", sa.Integer(), nullable=True),
        sa.Column("economic_loss_usd_thousands", sa.Float(), nullable=True),
        sa.Column("primary_source_org", sa.String(length=200), nullable=False),
        sa.Column("primary_source_url", sa.Text(), nullable=True),
        sa.Column("source_publication_date", sa.Date(), nullable=True),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("confidence_level", sa.String(length=32), nullable=False),
        sa.Column("conflicting_reports_flag", sa.Boolean(), nullable=False),
        sa.Column("data_limitations", sa.Text(), nullable=True),
        sa.Column("is_historical", sa.Boolean(), nullable=False),
        sa.Column("is_test_data", sa.Boolean(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("deaths IS NULL OR deaths >= 0", name="ck_hist_deaths_nonneg"),
        sa.CheckConstraint("injuries IS NULL OR injuries >= 0", name="ck_hist_injuries_nonneg"),
        sa.CheckConstraint(
            "missing_persons IS NULL OR missing_persons >= 0", name="ck_hist_missing_nonneg"
        ),
        sa.ForeignKeyConstraint(["hazard_id"], ["hazard_taxonomy.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["primary_admin_unit_id"], ["admin_units.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_historical_disasters"),
        sa.UniqueConstraint("event_code", name="uq_historical_disasters_event_code"),
    )
    op.create_index("ix_historical_disasters_hazard_id", "historical_disasters", ["hazard_id"])
    op.create_index(
        "ix_historical_disasters_hazard_category", "historical_disasters", ["hazard_category"]
    )
    op.create_index("ix_historical_disasters_start_date", "historical_disasters", ["start_date"])
    op.create_index(
        "ix_historical_disasters_primary_admin_unit_id",
        "historical_disasters",
        ["primary_admin_unit_id"],
    )
    op.create_index("ix_historical_disasters_state_name", "historical_disasters", ["state_name"])
    op.create_index(
        "ix_historical_disasters_district_name", "historical_disasters", ["district_name"]
    )
    op.create_index(
        "ix_historical_disasters_location_accuracy", "historical_disasters", ["location_accuracy"]
    )
    op.create_index("ix_historical_disasters_severity", "historical_disasters", ["severity"])
    op.create_index(
        "ix_historical_disasters_verification_status",
        "historical_disasters",
        ["verification_status"],
    )
    op.create_index(
        "ix_historical_disasters_hazard_cat",
        "historical_disasters",
        ["hazard_category", "start_date"],
    )
    op.create_index(
        "ix_historical_disasters_state_year",
        "historical_disasters",
        ["state_name", "start_date"],
    )
    op.create_index(
        "idx_historical_disasters_point_geom",
        "historical_disasters",
        ["point_geom"],
        postgresql_using="gist",
    )
    op.create_index(
        "idx_historical_disasters_footprint_geom",
        "historical_disasters",
        ["footprint_geom"],
        postgresql_using="gist",
    )

    op.create_table(
        "historical_disaster_attributions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("disaster_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("admin_unit_id", sa.Integer(), nullable=False),
        sa.Column("attribution_level", sa.String(length=32), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["disaster_id"], ["historical_disasters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["admin_unit_id"], ["admin_units.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_historical_disaster_attributions"),
        sa.UniqueConstraint("disaster_id", "admin_unit_id", name="uq_disaster_admin_unit"),
    )
    op.create_index(
        "ix_historical_disaster_attributions_disaster_id",
        "historical_disaster_attributions",
        ["disaster_id"],
    )
    op.create_index(
        "ix_historical_disaster_attributions_admin_unit_id",
        "historical_disaster_attributions",
        ["admin_unit_id"],
    )

    op.create_table(
        "historical_disaster_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("disaster_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ingestion_job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_org", sa.String(length=200), nullable=False),
        sa.Column("source_event_ref", sa.String(length=200), nullable=False),
        sa.Column("source_url_or_doi", sa.Text(), nullable=True),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("reported_deaths", sa.Integer(), nullable=True),
        sa.Column("reported_severity", sa.String(length=120), nullable=True),
        sa.Column("conflict_notes", sa.Text(), nullable=True),
        sa.Column("raw_payload_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["disaster_id"], ["historical_disasters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["ingestion_job_id"], ["historical_ingestion_jobs.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_historical_disaster_sources"),
        sa.UniqueConstraint("source_org", "source_event_ref", name="uq_disaster_source_ref"),
    )
    op.create_index(
        "ix_historical_disaster_sources_disaster_id",
        "historical_disaster_sources",
        ["disaster_id"],
    )

    op.create_table(
        "historical_verification_reviews",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("disaster_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reviewer_id", sa.String(length=120), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=False),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("confidence_level", sa.String(length=32), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["disaster_id"], ["historical_disasters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_historical_verification_reviews"),
    )
    op.create_index(
        "ix_historical_verification_reviews_disaster_id",
        "historical_verification_reviews",
        ["disaster_id"],
    )

    op.create_table(
        "hazard_model_registry",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("hazard_category", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("readiness_state", sa.String(length=48), nullable=False),
        sa.Column("modeling_approach", sa.Text(), nullable=False),
        sa.Column("required_inputs", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("available_inputs", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("missing_blockers", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("validation_strategy", sa.Text(), nullable=False),
        sa.Column("metrics_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("limitations", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_hazard_model_registry"),
    )
    op.create_index(
        "ix_hazard_model_registry_readiness_state", "hazard_model_registry", ["readiness_state"]
    )

    op.create_table(
        "national_digital_twin_layers",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("layer_group", sa.String(length=48), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("hazard_scope", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=200), nullable=False),
        sa.Column("resolution", sa.String(length=120), nullable=False),
        sa.Column("reference_date", sa.String(length=64), nullable=False),
        sa.Column("processing_method", sa.Text(), nullable=False),
        sa.Column("coverage", sa.String(length=200), nullable=False),
        sa.Column("limitations", sa.Text(), nullable=False),
        sa.Column("readiness", sa.String(length=48), nullable=False),
        sa.Column("is_live_simulation", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_national_digital_twin_layers"),
    )
    op.create_index(
        "ix_national_digital_twin_layers_layer_group",
        "national_digital_twin_layers",
        ["layer_group"],
    )
    op.create_index(
        "ix_national_digital_twin_layers_readiness",
        "national_digital_twin_layers",
        ["readiness"],
    )


def downgrade() -> None:
    op.drop_table("national_digital_twin_layers")
    op.drop_table("hazard_model_registry")
    op.drop_table("historical_verification_reviews")
    op.drop_table("historical_disaster_sources")
    op.drop_table("historical_disaster_attributions")
    op.drop_table("historical_disasters")
    op.drop_table("historical_ingestion_jobs")
    op.drop_table("national_dataset_registry")
    op.drop_table("hazard_taxonomy")
    op.drop_table("admin_boundary_versions")
    op.drop_table("admin_units")

