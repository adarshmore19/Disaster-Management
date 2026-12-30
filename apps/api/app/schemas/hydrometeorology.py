"""Pydantic response schemas for read-only hydrometeorology endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.schemas.geography import PaginationMeta


class WeatherObservationItem(BaseModel):
    """Single locality-aggregated or gridded rainfall observation."""

    id: str
    observation_date: datetime
    locality_id: int | None
    locality_name: str | None
    value_mm: float | None
    source_dataset: str
    grid_coverage_fraction: float | None
    validation_status: str


class WeatherObservationListResponse(BaseModel):
    """Paginated rainfall observation response."""

    items: list[WeatherObservationItem]
    pagination: PaginationMeta


class HydrologicalObservationItem(BaseModel):
    """Single station river level or discharge observation."""

    id: str
    observation_time: datetime
    station_id: int | None
    station_code: str | None
    measurement_type: str
    value: float | None
    unit: str
    verification_status: str


class HydrologicalObservationListResponse(BaseModel):
    """Paginated hydrological observation response."""

    items: list[HydrologicalObservationItem]
    pagination: PaginationMeta


class FloodEventItem(BaseModel):
    """Historical flood event summary record."""

    id: str
    event_name: str
    event_type: str
    start_date: datetime | None
    end_date: datetime | None
    district_id: int | None
    district_name: str | None
    evidence_confidence: str
    verification_status: str


class FloodEventListResponse(BaseModel):
    """Paginated flood event registry response."""

    items: list[FloodEventItem]
    pagination: PaginationMeta


class SatelliteSceneItem(BaseModel):
    """Sentinel-1 / satellite scene catalog metadata."""

    id: str
    scene_id: str
    acquisition_date: datetime
    orbit: str | None
    product_type: str
    processing_status: str
    flood_extent_available: bool


class SatelliteSceneListResponse(BaseModel):
    """Paginated satellite scene catalog response."""

    items: list[SatelliteSceneItem]
    pagination: PaginationMeta


class RainfallAvailability(BaseModel):
    """Rainfall data coverage metrics."""

    localities_with_data: int
    total_observations: int


class HydrologicalAvailability(BaseModel):
    """Hydrological station and observation coverage metrics."""

    total_stations: int
    stations_with_observations: int


class FloodEventsAvailability(BaseModel):
    """Historical flood event and evidence coverage metrics."""

    total_events: int
    events_with_evidence: int


class SatelliteAvailability(BaseModel):
    """Satellite catalog coverage metrics."""

    scenes_available: int
    scenes_with_flood_extents: int


class DataAvailabilityResponse(BaseModel):
    """Honest, live-database coverage summary across hydrometeorology datasets."""

    rainfall: RainfallAvailability
    hydrological: HydrologicalAvailability
    flood_events: FloodEventsAvailability
    satellite: SatelliteAvailability
