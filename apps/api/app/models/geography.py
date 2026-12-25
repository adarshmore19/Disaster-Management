"""PostGIS spatial models, reconciliation tracking, and locality feature storage."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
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
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

PILOT_SRID = 32644


class District(Base):
    """Pilot administrative district boundary stored in EPSG:32644."""

    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    state_name: Mapped[str] = mapped_column(String(128), nullable=False)
    census_2011_code: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True)
    lgd_code: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False
    )
    area_sq_km: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Any] = mapped_column(
        Geometry("MULTIPOLYGON", srid=PILOT_SRID, spatial_index=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

    talukas: Mapped[list[Taluka]] = relationship(back_populates="district")
    localities: Mapped[list[Locality]] = relationship(back_populates="district")


class Taluka(Base):
    """Sub-district / taluka administrative polygon stored in EPSG:32644."""

    __tablename__ = "talukas"
    __table_args__ = (
        UniqueConstraint("district_id", "census_2011_code", name="uq_talukas_district_census"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    census_2011_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    lgd_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False
    )
    area_sq_km: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Any] = mapped_column(
        Geometry("MULTIPOLYGON", srid=PILOT_SRID, spatial_index=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

    district: Mapped[District] = relationship(back_populates="talukas")
    localities: Mapped[list[Locality]] = relationship(back_populates="taluka")


class Locality(Base):
    """Village/locality polygon stored in EPSG:32644 with source provenance."""

    __tablename__ = "localities"
    __table_args__ = (
        Index("ix_localities_name_lower", "name"),
        UniqueConstraint("source_id", "source_record_id", name="uq_localities_source_record"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    taluka_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("talukas.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    locality_type: Mapped[str] = mapped_column(String(32), nullable=False, default="village")
    census_2011_code: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    census_2001_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    lgd_code: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    sub_district_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source_record_id: Mapped[str] = mapped_column(String(128), nullable=False)
    reconciliation_status: Mapped[str] = mapped_column(String(64), nullable=False)
    is_duplicate_name_in_taluka: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    is_geometry_repaired: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    geometry_repair_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False
    )
    area_sq_km: Mapped[float] = mapped_column(Float, nullable=False)
    centroid_lat: Mapped[float] = mapped_column(Float, nullable=False)
    centroid_lon: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Any] = mapped_column(
        Geometry("MULTIPOLYGON", srid=PILOT_SRID, spatial_index=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

    district: Mapped[District] = relationship(back_populates="localities")
    taluka: Mapped[Taluka | None] = relationship(back_populates="localities")
    features: Mapped[list[LocalityFeature]] = relationship(back_populates="locality")


class RiverSegment(Base):
    """HydroRIVERS river network segment stored in EPSG:32644 with attribution provenance."""

    __tablename__ = "river_segments"
    __table_args__ = (
        UniqueConstraint("source_id", "source_river_id", name="uq_river_segments_source_river"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_river_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    main_river_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    next_down_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    river_system: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    river_role: Mapped[str] = mapped_column(String(32), nullable=False, default="unclassified")
    attribution_confidence: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unclassified"
    )
    attribution_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    attribution_provenance: Mapped[str | None] = mapped_column(Text, nullable=True)
    hydrological_scope: Mapped[str] = mapped_column(
        String(32), nullable=False, default="chandrapur_local"
    )
    river_order: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    stream_order_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    length_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    catchment_sq_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False
    )
    is_geometry_repaired: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    geometry_repair_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    geom: Mapped[Any] = mapped_column(
        Geometry("MULTILINESTRING", srid=PILOT_SRID, spatial_index=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class MonitoringStation(Base):
    """River monitoring station metadata (separate from time-series observations)."""

    __tablename__ = "monitoring_stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    station_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    river_name: Mapped[str] = mapped_column(String(128), nullable=False)
    basin_name: Mapped[str] = mapped_column(String(128), nullable=False)
    admin_district: Mapped[str | None] = mapped_column(String(128), nullable=True)
    station_type: Mapped[str] = mapped_column(String(64), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(64), nullable=False)
    is_inside_chandrapur: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    source_crs: Mapped[str | None] = mapped_column(String(64), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    warning_level_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    danger_level_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    high_flood_level_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    historical_data_availability: Mapped[str] = mapped_column(
        Text, nullable=False, default="Unverified"
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False
    )
    provenance_note: Mapped[str] = mapped_column(Text, nullable=False)
    geom: Mapped[Any | None] = mapped_column(
        Geometry("POINT", srid=PILOT_SRID, spatial_index=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class RasterDataset(Base):
    """Metadata and spatial footprint for Copernicus DEM and ESA WorldCover tiles."""

    __tablename__ = "raster_datasets"
    __table_args__ = (
        UniqueConstraint("source_id", "tile_id", name="uq_raster_datasets_source_tile"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False
    )
    dataset_kind: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    tile_id: Mapped[str] = mapped_column(String(128), nullable=False)
    raw_file_path: Mapped[str] = mapped_column(Text, nullable=False)
    processed_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_crs: Mapped[str] = mapped_column(String(64), nullable=False)
    target_crs: Mapped[str] = mapped_column(String(64), nullable=False)
    resolution_m: Mapped[float] = mapped_column(Float, nullable=False)
    nodata_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    acquisition_date: Mapped[str | None] = mapped_column(String(64), nullable=True)
    processing_history: Mapped[str] = mapped_column(Text, nullable=False)
    bounds_4326: Mapped[dict[str, float]] = mapped_column(JSONB, nullable=False)
    geom: Mapped[Any] = mapped_column(
        Geometry("POLYGON", srid=PILOT_SRID, spatial_index=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class LgdReconciliationRun(Base):
    """Audit record for an LGD reconciliation run."""

    __tablename__ = "lgd_reconciliation_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lgd_reference_status: Mapped[str] = mapped_column(String(64), nullable=False)
    lgd_file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    lgd_file_checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    total_localities: Mapped[int] = mapped_column(Integer, nullable=False)
    lgd_total_rows: Mapped[int | None] = mapped_column(Integer, nullable=True)
    exact_matches: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    probable_matches: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ambiguous_matches: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unmatched_localities: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unmatched_lgd: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    report_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class LgdReconciliationDecision(Base):
    """Candidate or operator-confirmed LGD match decision with provenance."""

    __tablename__ = "lgd_reconciliation_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lgd_reconciliation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    locality_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("localities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    match_category: Mapped[str] = mapped_column(String(32), nullable=False)
    candidate_lgd_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    candidate_village_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    candidate_sub_district: Mapped[str | None] = mapped_column(String(128), nullable=True)
    matching_rule: Mapped[str] = mapped_column(String(128), nullable=False)
    decision_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending_review"
    )
    decided_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class LocalityFeature(Base):
    """Versioned terrain, proximity, and land-cover features separated from raw geometry."""

    __tablename__ = "locality_features"
    __table_args__ = (
        UniqueConstraint(
            "locality_id",
            "feature_name",
            "processing_version",
            name="uq_locality_features_loc_name_ver",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    locality_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("localities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    feature_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    feature_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    source_dataset: Mapped[str] = mapped_column(String(200), nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=True
    )
    processing_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    processing_version: Mapped[str] = mapped_column(String(64), nullable=False)
    validity_status: Mapped[str] = mapped_column(String(32), nullable=False)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    locality: Mapped[Locality] = relationship(back_populates="features")
