"""Add Phase D.1 test isolation flags, import batches, and control room contacts.

Revision ID: 0007_phase_d1_imports_contacts
Revises: 0006_phase_d_ops_rbac
Create Date: 2026-12-30 22:50:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_phase_d1_imports_contacts"
down_revision: str | Sequence[str] | None = "0006_phase_d_ops_rbac"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for tbl in ("incidents", "shelters", "response_resources", "road_closures"):
        op.add_column(
            tbl,
            sa.Column(
                "is_test_data",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("false"),
            ),
        )

    op.create_table(
        "operational_import_batches",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category", sa.String(length=48), nullable=False),
        sa.Column("source_format", sa.String(length=16), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("file_checksum_sha256", sa.String(length=64), nullable=False),
        sa.Column("source_organization", sa.String(length=160), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("input_crs", sa.String(length=32), nullable=False),
        sa.Column("is_test_data", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("total_rows", sa.Integer(), nullable=False),
        sa.Column("valid_rows", sa.Integer(), nullable=False),
        sa.Column("invalid_rows", sa.Integer(), nullable=False),
        sa.Column("duplicate_rows", sa.Integer(), nullable=False),
        sa.Column(
            "validation_errors_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "duplicate_details_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "normalized_rows_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("uploaded_by", sa.String(length=120), nullable=False),
        sa.Column("approved_by", sa.String(length=120), nullable=True),
        sa.Column("approval_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "total_rows >= 0 AND valid_rows >= 0 AND invalid_rows >= 0",
            name="ck_operational_import_batches_import_batches_counts_nonneg",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_operational_import_batches"),
    )
    op.create_index(
        "ix_import_batches_cat_status",
        "operational_import_batches",
        ["category", "status"],
    )

    op.create_table(
        "control_room_contacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization", sa.String(length=160), nullable=False),
        sa.Column("role_title", sa.String(length=160), nullable=False),
        sa.Column("contact_name", sa.String(length=120), nullable=True),
        sa.Column("phone_number", sa.String(length=48), nullable=True),
        sa.Column("alternate_phone", sa.String(length=48), nullable=True),
        sa.Column("email", sa.String(length=160), nullable=True),
        sa.Column("taluka_scope", sa.String(length=120), nullable=True),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("source_dataset", sa.String(length=120), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_test_data", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_control_room_contacts"),
    )
    op.create_index(
        "ix_control_room_contacts_verif_active",
        "control_room_contacts",
        ["verification_status", "is_active"],
    )


def downgrade() -> None:
    op.drop_index("ix_control_room_contacts_verif_active", table_name="control_room_contacts")
    op.drop_table("control_room_contacts")
    op.drop_index("ix_import_batches_cat_status", table_name="operational_import_batches")
    op.drop_table("operational_import_batches")
    for tbl in ("road_closures", "response_resources", "shelters", "incidents"):
        op.drop_column(tbl, "is_test_data")
