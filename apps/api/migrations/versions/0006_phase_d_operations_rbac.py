"""Create Phase D RBAC, sessions, incidents, shelters, resources, closures, and audit log.

Revision ID: 0006_phase_d_ops_rbac
Revises: 0005_pred_digital_twin
Create Date: 2026-12-30 22:15:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006_phase_d_ops_rbac"
down_revision: str | Sequence[str] | None = "0005_pred_digital_twin"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("email", sa.String(length=160), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("role", sa.String(length=40), nullable=False),
        sa.Column("organization", sa.String(length=120), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_user_accounts"),
        sa.UniqueConstraint("email", name="uq_user_accounts_email"),
        sa.UniqueConstraint("username", name="uq_user_accounts_username"),
    )
    op.create_index("ix_user_accounts_role_active", "user_accounts", ["role", "is_active"])

    op.create_table(
        "user_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("csrf_token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_ip", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user_accounts.id"],
            name="fk_user_sessions_user_id_user_accounts",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_user_sessions"),
        sa.UniqueConstraint("token_hash", name="uq_user_sessions_token_hash"),
    )
    op.create_index("ix_user_sessions_user_expires", "user_sessions", ["user_id", "expires_at"])

    op.create_table(
        "audit_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_id", sa.String(length=120), nullable=False),
        sa.Column("actor_role", sa.String(length=48), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=120), nullable=False),
        sa.Column("previous_state", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("new_state", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_audit_events"),
    )
    op.create_index("ix_audit_events_entity", "audit_events", ["entity_type", "entity_id"])
    op.create_index("ix_audit_events_actor_created", "audit_events", ["actor_id", "created_at"])
    op.create_index("ix_audit_events_created_at", "audit_events", ["created_at"])

    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_audit_events_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'audit_events table is append-only; UPDATE and DELETE are forbidden';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_events_immutable
        BEFORE UPDATE OR DELETE ON audit_events
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_events_mutation();
        """
    )

    op.create_table(
        "incidents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=48), nullable=False),
        sa.Column("hazard_type", sa.String(length=48), nullable=False),
        sa.Column("severity", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=True),
        sa.Column(
            "geom", geoalchemy2.types.Geometry(geometry_type="POINT", srid=32644), nullable=True
        ),
        sa.Column("source", sa.String(length=80), nullable=False),
        sa.Column("reporter_name", sa.String(length=120), nullable=True),
        sa.Column("reporter_contact", sa.String(length=120), nullable=True),
        sa.Column("evidence_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("assigned_officer_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_by", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("version >= 1", name="ck_incidents_incidents_version_positive"),
        sa.ForeignKeyConstraint(
            ["assigned_officer_id"],
            ["user_accounts.id"],
            name="fk_incidents_assigned_officer_id_user_accounts",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_incidents_locality_id_localities",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_incidents"),
    )
    op.create_index("ix_incidents_status_severity", "incidents", ["status", "severity"])
    op.create_index("ix_incidents_locality_id", "incidents", ["locality_id"])

    op.create_table(
        "incident_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("from_status", sa.String(length=32), nullable=True),
        sa.Column("to_status", sa.String(length=32), nullable=False),
        sa.Column("changed_by", sa.String(length=120), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("evidence_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["incident_id"],
            ["incidents.id"],
            name="fk_incident_history_incident_id_incidents",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_incident_history"),
    )
    op.create_index(
        "ix_incident_history_incident_created", "incident_history", ["incident_id", "created_at"]
    )

    op.create_table(
        "shelters",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column(
            "geom", geoalchemy2.types.Geometry(geometry_type="POINT", srid=32644), nullable=True
        ),
        sa.Column("locality_id", sa.Integer(), nullable=True),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("current_occupancy", sa.Integer(), nullable=False),
        sa.Column("facility_type", sa.String(length=48), nullable=False),
        sa.Column("accessibility_notes", sa.Text(), nullable=True),
        sa.Column("has_medical", sa.Boolean(), nullable=False),
        sa.Column("has_water", sa.Boolean(), nullable=False),
        sa.Column("has_food", sa.Boolean(), nullable=False),
        sa.Column("has_electricity", sa.Boolean(), nullable=False),
        sa.Column("operational_status", sa.String(length=32), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("verified_by", sa.String(length=120), nullable=True),
        sa.Column("data_source", sa.String(length=120), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("capacity >= 0", name="ck_shelters_shelters_capacity_nonneg"),
        sa.CheckConstraint(
            "current_occupancy >= 0 AND current_occupancy <= capacity",
            name="ck_shelters_shelters_occupancy_within_capacity",
        ),
        sa.CheckConstraint(
            "NOT (verification_status = 'unverified' AND operational_status IN "
            "('operational', 'limited_capacity', 'full'))",
            name="ck_shelters_shelters_unverified_cannot_be_operational",
        ),
        sa.CheckConstraint("version >= 1", name="ck_shelters_shelters_version_positive"),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_shelters_locality_id_localities",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_shelters"),
    )
    op.create_index(
        "ix_shelters_status_verification",
        "shelters",
        ["operational_status", "verification_status"],
    )
    op.create_index("ix_shelters_locality_id", "shelters", ["locality_id"])

    op.create_table(
        "response_resources",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=48), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column("current_location_text", sa.String(length=160), nullable=True),
        sa.Column(
            "geom", geoalchemy2.types.Geometry(geometry_type="POINT", srid=32644), nullable=True
        ),
        sa.Column("locality_id", sa.Integer(), nullable=True),
        sa.Column("availability_status", sa.String(length=32), nullable=False),
        sa.Column("responsible_organization", sa.String(length=120), nullable=False),
        sa.Column("assigned_incident_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("assigned_responder_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "quantity >= 0", name="ck_response_resources_response_resources_quantity_nonneg"
        ),
        sa.CheckConstraint(
            "version >= 1", name="ck_response_resources_response_resources_version_positive"
        ),
        sa.ForeignKeyConstraint(
            ["assigned_incident_id"],
            ["incidents.id"],
            name="fk_response_resources_assigned_incident_id_incidents",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_responder_id"],
            ["user_accounts.id"],
            name="fk_response_resources_assigned_responder_id_user_accounts",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_response_resources_locality_id_localities",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_response_resources"),
    )
    op.create_index(
        "ix_response_resources_status_cat",
        "response_resources",
        ["availability_status", "category"],
    )
    op.create_index(
        "ix_response_resources_incident", "response_resources", ["assigned_incident_id"]
    )

    op.create_table(
        "resource_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("action", sa.String(length=48), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("actor_id", sa.String(length=120), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["incident_id"],
            ["incidents.id"],
            name="fk_resource_history_incident_id_incidents",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["resource_id"],
            ["response_resources.id"],
            name="fk_resource_history_resource_id_response_resources",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_resource_history"),
    )
    op.create_index(
        "ix_resource_history_resource_created",
        "resource_history",
        ["resource_id", "created_at"],
    )

    op.create_table(
        "response_assignments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("responder_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("priority", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("assigned_by", sa.String(length=120), nullable=False),
        sa.Column("decline_reason", sa.Text(), nullable=True),
        sa.Column("operational_notes", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "version >= 1", name="ck_response_assignments_response_assignments_version_positive"
        ),
        sa.ForeignKeyConstraint(
            ["incident_id"],
            ["incidents.id"],
            name="fk_response_assignments_incident_id_incidents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["responder_id"],
            ["user_accounts.id"],
            name="fk_response_assignments_responder_id_user_accounts",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_response_assignments"),
    )
    op.create_index(
        "ix_response_assignments_status_prio", "response_assignments", ["status", "priority"]
    )
    op.create_index("ix_response_assignments_incident", "response_assignments", ["incident_id"])
    op.create_index("ix_response_assignments_responder", "response_assignments", ["responder_id"])

    op.create_table(
        "assignment_resources",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("assignment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["assignment_id"],
            ["response_assignments.id"],
            name="fk_assignment_resources_assignment_id_response_assignments",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["resource_id"],
            ["response_resources.id"],
            name="fk_assignment_resources_resource_id_response_resources",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_assignment_resources"),
        sa.UniqueConstraint("assignment_id", "resource_id", name="uq_assignment_resource_pair"),
    )

    op.create_table(
        "assignment_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("assignment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("from_status", sa.String(length=32), nullable=True),
        sa.Column("to_status", sa.String(length=32), nullable=False),
        sa.Column("changed_by", sa.String(length=120), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["assignment_id"],
            ["response_assignments.id"],
            name="fk_assignment_history_assignment_id_response_assignments",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_assignment_history"),
    )
    op.create_index(
        "ix_assignment_history_assignment_created",
        "assignment_history",
        ["assignment_id", "created_at"],
    )

    op.create_table(
        "road_closures",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("road_identifier", sa.String(length=160), nullable=False),
        sa.Column(
            "geom", geoalchemy2.types.Geometry(geometry_type="GEOMETRY", srid=32644), nullable=True
        ),
        sa.Column("locality_id", sa.Integer(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expected_review_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actual_reopening_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reported_by", sa.String(length=120), nullable=False),
        sa.Column("verified_by", sa.String(length=120), nullable=True),
        sa.Column("evidence_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("version >= 1", name="ck_road_closures_road_closures_version_positive"),
        sa.ForeignKeyConstraint(
            ["locality_id"],
            ["localities.id"],
            name="fk_road_closures_locality_id_localities",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_road_closures"),
    )
    op.create_index(
        "ix_road_closures_status_verif",
        "road_closures",
        ["status", "verification_status"],
    )
    op.create_index("ix_road_closures_locality", "road_closures", ["locality_id"])

    op.create_table(
        "road_closure_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("closure_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("from_status", sa.String(length=32), nullable=True),
        sa.Column("to_status", sa.String(length=32), nullable=False),
        sa.Column("changed_by", sa.String(length=120), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["closure_id"],
            ["road_closures.id"],
            name="fk_road_closure_history_closure_id_road_closures",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_road_closure_history"),
    )
    op.create_index(
        "ix_road_closure_history_closure_created",
        "road_closure_history",
        ["closure_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_road_closure_history_closure_created", table_name="road_closure_history")
    op.drop_table("road_closure_history")
    op.drop_index("ix_road_closures_locality", table_name="road_closures")
    op.drop_index("ix_road_closures_status_verif", table_name="road_closures")
    op.drop_table("road_closures")
    op.drop_index("ix_assignment_history_assignment_created", table_name="assignment_history")
    op.drop_table("assignment_history")
    op.drop_table("assignment_resources")
    op.drop_index("ix_response_assignments_responder", table_name="response_assignments")
    op.drop_index("ix_response_assignments_incident", table_name="response_assignments")
    op.drop_index("ix_response_assignments_status_prio", table_name="response_assignments")
    op.drop_table("response_assignments")
    op.drop_index("ix_resource_history_resource_created", table_name="resource_history")
    op.drop_table("resource_history")
    op.drop_index("ix_response_resources_incident", table_name="response_resources")
    op.drop_index("ix_response_resources_status_cat", table_name="response_resources")
    op.drop_table("response_resources")
    op.drop_index("ix_shelters_locality_id", table_name="shelters")
    op.drop_index("ix_shelters_status_verification", table_name="shelters")
    op.drop_table("shelters")
    op.drop_index("ix_incident_history_incident_created", table_name="incident_history")
    op.drop_table("incident_history")
    op.drop_index("ix_incidents_locality_id", table_name="incidents")
    op.drop_index("ix_incidents_status_severity", table_name="incidents")
    op.drop_table("incidents")
    op.execute("DROP TRIGGER IF EXISTS trg_audit_events_immutable ON audit_events;")
    op.execute("DROP FUNCTION IF EXISTS prevent_audit_events_mutation();")
    op.drop_index("ix_audit_events_created_at", table_name="audit_events")
    op.drop_index("ix_audit_events_actor_created", table_name="audit_events")
    op.drop_index("ix_audit_events_entity", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index("ix_user_sessions_user_expires", table_name="user_sessions")
    op.drop_table("user_sessions")
    op.drop_index("ix_user_accounts_role_active", table_name="user_accounts")
    op.drop_table("user_accounts")
