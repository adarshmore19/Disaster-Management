"""Pydantic schemas for the Phase C event-specific Flood Digital Twin APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.geography import PaginationMeta


class DigitalTwinLayerSpec(BaseModel):
    """Manifest descriptor for one of the 12 digital twin layers."""

    layer_id: str
    title: str
    category: str
    evidence_type: str
    status: str  # "available" | "unavailable"
    record_count: int
    source_dataset: str
    freshness_timestamp: datetime | None = None
    endpoint: str | None = None
    notes: str


class HydraulicSimulationReadiness(BaseModel):
    """Explicit separation and readiness audit for hydrodynamic simulation vs terrain HAND."""

    engine_planned: str
    status: str
    can_run_physical_simulation: bool
    missing_hydraulic_inputs: list[str]
    terrain_hand_ready: bool
    terrain_hand_engine: str
    evidence_separation_notice: str


class DigitalTwinSimulationRunItem(BaseModel):
    """Persisted audit record of a terrain or hydraulic boundary evaluation run."""

    id: str
    flood_event_id: str | None
    scenario_name: str
    simulation_kind: str
    engine_name: str
    status: str
    parameters: dict[str, Any]
    summary: dict[str, Any]
    limitations_text: str
    created_at: datetime


class DigitalTwinStateResponse(BaseModel):
    """Top-level digital twin state, 12-layer manifest, and simulation readiness."""

    district_name: str
    storage_crs: str
    output_crs: str
    selected_event_id: str | None
    selected_event_name: str | None
    layers: list[DigitalTwinLayerSpec]
    hydraulic_readiness: HydraulicSimulationReadiness
    recent_simulation_runs: list[DigitalTwinSimulationRunItem]


class DigitalTwinTimelineSnapshot(BaseModel):
    """Real timestamped event snapshot derived solely from persisted observations/evidence."""

    timestamp: datetime
    snapshot_kind: str
    source_table: str
    record_count: int
    summary: str


class DigitalTwinTimelineResponse(BaseModel):
    """Event timeline response (never fabricates playback frames when observations are empty)."""

    flood_event_id: str
    event_name: str
    start_date: datetime | None
    end_date: datetime | None
    snapshot_count: int
    snapshots: list[DigitalTwinTimelineSnapshot]
    empty_reason: str | None = None


class DigitalTwinLocalityOverlayResponse(BaseModel):
    """Simplified GeoJSON FeatureCollection joining locality polygons with HAND & risk."""

    type: str = "FeatureCollection"
    features: list[dict[str, Any]]
    pagination: PaginationMeta
    metadata: dict[str, Any]


class DigitalTwinLocalityDossierResponse(BaseModel):
    """Complete locality inspection dossier across geography, HAND, evidence, and prediction."""

    locality_id: int
    name: str
    locality_type: str
    taluka_name: str | None
    reconciliation_status: str
    is_identity_unverified: bool
    lgd_code: str | None
    area_sq_km: float
    centroid_lat: float
    centroid_lon: float
    terrain_metrics: dict[str, float | None]
    landcover_metrics: dict[str, float | None]
    river_proximity: dict[str, float | None]
    ground_truth_label: dict[str, Any] | None = None
    event_prediction: dict[str, Any] | None = None
    evidence_separation_notes: list[str]


class SimulationEvaluateRequest(BaseModel):
    """Operator request to evaluate hydraulic boundary readiness or run terrain check."""

    scenario_name: str = Field(default="chandrapur_boundary_check", min_length=3, max_length=120)
    flood_event_id: str | None = None

