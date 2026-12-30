"""Phase D RBAC, sessions, incidents, shelters, resources, assignments, closures, and audit log."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.geography import PILOT_SRID


class UserAccount(Base):
    """Operational personnel & reviewer account with scrypt password hash and RBAC role."""

    __tablename__ = "user_accounts"
    __table_args__ = (
        Index("ix_user_accounts_role_active", "role", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(40), nullable=False)
    organization: Mapped[str | None] = mapped_column(String(120), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    sessions: Mapped[list[UserSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserSession(Base):
    """Server-side HTTP-only session record with SHA-256 token & CSRF hashes."""

    __tablename__ = "user_sessions"
    __table_args__ = (
        Index("ix_user_sessions_user_expires", "user_id", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_accounts.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    csrf_token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped[UserAccount] = relationship(back_populates="sessions")


class AuditEvent(Base):
    """Append-only operational and authentication audit ledger (immutable via DB trigger)."""

    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_events_entity", "entity_type", "entity_id"),
        Index("ix_audit_events_actor_created", "actor_id", "created_at"),
        Index("ix_audit_events_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[str] = mapped_column(String(120), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(48), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(120), nullable=False)
    previous_state: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    new_state: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Incident(Base):
    """Emergency incident lifecycle record with optimistic concurrency & PostGIS geometry."""

    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("version >= 1", name="incidents_version_positive"),
        Index("ix_incidents_status_severity", "status", "severity"),
        Index("ix_incidents_locality_id", "locality_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    hazard_type: Mapped[str] = mapped_column(String(48), nullable=False, default="riverine_flood")
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="reported")
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    locality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("localities.id", ondelete="SET NULL"), nullable=True
    )
    geom: Mapped[Any] = mapped_column(
        Geometry("POINT", srid=PILOT_SRID, spatial_index=True), nullable=True
    )
    source: Mapped[str] = mapped_column(String(80), nullable=False, default="operator_entry")
    reporter_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reporter_contact: Mapped[str | None] = mapped_column(String(120), nullable=True)
    evidence_references: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    assigned_officer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user_accounts.id", ondelete="SET NULL"), nullable=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_by: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    history: Mapped[list[IncidentHistory]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan",
        order_by="IncidentHistory.created_at.asc()",
    )


class IncidentHistory(Base):
    """Immutable log of incident status transitions, notes, and evidence updates."""

    __tablename__ = "incident_history"
    __table_args__ = (
        Index("ix_incident_history_incident_created", "incident_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False
    )
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_references: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    incident: Mapped[Incident] = relationship(back_populates="history")


class Shelter(Base):
    """Verified emergency shelter registry with capacity & occupancy invariants."""

    __tablename__ = "shelters"
    __table_args__ = (
        CheckConstraint("capacity >= 0", name="shelters_capacity_nonneg"),
        CheckConstraint(
            "current_occupancy >= 0 AND current_occupancy <= capacity",
            name="shelters_occupancy_within_capacity",
        ),
        CheckConstraint(
            "NOT (verification_status = 'unverified' AND operational_status IN "
            "('operational', 'limited_capacity', 'full'))",
            name="shelters_unverified_cannot_be_operational",
        ),
        CheckConstraint("version >= 1", name="shelters_version_positive"),
        Index("ix_shelters_status_verification", "operational_status", "verification_status"),
        Index("ix_shelters_locality_id", "locality_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    geom: Mapped[Any] = mapped_column(
        Geometry("POINT", srid=PILOT_SRID, spatial_index=True), nullable=True
    )
    locality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("localities.id", ondelete="SET NULL"), nullable=True
    )
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    current_occupancy: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    facility_type: Mapped[str] = mapped_column(String(48), nullable=False)
    accessibility_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    has_medical: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_water: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_food: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_electricity: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    operational_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    verified_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    data_source: Mapped[str] = mapped_column(String(120), nullable=False, default="manual_entry")
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ResponseResource(Base):
    """Emergency equipment, vehicle, supplies, and personnel resource registry."""

    __tablename__ = "response_resources"
    __table_args__ = (
        CheckConstraint("quantity >= 0", name="response_resources_quantity_nonneg"),
        CheckConstraint("version >= 1", name="response_resources_version_positive"),
        Index("ix_response_resources_status_cat", "availability_status", "category"),
        Index("ix_response_resources_incident", "assigned_incident_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False, default="unit")
    current_location_text: Mapped[str | None] = mapped_column(String(160), nullable=True)
    geom: Mapped[Any] = mapped_column(
        Geometry("POINT", srid=PILOT_SRID, spatial_index=True), nullable=True
    )
    locality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("localities.id", ondelete="SET NULL"), nullable=True
    )
    availability_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="available"
    )
    responsible_organization: Mapped[str] = mapped_column(String(120), nullable=False)
    assigned_incident_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )
    assigned_responder_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user_accounts.id", ondelete="SET NULL"), nullable=True
    )
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    history: Mapped[list[ResourceHistory]] = relationship(
        back_populates="resource",
        cascade="all, delete-orphan",
        order_by="ResourceHistory.created_at.asc()",
    )


class ResourceHistory(Base):
    """Audit trail of resource allocation, deployment, and release."""

    __tablename__ = "resource_history"
    __table_args__ = (
        Index("ix_resource_history_resource_created", "resource_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resource_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("response_resources.id", ondelete="CASCADE"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(48), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )
    actor_id: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    resource: Mapped[ResponseResource] = relationship(back_populates="history")


class ResponseAssignment(Base):
    """Human-approved operational coordination task linking incident, responder, and resources."""

    __tablename__ = "response_assignments"
    __table_args__ = (
        CheckConstraint("version >= 1", name="response_assignments_version_positive"),
        Index("ix_response_assignments_status_prio", "status", "priority"),
        Index("ix_response_assignments_incident", "incident_id"),
        Index("ix_response_assignments_responder", "responder_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False
    )
    responder_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user_accounts.id", ondelete="SET NULL"), nullable=True
    )
    priority: Mapped[str] = mapped_column(String(24), nullable=False, default="high")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    assigned_by: Mapped[str] = mapped_column(String(120), nullable=False)
    decline_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    operational_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    resources: Mapped[list[AssignmentResource]] = relationship(
        back_populates="assignment", cascade="all, delete-orphan"
    )
    history: Mapped[list[AssignmentHistory]] = relationship(
        back_populates="assignment",
        cascade="all, delete-orphan",
        order_by="AssignmentHistory.created_at.asc()",
    )


class AssignmentResource(Base):
    """Association linking a response assignment to allocated resources."""

    __tablename__ = "assignment_resources"
    __table_args__ = (
        UniqueConstraint("assignment_id", "resource_id", name="uq_assignment_resource_pair"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("response_assignments.id", ondelete="CASCADE"),
        nullable=False,
    )
    resource_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("response_resources.id", ondelete="CASCADE"),
        nullable=False,
    )

    assignment: Mapped[ResponseAssignment] = relationship(back_populates="resources")


class AssignmentHistory(Base):
    """Immutable log of responder assignment status transitions."""

    __tablename__ = "assignment_history"
    __table_args__ = (
        Index("ix_assignment_history_assignment_created", "assignment_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("response_assignments.id", ondelete="CASCADE"),
        nullable=False,
    )
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(120), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    assignment: Mapped[ResponseAssignment] = relationship(back_populates="history")


class RoadClosure(Base):
    """Verified or reported road closure geometry and lifecycle (no route safety claims)."""

    __tablename__ = "road_closures"
    __table_args__ = (
        CheckConstraint("version >= 1", name="road_closures_version_positive"),
        Index("ix_road_closures_status_verif", "status", "verification_status"),
        Index("ix_road_closures_locality", "locality_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    road_identifier: Mapped[str] = mapped_column(String(160), nullable=False)
    geom: Mapped[Any] = mapped_column(
        Geometry("GEOMETRY", srid=PILOT_SRID, spatial_index=True), nullable=True
    )
    locality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("localities.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="reported")
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expected_review_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    actual_reopening_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reported_by: Mapped[str] = mapped_column(String(120), nullable=False)
    verified_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    evidence_references: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    history: Mapped[list[RoadClosureHistory]] = relationship(
        back_populates="closure",
        cascade="all, delete-orphan",
        order_by="RoadClosureHistory.created_at.asc()",
    )


class RoadClosureHistory(Base):
    """Immutable log of road closure reports, verifications, and reopenings."""

    __tablename__ = "road_closure_history"
    __table_args__ = (
        Index("ix_road_closure_history_closure_created", "closure_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    closure_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("road_closures.id", ondelete="CASCADE"), nullable=False
    )
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    closure: Mapped[RoadClosure] = relationship(back_populates="history")


class OperationalImportBatch(Base):
    """Staged CSV/GeoJSON operational data import with validation & explicit officer approval."""

    __tablename__ = "operational_import_batches"
    __table_args__ = (
        CheckConstraint(
            "total_rows >= 0 AND valid_rows >= 0 AND invalid_rows >= 0",
            name="import_batches_counts_nonneg",
        ),
        Index("ix_import_batches_cat_status", "category", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    source_format: Mapped[str] = mapped_column(String(16), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    source_organization: Mapped[str] = mapped_column(String(160), nullable=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    input_crs: Mapped[str] = mapped_column(String(32), nullable=False, default="EPSG:4326")
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="previewed")
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalid_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    validation_errors_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    duplicate_details_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    normalized_rows_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    uploaded_by: Mapped[str] = mapped_column(String(120), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    approval_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ControlRoomContact(Base):
    """Official district emergency control-room and partner contact directory."""

    __tablename__ = "control_room_contacts"
    __table_args__ = (
        Index("ix_control_room_contacts_verif_active", "verification_status", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization: Mapped[str] = mapped_column(String(160), nullable=False)
    role_title: Mapped[str] = mapped_column(String(160), nullable=False)
    contact_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(48), nullable=True)
    alternate_phone: Mapped[str | None] = mapped_column(String(48), nullable=True)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    taluka_scope: Mapped[str | None] = mapped_column(String(120), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    source_dataset: Mapped[str] = mapped_column(String(120), nullable=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
