"""Add authentic evidence imagery table for historical disasters.

Revision ID: 0009_historical_disaster_images
Revises: 0008_national_multi_hazard
Create Date: 2027-01-02 18:20:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009_historical_disaster_images"
down_revision: str | Sequence[str] | None = "0008_national_multi_hazard"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "historical_disaster_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("disaster_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("local_asset_path", sa.Text(), nullable=True),
        sa.Column("thumbnail_path", sa.Text(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_page_url", sa.Text(), nullable=True),
        sa.Column("original_source", sa.String(length=255), nullable=False),
        sa.Column("publisher", sa.String(length=200), nullable=False),
        sa.Column("caption", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("image_type", sa.String(length=64), nullable=False),
        sa.Column("capture_date", sa.Date(), nullable=True),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("geographic_association", sa.String(length=200), nullable=True),
        sa.Column("license", sa.String(length=160), nullable=False),
        sa.Column("attribution", sa.String(length=255), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("evidence_classification", sa.String(length=32), nullable=False),
        sa.Column("evidence_confidence", sa.String(length=24), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("is_broken", sa.Boolean(), nullable=False),
        sa.Column("verified_by", sa.String(length=120), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("is_test_data", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["disaster_id"],
            ["historical_disasters.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("disaster_id", "sha256", name="uq_disaster_image_sha256"),
    )
    op.create_index(
        "ix_historical_disaster_images_disaster_id",
        "historical_disaster_images",
        ["disaster_id"],
        unique=False,
    )
    op.create_index(
        "ix_historical_disaster_images_verification_status",
        "historical_disaster_images",
        ["verification_status"],
        unique=False,
    )
    op.create_index(
        "ix_historical_disaster_images_evidence_classification",
        "historical_disaster_images",
        ["evidence_classification"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_historical_disaster_images_evidence_classification",
        table_name="historical_disaster_images",
    )
    op.drop_index(
        "ix_historical_disaster_images_verification_status",
        table_name="historical_disaster_images",
    )
    op.drop_index(
        "ix_historical_disaster_images_disaster_id",
        table_name="historical_disaster_images",
    )
    op.drop_table("historical_disaster_images")

