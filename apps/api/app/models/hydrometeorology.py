"""Hydrometeorology domain models (Phase 1.3).

All tables inherit from `Base` and follow existing naming conventions.
Do not introduce new microservices or dependencies.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.data_source import DataSource
from app.models.geography import PILOT_SRID, District, Locality, MonitoringStation


class DataIngestionRun(Base):
    """Track ingestion runs for provenance and replayability."""

    __tablename__ = "data_ingestion_runs"
    __table_args__ = (
        UniqueConstraint(
            "run_name",
            "started_at",
            name="uq_ingestion_run_name_time",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_name: Mapped[str] = mapped_column(String(100), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="running")
    summary_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)


class WeatherObservation(Base):
    """Rainfall observations aggregated from gridded or point data."""

    __tablename__ = "weather_observations"
    __table_args__ = (
        UniqueConstraint(
            "data_source_id",
            "observation_date",
            "locality_id",
            name="uq_weather_observation_source_date_locality",
            postgresql_nulls_not_distinct=True,
        ),
        Index(
            "ix_weather_observations_locality_date",
            "locality_id",
            "observation_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    data_source: Mapped[DataSource] = relationship("DataSource")

    observation_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    locality_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("localities.id", ondelete="CASCADE"),
        nullable=True,
    )
    locality: Mapped[Locality | None] = relationship("Locality")

    raw_value_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    value_mm: Mapped[float | None] = mapped_column(Float, nullable=True)

    source_dataset: Mapped[str] = mapped_column(String(100), nullable=False)
    grid_coverage_fraction: Mapped[float | None] = mapped_column(Float, nullable=True)
    quality_flag: Mapped[str | None] = mapped_column(String(50), nullable=True)
    validation_status: Mapped[str] = mapped_column(String(50), nullable=False, default="raw")

    processing_version: Mapped[str] = mapped_column(
        String(50), nullable=False, default="phase1_3_v1"
    )
    ingestion_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_ingestion_runs.id", ondelete="CASCADE"),
        nullable=True,
    )


class HydrologicalObservation(Base):
    """River level and discharge observations, separated by measurement_type."""

    __tablename__ = "hydrological_observations"
    __table_args__ = (
        UniqueConstraint(
            "data_source_id",
            "monitoring_station_id",
            "observation_time",
            "measurement_type",
            name="uq_hydro_observation_source_station_time_type",
            postgresql_nulls_not_distinct=True,
        ),
        Index(
            "ix_hydro_observations_station_type_time",
            "monitoring_station_id",
            "measurement_type",
            "observation_time",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    data_source: Mapped[DataSource] = relationship("DataSource")

    monitoring_station_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "monitoring_stations.id",
            name="fk_hydro_obs_station",
            ondelete="CASCADE",
        ),
        nullable=True,
    )
    monitoring_station: Mapped[MonitoringStation | None] = relationship("MonitoringStation")

    observation_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    measurement_type: Mapped[str] = mapped_column(String(50), nullable=False)

    raw_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    normalized_unit: Mapped[str] = mapped_column(String(20), nullable=False)

    verification_status: Mapped[str] = mapped_column(String(50), nullable=False, default="raw")
    quality_flag: Mapped[str | None] = mapped_column(String(50), nullable=True)

    processing_version: Mapped[str] = mapped_column(
        String(50), nullable=False, default="phase1_3_v1"
    )
    ingestion_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "data_ingestion_runs.id",
            name="fk_hydro_obs_ingestion_run",
            ondelete="CASCADE",
        ),
        nullable=True,
    )


class FloodEvent(Base):
    """Historical flood event registry (India Flood Inventory, INDOFLOODS, DDMA)."""

    __tablename__ = "flood_events"
    __table_args__ = (
        UniqueConstraint(
            "event_name",
            "source_record_id",
            name="uq_flood_event_name_source_record",
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_name: Mapped[str] = mapped_column(String(255), nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    district_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("districts.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    district: Mapped[District | None] = relationship("District")

    source_record_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_references: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    evidence_confidence: Mapped[str] = mapped_column(String(50), nullable=False, default="low")
    verification_status: Mapped[str] = mapped_column(String(50), nullable=False, default="raw")

    processing_version: Mapped[str] = mapped_column(
        String(50), nullable=False, default="phase1_3_v1"
    )
    ingestion_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_ingestion_runs.id", ondelete="CASCADE"),
        nullable=True,
    )

    evidence: Mapped[list[FloodEventEvidence]] = relationship(
        "FloodEventEvidence",
        back_populates="flood_event",
        cascade="all, delete-orphan",
    )


class FloodEventEvidence(Base):
    """Granular evidence linking flood events to verified data sources."""

    __tablename__ = "flood_event_evidence"
    __table_args__ = (
        UniqueConstraint(
            "flood_event_id",
            "source_id",
            "source_record_id",
            name="uq_event_evidence_source",
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flood_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("flood_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    flood_event: Mapped[FloodEvent] = relationship("FloodEvent", back_populates="evidence")

    evidence_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    source: Mapped[DataSource] = relationship("DataSource")
    source_record_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    evidence_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confidence: Mapped[str] = mapped_column(String(50), nullable=False, default="low")
    verification_status: Mapped[str] = mapped_column(String(50), nullable=False, default="raw")

    processing_version: Mapped[str] = mapped_column(
        String(50), nullable=False, default="phase1_3_v1"
    )
    ingestion_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_ingestion_runs.id", ondelete="CASCADE"),
        nullable=True,
    )


class SatelliteScene(Base):
    """Sentinel-1 and other satellite scene catalog."""

    __tablename__ = "satellite_scenes"
    __table_args__ = (
        UniqueConstraint(
            "data_source_id",
            "scene_id",
            name="uq_satellite_scene_source_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    data_source: Mapped[DataSource] = relationship("DataSource")

    scene_id: Mapped[str] = mapped_column(String(100), nullable=False)
    acquisition_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    orbit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    footprint: Mapped[Any | None] = mapped_column(
        Geometry("MULTIPOLYGON", srid=PILOT_SRID, spatial_index=True),
        nullable=True,
    )
    polarization: Mapped[str | None] = mapped_column(String(20), nullable=True)
    product_type: Mapped[str] = mapped_column(String(50), nullable=False)
    processing_status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    flood_extent_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    processing_version: Mapped[str] = mapped_column(
        String(50), nullable=False, default="phase1_3_v1"
    )
    ingestion_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_ingestion_runs.id", ondelete="CASCADE"),
        nullable=True,
    )
