"""SQLAlchemy domain models package."""

from app.db.base import Base
from app.models.data_source import DataSource
from app.models.digital_twin import DigitalTwinSimulationRun
from app.models.geography import (
    District,
    LgdReconciliationDecision,
    LgdReconciliationRun,
    Locality,
    LocalityFeature,
    MonitoringStation,
    RasterDataset,
    RiverSegment,
    Taluka,
)
from app.models.hydrometeorology import (
    DataIngestionRun,
    FloodEvent,
    FloodEventEvidence,
    HydrologicalObservation,
    SatelliteScene,
    WeatherObservation,
)
from app.models.operations import (
    AssignmentHistory,
    AssignmentResource,
    AuditEvent,
    Incident,
    IncidentHistory,
    ResourceHistory,
    ResponseAssignment,
    ResponseResource,
    RoadClosure,
    RoadClosureHistory,
    Shelter,
    UserAccount,
    UserSession,
)
from app.models.prediction import (
    EventLocalityPrediction,
    HydrologicalForecast,
    LocalityFloodLabel,
    PredictionModelRun,
)

__all__ = [
    "AssignmentHistory",
    "AssignmentResource",
    "AuditEvent",
    "Base",
    "DataIngestionRun",
    "DataSource",
    "DigitalTwinSimulationRun",
    "District",
    "EventLocalityPrediction",
    "FloodEvent",
    "FloodEventEvidence",
    "HydrologicalForecast",
    "HydrologicalObservation",
    "Incident",
    "IncidentHistory",
    "LgdReconciliationDecision",
    "LgdReconciliationRun",
    "Locality",
    "LocalityFeature",
    "LocalityFloodLabel",
    "MonitoringStation",
    "PredictionModelRun",
    "RasterDataset",
    "ResourceHistory",
    "ResponseAssignment",
    "ResponseResource",
    "RiverSegment",
    "RoadClosure",
    "RoadClosureHistory",
    "SatelliteScene",
    "Shelter",
    "Taluka",
    "UserAccount",
    "UserSession",
    "WeatherObservation",
]
