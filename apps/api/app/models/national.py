"""National multi-hazard disaster intelligence SQLAlchemy models (`EPSG:4326`)."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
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

NATIONAL_SRID = 4326


class AdminUnit(Base):
    """Unified national administrative hierarchy (`EPSG:4326`) across all 5 tiers."""

    __tablename__ = "admin_units"
    __table_args__ = (
        Index("ix_admin_units_name_lower", "name"),
        Index("ix_admin_units_level_state", "level", "state_name"),
        UniqueConstraint(
            "country_iso3",
            "level",
            "canonical_code",
            "version_tag",
            name="uq_admin_units_canonical_version",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("admin_units.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    level: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    country_iso3: Mapped[str] = mapped_column(String(3), nullable=False, default="IND", index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    canonical_code: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    lgd_code: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    census_2011_code: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    state_name: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    district_name: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    subdistrict_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    alternate_names: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    local_names: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False, default=dict)
    area_sq_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    centroid_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    centroid_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    geom: Mapped[Any | None] = mapped_column(
        Geometry("MULTIPOLYGON", srid=NATIONAL_SRID, spatial_index=True), nullable=True
    )
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    version_tag: Mapped[str] = mapped_column(String(64), nullable=False, default="v1")
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="partially_verified"
    )
    reference_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    pilot_district_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="SET NULL"), nullable=True
    )
    pilot_taluka_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("talukas.id", ondelete="SET NULL"), nullable=True
    )
    pilot_locality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("localities.id", ondelete="SET NULL"), nullable=True
    )
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

    parent: Mapped[AdminUnit | None] = relationship("AdminUnit", remote_side=[id])


class AdminBoundaryVersion(Base):
    """Historical boundary version, renaming, split, or reorganization lineage."""

    __tablename__ = "admin_boundary_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    admin_unit_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("admin_units.id", ondelete="CASCADE"), nullable=False, index=True
    )
    predecessor_unit_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("admin_units.id", ondelete="SET NULL"), nullable=True
    )
    change_type: Mapped[str] = mapped_column(String(32), nullable=False)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    reference_note: Mapped[str] = mapped_column(Text, nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class HazardTaxonomy(Base):
    """Standardized multi-hazard classification registry."""

    __tablename__ = "hazard_taxonomy"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    parent_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    subtype_name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    relevant_regions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    data_requirements: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    historical_datasets: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    prediction_readiness: Mapped[str] = mapped_column(String(48), nullable=False)
    source_references: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class NationalDatasetCatalog(Base):
    """National Indian & International data source registry with honest integration status."""

    __tablename__ = "national_dataset_registry"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    scope: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    publisher: Mapped[str] = mapped_column(String(200), nullable=False)
    access_method: Mapped[str] = mapped_column(String(160), nullable=False)
    coverage: Mapped[str] = mapped_column(String(200), nullable=False)
    historical_period: Mapped[str] = mapped_column(String(120), nullable=False)
    spatial_resolution: Mapped[str] = mapped_column(String(120), nullable=False)
    granularity: Mapped[str] = mapped_column(String(120), nullable=False)
    license: Mapped[str] = mapped_column(String(200), nullable=False)
    attribution: Mapped[str] = mapped_column(Text, nullable=False)
    restrictions: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_quality_notes: Mapped[str] = mapped_column(Text, nullable=False)
    integration_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True
    )


class HistoricalIngestionJob(Base):
    """Reusable pipeline job for historical multi-hazard ingestion and rollback."""

    __tablename__ = "historical_ingestion_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_format: Mapped[str] = mapped_column(String(24), nullable=False)
    pipeline_stage: Mapped[str] = mapped_column(String(32), nullable=False, default="RAW")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="staged")
    file_checksum_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    total_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    inserted_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deduplicated_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conflict_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalid_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    validation_errors_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    normalized_preview_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    initiated_by: Mapped[str] = mapped_column(String(120), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    rolled_back_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HistoricalDisaster(Base):
    """Unified India-wide historical disaster incident registry (missing values kept NULL)."""

    __tablename__ = "historical_disasters"
    __table_args__ = (
        CheckConstraint("deaths IS NULL OR deaths >= 0", name="ck_hist_deaths_nonneg"),
        CheckConstraint("injuries IS NULL OR injuries >= 0", name="ck_hist_injuries_nonneg"),
        CheckConstraint(
            "missing_persons IS NULL OR missing_persons >= 0", name="ck_hist_missing_nonneg"
        ),
        Index("ix_historical_disasters_hazard_cat", "hazard_category", "start_date"),
        Index("ix_historical_disasters_state_year", "state_name", "start_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_code: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    event_name: Mapped[str] = mapped_column(String(300), nullable=False)
    hazard_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("hazard_taxonomy.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    hazard_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    hazard_subtype: Mapped[str] = mapped_column(String(128), nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    date_precision: Mapped[str] = mapped_column(String(24), nullable=False, default="exact_day")
    country_iso3: Mapped[str] = mapped_column(String(3), nullable=False, default="IND")
    primary_admin_unit_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("admin_units.id", ondelete="SET NULL"), nullable=True, index=True
    )
    state_name: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    district_name: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    subdistrict_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    village_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    location_accuracy: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    point_geom: Mapped[Any | None] = mapped_column(
        Geometry("POINT", srid=NATIONAL_SRID, spatial_index=True), nullable=True
    )
    footprint_geom: Mapped[Any | None] = mapped_column(
        Geometry("GEOMETRY", srid=NATIONAL_SRID, spatial_index=True), nullable=True
    )
    affected_areas_summary: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    original_source_severity: Mapped[str | None] = mapped_column(String(160), nullable=True)
    deaths: Mapped[int | None] = mapped_column(Integer, nullable=True)
    injuries: Mapped[int | None] = mapped_column(Integer, nullable=True)
    missing_persons: Mapped[int | None] = mapped_column(Integer, nullable=True)
    displaced_population: Mapped[int | None] = mapped_column(Integer, nullable=True)
    affected_households: Mapped[int | None] = mapped_column(Integer, nullable=True)
    affected_villages: Mapped[int | None] = mapped_column(Integer, nullable=True)
    building_damage: Mapped[str | None] = mapped_column(String(200), nullable=True)
    road_damage: Mapped[str | None] = mapped_column(String(200), nullable=True)
    bridge_damage: Mapped[str | None] = mapped_column(String(200), nullable=True)
    infrastructure_damage: Mapped[str | None] = mapped_column(Text, nullable=True)
    agricultural_damage_ha: Mapped[float | None] = mapped_column(Float, nullable=True)
    livestock_losses: Mapped[int | None] = mapped_column(Integer, nullable=True)
    economic_loss_usd_thousands: Mapped[float | None] = mapped_column(Float, nullable=True)
    primary_source_org: Mapped[str] = mapped_column(String(200), nullable=False)
    primary_source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="NEEDS_REVIEW", index=True
    )
    confidence_level: Mapped[str] = mapped_column(String(32), nullable=False, default="medium")
    conflicting_reports_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_historical: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class HistoricalDisasterAttribution(Base):
    """Links an event to affected administrative units without falsely assigning point=village."""

    __tablename__ = "historical_disaster_attributions"
    __table_args__ = (
        UniqueConstraint("disaster_id", "admin_unit_id", name="uq_disaster_admin_unit"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    disaster_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("historical_disasters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    admin_unit_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("admin_units.id", ondelete="CASCADE"), nullable=False, index=True
    )
    attribution_level: Mapped[str] = mapped_column(String(32), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class HistoricalDisasterSource(Base):
    """Raw/normalized evidence record preserved separately per contributing agency/catalog."""

    __tablename__ = "historical_disaster_sources"
    __table_args__ = (
        UniqueConstraint("source_org", "source_event_ref", name="uq_disaster_source_ref"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    disaster_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("historical_disasters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ingestion_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("historical_ingestion_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_org: Mapped[str] = mapped_column(String(200), nullable=False)
    source_event_ref: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url_or_doi: Mapped[str | None] = mapped_column(Text, nullable=True)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    reported_deaths: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reported_severity: Mapped[str | None] = mapped_column(String(120), nullable=True)
    conflict_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_payload_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class HistoricalVerificationReview(Base):
    """Officer verification decision history on historical disasters."""

    __tablename__ = "historical_verification_reviews"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    disaster_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("historical_disasters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reviewer_id: Mapped[str] = mapped_column(String(120), nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class HazardModelRegistry(Base):
    """Independent hazard-specific prediction readiness registry (no fabricated metrics)."""

    __tablename__ = "hazard_model_registry"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hazard_category: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    readiness_state: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    modeling_approach: Mapped[str] = mapped_column(Text, nullable=False)
    required_inputs: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    available_inputs: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    missing_blockers: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    validation_strategy: Mapped[str] = mapped_column(Text, nullable=False)
    metrics_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    limitations: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class NationalDigitalTwinLayer(Base):
    """National Digital Twin infrastructure, exposure, and hazard scenario layer specs."""

    __tablename__ = "national_digital_twin_layers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    layer_group: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    hazard_scope: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(200), nullable=False)
    resolution: Mapped[str] = mapped_column(String(120), nullable=False)
    reference_date: Mapped[str] = mapped_column(String(64), nullable=False)
    processing_method: Mapped[str] = mapped_column(Text, nullable=False)
    coverage: Mapped[str] = mapped_column(String(200), nullable=False)
    limitations: Mapped[str] = mapped_column(Text, nullable=False)
    readiness: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    is_live_simulation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class HistoricalDisasterImage(Base):
    """Authentic evidence imagery & satellite scenes attached to historical disasters."""

    __tablename__ = "historical_disaster_images"
    __table_args__ = (
        UniqueConstraint("disaster_id", "sha256", name="uq_disaster_image_sha256"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    disaster_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("historical_disasters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    local_asset_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    thumbnail_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_page_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_source: Mapped[str] = mapped_column(String(255), nullable=False)
    publisher: Mapped[str] = mapped_column(String(200), nullable=False)
    caption: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_type: Mapped[str] = mapped_column(String(64), nullable=False)
    capture_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    geographic_association: Mapped[str | None] = mapped_column(String(200), nullable=True)
    license: Mapped[str] = mapped_column(String(160), nullable=False)
    attribution: Mapped[str] = mapped_column(String(255), nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="UNVERIFIED", index=True
    )
    evidence_classification: Mapped[str] = mapped_column(
        String(32), nullable=False, default="UNVERIFIED", index=True
    )
    evidence_confidence: Mapped[str] = mapped_column(String(24), nullable=False, default="medium")
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_broken: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verified_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_test_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

