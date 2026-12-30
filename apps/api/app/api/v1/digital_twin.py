"""API endpoints for the Phase C Chandrapur Flood Digital Twin."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, require_operator
from app.db.session import get_db
from app.modules.digital_twin import (
    build_digital_twin_state,
    build_event_timeline,
    evaluate_hydraulic_boundary_run,
    get_locality_twin_dossier,
    get_locality_twin_overlay,
)
from app.schemas.digital_twin import (
    DigitalTwinLocalityDossierResponse,
    DigitalTwinLocalityOverlayResponse,
    DigitalTwinSimulationRunItem,
    DigitalTwinStateResponse,
    DigitalTwinTimelineResponse,
    SimulationEvaluateRequest,
)

router = APIRouter(prefix="/digital-twin", tags=["digital-twin"])


@router.get("/state", response_model=DigitalTwinStateResponse)
def get_digital_twin_state_endpoint(
    db: Annotated[Session, Depends(get_db)],
    event_id: Annotated[uuid.UUID | None, Query()] = None,
) -> DigitalTwinStateResponse:
    """Return 12-layer manifest, freshness metadata, and hydraulic simulation readiness."""
    return build_digital_twin_state(db, event_id=event_id)


@router.get("/localities/overlay", response_model=DigitalTwinLocalityOverlayResponse)
def get_digital_twin_locality_overlay_endpoint(
    db: Annotated[Session, Depends(get_db)],
    simplify_m: Annotated[float, Query(ge=0.0, le=1000.0)] = 150.0,
    event_id: Annotated[uuid.UUID | None, Query()] = None,
    taluka_id: Annotated[int | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=2500)] = 2000,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DigitalTwinLocalityOverlayResponse:
    """Return simplified EPSG:4326 locality GeoJSON joined with Rust D8 HAND and ML risk."""
    return get_locality_twin_overlay(
        db,
        simplify_m=simplify_m,
        event_id=event_id,
        taluka_id=taluka_id,
        limit=limit,
        offset=offset,
    )


@router.get("/localities/{locality_id}", response_model=DigitalTwinLocalityDossierResponse)
def get_digital_twin_locality_dossier_endpoint(
    locality_id: int,
    db: Annotated[Session, Depends(get_db)],
    event_id: Annotated[uuid.UUID | None, Query()] = None,
) -> DigitalTwinLocalityDossierResponse:
    """Return full integrated digital twin inspection dossier for one locality."""
    try:
        return get_locality_twin_dossier(db, locality_id, event_id=event_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/events/{event_id}/timeline", response_model=DigitalTwinTimelineResponse)
def get_digital_twin_event_timeline_endpoint(
    event_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
) -> DigitalTwinTimelineResponse:
    """Return chronological event snapshots from real timestamped data only."""
    try:
        return build_event_timeline(db, event_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/simulation/evaluate", response_model=DigitalTwinSimulationRunItem)
def evaluate_digital_twin_simulation_endpoint(
    payload: SimulationEvaluateRequest,
    db: Annotated[Session, Depends(get_db)],
    _actor: Annotated[ActorContext, Depends(require_operator)],
) -> DigitalTwinSimulationRunItem:
    """Audit hydraulic simulation boundary readiness and persist a scenario check."""
    parsed_event_id: uuid.UUID | None = None
    if payload.flood_event_id:
        try:
            parsed_event_id = uuid.UUID(payload.flood_event_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="flood_event_id must be a valid UUID.",
            ) from exc
    return evaluate_hydraulic_boundary_run(
        db,
        scenario_name=payload.scenario_name,
        flood_event_id=parsed_event_id,
    )

