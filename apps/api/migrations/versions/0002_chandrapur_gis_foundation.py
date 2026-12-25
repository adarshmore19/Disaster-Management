"""Create data_sources and Chandrapur PostGIS GIS foundation tables.

Revision ID: 0002_chandrapur_gis_foundation
Revises: 0001_enable_postgis
Create Date: 2026-12-25 00:10:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_chandrapur_gis_foundation"
down_revision: str | Sequence[str] | None = "0001_enable_postgis"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "data_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=200), nullable=False),
        sa.Column("dataset_name", sa.String(length=255), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("downloaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("retrieval_method", sa.String(length=100), nullable=False),
        sa.Column("license", sa.String(length=255), nullable=False),
        sa.Column("source_crs", sa.String(length=64), nullable=True),
        sa.Column("target_crs", sa.String(length=64), nullable=True),
        sa.Column("dataset_version", sa.String(length=100), nullable=True),
        sa.Column("file_checksum", sa.String(length=128), nullable=False),
        sa.Column("geographic_coverage", sa.String(length=255), nullable=False),
        sa.Column("temporal_coverage", sa.String(length=255), nullable=True),
        sa.Column("validation_status", sa.String(length=64), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_data_sources"),
        sa.UniqueConstraint(
            "provider",
            "dataset_name",
            "file_checksum",
            name="uq_data_sources_provider_dataset_checksum",
        ),
    )

    op.create_table(
        "districts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("state_name", sa.String(length=128), nullable=False),
        sa.Column("census_2011_code", sa.String(length=32), nullable=True),
        sa.Column("lgd_code", sa.String(length=32), nullable=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("area_sq_km", sa.Float(), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(
                geometry_type="MULTIPOLYGON", srid=32644, spatial_index=False
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"], ["data_sources.id"], name="fk_districts_source_id_data_sources",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_districts"),
        sa.UniqueConstraint("census_2011_code", name="uq_districts_census_2011_code"),
        sa.UniqueConstraint("lgd_code", name="uq_districts_lgd_code"),
    )
    op.create_index("idx_districts_geom", "districts", ["geom"], postgresql_using="gist")

    op.create_table(
        "talukas",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("district_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("census_2011_code", sa.String(length=32), nullable=True),
        sa.Column("lgd_code", sa.String(length=32), nullable=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("area_sq_km", sa.Float(), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(
                geometry_type="MULTIPOLYGON", srid=32644, spatial_index=False
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["district_id"], ["districts.id"], name="fk_talukas_district_id_districts",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["data_sources.id"], name="fk_talukas_source_id_data_sources",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_talukas"),
        sa.UniqueConstraint("district_id", "census_2011_code", name="uq_talukas_district_census"),
    )
    op.create_index("ix_talukas_district_id", "talukas", ["district_id"])
    op.create_index("idx_talukas_geom", "talukas", ["geom"], postgresql_using="gist")

    op.create_table(
        "localities",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("district_id", sa.Integer(), nullable=False),
        sa.Column("taluka_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("locality_type", sa.String(length=32), nullable=False),
        sa.Column("census_2011_code", sa.String(length=32), nullable=True),
        sa.Column("census_2001_code", sa.String(length=32), nullable=True),
        sa.Column("lgd_code", sa.String(length=32), nullable=True),
        sa.Column("sub_district_name", sa.String(length=128), nullable=True),
        sa.Column("source_record_id", sa.String(length=128), nullable=False),
        sa.Column("reconciliation_status", sa.String(length=64), nullable=False),
        sa.Column("is_duplicate_name_in_taluka", sa.Boolean(), nullable=False),
        sa.Column("is_geometry_repaired", sa.Boolean(), nullable=False),
        sa.Column("geometry_repair_note", sa.Text(), nullable=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("area_sq_km", sa.Float(), nullable=False),
        sa.Column("centroid_lat", sa.Float(), nullable=False),
        sa.Column("centroid_lon", sa.Float(), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(
                geometry_type="MULTIPOLYGON", srid=32644, spatial_index=False
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["district_id"], ["districts.id"], name="fk_localities_district_id_districts",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["data_sources.id"], name="fk_localities_source_id_data_sources",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["taluka_id"], ["talukas.id"], name="fk_localities_taluka_id_talukas",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_localities"),
        sa.UniqueConstraint("source_id", "source_record_id", name="uq_localities_source_record"),
    )
    op.create_index("ix_localities_district_id", "localities", ["district_id"])
    op.create_index("ix_localities_taluka_id", "localities", ["taluka_id"])
    op.create_index("ix_localities_census_2011_code", "localities", ["census_2011_code"])
    op.create_index("ix_localities_lgd_code", "localities", ["lgd_code"])
    op.create_index("ix_localities_name_lower", "localities", ["name"])
    op.create_index("idx_localities_geom", "localities", ["geom"], postgresql_using="gist")

    op.create_table(
        "river_segments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_river_id", sa.String(length=64), nullable=False),
        sa.Column("main_river_id", sa.String(length=64), nullable=True),
        sa.Column("next_down_id", sa.String(length=64), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=True),
        sa.Column("river_order", sa.Integer(), nullable=True),
        sa.Column("stream_order_type", sa.String(length=64), nullable=True),
        sa.Column("length_km", sa.Float(), nullable=True),
        sa.Column("catchment_sq_km", sa.Float(), nullable=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("is_geometry_repaired", sa.Boolean(), nullable=False),
        sa.Column("geometry_repair_note", sa.Text(), nullable=True),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(
                geometry_type="MULTILINESTRING", srid=32644, spatial_index=False
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"], ["data_sources.id"], name="fk_river_segments_source_id_data_sources",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_river_segments"),
        sa.UniqueConstraint("source_id", "source_river_id", name="uq_river_segments_source_river"),
    )
    op.create_index("ix_river_segments_source_river_id", "river_segments", ["source_river_id"])
    op.create_index("ix_river_segments_river_order", "river_segments", ["river_order"])
    op.create_index(
        "idx_river_segments_geom", "river_segments", ["geom"], postgresql_using="gist"
    )

    op.create_table(
        "monitoring_stations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("station_code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("river_name", sa.String(length=128), nullable=False),
        sa.Column("basin_name", sa.String(length=128), nullable=False),
        sa.Column("station_type", sa.String(length=64), nullable=False),
        sa.Column("verification_status", sa.String(length=64), nullable=False),
        sa.Column("is_inside_chandrapur", sa.Boolean(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("warning_level_m", sa.Float(), nullable=True),
        sa.Column("danger_level_m", sa.Float(), nullable=True),
        sa.Column("high_flood_level_m", sa.Float(), nullable=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provenance_note", sa.Text(), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(geometry_type="POINT", srid=32644, spatial_index=False),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name="fk_monitoring_stations_source_id_data_sources",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_monitoring_stations"),
        sa.UniqueConstraint("station_code", name="uq_monitoring_stations_station_code"),
    )
    op.create_index(
        "idx_monitoring_stations_geom", "monitoring_stations", ["geom"], postgresql_using="gist"
    )

    op.create_table(
        "raster_datasets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dataset_kind", sa.String(length=64), nullable=False),
        sa.Column("tile_id", sa.String(length=128), nullable=False),
        sa.Column("raw_file_path", sa.Text(), nullable=False),
        sa.Column("processed_file_path", sa.Text(), nullable=True),
        sa.Column("source_crs", sa.String(length=64), nullable=False),
        sa.Column("target_crs", sa.String(length=64), nullable=False),
        sa.Column("resolution_m", sa.Float(), nullable=False),
        sa.Column("nodata_value", sa.Float(), nullable=True),
        sa.Column("acquisition_date", sa.String(length=64), nullable=True),
        sa.Column("processing_history", sa.Text(), nullable=False),
        sa.Column("bounds_4326", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(geometry_type="POLYGON", srid=32644, spatial_index=False),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"], ["data_sources.id"], name="fk_raster_datasets_source_id_data_sources",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_raster_datasets"),
        sa.UniqueConstraint("source_id", "tile_id", name="uq_raster_datasets_source_tile"),
    )
    op.create_index("ix_raster_datasets_dataset_kind", "raster_datasets", ["dataset_kind"])
    op.create_index(
        "idx_raster_datasets_geom", "raster_datasets", ["geom"], postgresql_using="gist"
    )


def downgrade() -> None:
    op.drop_table("raster_datasets")
    op.drop_table("monitoring_stations")
    op.drop_table("river_segments")
    op.drop_table("localities")
    op.drop_table("talukas")
    op.drop_table("districts")
    op.drop_table("data_sources")
