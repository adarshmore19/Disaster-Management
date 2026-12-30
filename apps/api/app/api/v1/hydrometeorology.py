"""Read-only hydrometeorology API endpoints under /api/v1/hydrometeorology."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.geography import District, Locality, MonitoringStation
from app.models.hydrometeorology import (
    FloodEvent,
    FloodEventEvidence,
    HydrologicalObservation,
    SatelliteScene,
    WeatherObservation,
)
from app.schemas.geography import PaginationMeta
from app.schemas.hydrometeorology import (
    DataAvailabilityResponse,
    FloodEventItem,
    FloodEventListResponse,
    FloodEventsAvailability,
    HydrologicalAvailability,
    HydrologicalObservationItem,
    HydrologicalObservationListResponse,
    RainfallAvailability,
    SatelliteAvailability,
    SatelliteSceneItem,
    SatelliteSceneListResponse,
    WeatherObservationItem,
    WeatherObservationListResponse,
)

router = APIRouter(prefix="/hydrometeorology", tags=["hydrometeorology", "read-only"])


def _validate_date_range(start_date: datetime | None, end_date: datetime | None) -> None:
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_date must be less than or equal to end_date",
        )


@router.get(
    "/rainfall",
    response_model=WeatherObservationListResponse,
    summary="List rainfall observations with pagination and optional filters",
)
def list_rainfall(
    locality_id: int | None = Query(default=None, ge=1),
    start_date: Annotated[datetime | None, Query()] = None,
    end_date: Annotated[datetime | None, Query()] = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
) -> WeatherObservationListResponse:
    _validate_date_range(start_date, end_date)

    filters: list[Any] = []
    if locality_id is not None:
        filters.append(WeatherObservation.locality_id == locality_id)
    if start_date is not None:
        filters.append(WeatherObservation.observation_date >= start_date)
    if end_date is not None:
        filters.append(WeatherObservation.observation_date <= end_date)

    total = int(
        db.execute(select(func.count(WeatherObservation.id)).where(*filters)).scalar_one()
    )
    rows = db.execute(
        select(WeatherObservation, Locality.name.label("locality_name"))
        .outerjoin(Locality, Locality.id == WeatherObservation.locality_id)
        .where(*filters)
        .order_by(WeatherObservation.observation_date.desc(), WeatherObservation.id)
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        WeatherObservationItem(
            id=str(row.WeatherObservation.id),
            observation_date=row.WeatherObservation.observation_date,
            locality_id=row.WeatherObservation.locality_id,
            locality_name=row.locality_name,
            value_mm=row.WeatherObservation.value_mm,
            source_dataset=row.WeatherObservation.source_dataset,
            grid_coverage_fraction=row.WeatherObservation.grid_coverage_fraction,
            validation_status=row.WeatherObservation.validation_status,
        )
        for row in rows
    ]
    return WeatherObservationListResponse(
        items=items,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


@router.get(
    "/hydrology",
    response_model=HydrologicalObservationListResponse,
    summary="List hydrological observations (water level and discharge)",
)
def list_hydrology(
    station_id: int | None = Query(default=None, ge=1),
    start_date: Annotated[datetime | None, Query()] = None,
    end_date: Annotated[datetime | None, Query()] = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
) -> HydrologicalObservationListResponse:
    _validate_date_range(start_date, end_date)

    filters: list[Any] = []
    if station_id is not None:
        filters.append(HydrologicalObservation.monitoring_station_id == station_id)
    if start_date is not None:
        filters.append(HydrologicalObservation.observation_time >= start_date)
    if end_date is not None:
        filters.append(HydrologicalObservation.observation_time <= end_date)

    total = int(
        db.execute(select(func.count(HydrologicalObservation.id)).where(*filters)).scalar_one()
    )
    rows = db.execute(
        select(HydrologicalObservation, MonitoringStation.station_code.label("station_code"))
        .outerjoin(
            MonitoringStation,
            MonitoringStation.id == HydrologicalObservation.monitoring_station_id,
        )
        .where(*filters)
        .order_by(
            HydrologicalObservation.observation_time.desc(),
            HydrologicalObservation.id,
        )
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        HydrologicalObservationItem(
            id=str(row.HydrologicalObservation.id),
            observation_time=row.HydrologicalObservation.observation_time,
            station_id=row.HydrologicalObservation.monitoring_station_id,
            station_code=row.station_code,
            measurement_type=row.HydrologicalObservation.measurement_type,
            value=row.HydrologicalObservation.value,
            unit=row.HydrologicalObservation.unit,
            verification_status=row.HydrologicalObservation.verification_status,
        )
        for row in rows
    ]
    return HydrologicalObservationListResponse(
        items=items,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


@router.get(
    "/flood-events",
    response_model=FloodEventListResponse,
    summary="List historical flood events with pagination",
)
def list_flood_events(
    district_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
) -> FloodEventListResponse:
    filters: list[Any] = []
    if district_id is not None:
        filters.append(FloodEvent.district_id == district_id)

    total = int(db.execute(select(func.count(FloodEvent.id)).where(*filters)).scalar_one())
    rows = db.execute(
        select(FloodEvent, District.name.label("district_name"))
        .outerjoin(District, District.id == FloodEvent.district_id)
        .where(*filters)
        .order_by(FloodEvent.start_date.desc().nullslast(), FloodEvent.id)
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        FloodEventItem(
            id=str(row.FloodEvent.id),
            event_name=row.FloodEvent.event_name,
            event_type=row.FloodEvent.event_type,
            start_date=row.FloodEvent.start_date,
            end_date=row.FloodEvent.end_date,
            district_id=row.FloodEvent.district_id,
            district_name=row.district_name,
            evidence_confidence=row.FloodEvent.evidence_confidence,
            verification_status=row.FloodEvent.verification_status,
        )
        for row in rows
    ]
    return FloodEventListResponse(
        items=items,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


@router.get(
    "/satellite-scenes",
    response_model=SatelliteSceneListResponse,
    summary="List satellite scene catalog records with pagination",
)
def list_satellite_scenes(
    start_date: Annotated[datetime | None, Query()] = None,
    end_date: Annotated[datetime | None, Query()] = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
) -> SatelliteSceneListResponse:
    _validate_date_range(start_date, end_date)

    filters: list[Any] = []
    if start_date is not None:
        filters.append(SatelliteScene.acquisition_date >= start_date)
    if end_date is not None:
        filters.append(SatelliteScene.acquisition_date <= end_date)

    total = int(db.execute(select(func.count(SatelliteScene.id)).where(*filters)).scalar_one())
    scenes = db.scalars(
        select(SatelliteScene)
        .where(*filters)
        .order_by(SatelliteScene.acquisition_date.desc(), SatelliteScene.id)
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        SatelliteSceneItem(
            id=str(scene.id),
            scene_id=scene.scene_id,
            acquisition_date=scene.acquisition_date,
            orbit=scene.orbit,
            product_type=scene.product_type,
            processing_status=scene.processing_status,
            flood_extent_available=scene.flood_extent_available,
        )
        for scene in scenes
    ]
    return SatelliteSceneListResponse(
        items=items,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


@router.get(
    "/data-availability",
    response_model=DataAvailabilityResponse,
    summary="Return live database coverage counts across hydrometeorology sources",
)
def get_data_availability(
    db: Session = Depends(get_db),  # noqa: B008
) -> DataAvailabilityResponse:
    localities_with_data, total_observations = db.execute(
        select(
            func.count(func.distinct(WeatherObservation.locality_id)),
            func.count(WeatherObservation.id),
        ).where(WeatherObservation.validation_status != "rejected")
    ).one()

    total_stations = int(db.execute(select(func.count(MonitoringStation.id))).scalar_one())
    stations_with_observations = int(
        db.execute(
            select(func.count(func.distinct(HydrologicalObservation.monitoring_station_id))).where(
                HydrologicalObservation.monitoring_station_id.is_not(None)
            )
        ).scalar_one()
    )

    total_events = int(db.execute(select(func.count(FloodEvent.id))).scalar_one())
    events_with_evidence = int(
        db.execute(select(func.count(func.distinct(FloodEventEvidence.flood_event_id)))).scalar_one()
    )

    scenes_available = int(db.execute(select(func.count(SatelliteScene.id))).scalar_one())
    scenes_with_flood_extents = int(
        db.execute(
            select(func.count(SatelliteScene.id)).where(
                SatelliteScene.flood_extent_available.is_(True)
            )
        ).scalar_one()
    )

    return DataAvailabilityResponse(
        rainfall=RainfallAvailability(
            localities_with_data=int(localities_with_data or 0),
            total_observations=int(total_observations or 0),
        ),
        hydrological=HydrologicalAvailability(
            total_stations=total_stations,
            stations_with_observations=stations_with_observations,
        ),
        flood_events=FloodEventsAvailability(
            total_events=total_events,
            events_with_evidence=events_with_evidence,
        ),
        satellite=SatelliteAvailability(
            scenes_available=scenes_available,
            scenes_with_flood_extents=scenes_with_flood_extents,
        ),
    )
