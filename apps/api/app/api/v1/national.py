"""Versioned India-wide National Multi-Hazard Disaster Intelligence API (/api/v1/national)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, require_permission
from app.db.session import get_db
from app.modules.national.ingestion import (
    publish_historical_ingestion_job,
    review_historical_disaster,
    rollback_historical_ingestion_job,
    stage_disaster_image,
    stage_historical_ingestion,
    verify_disaster_image,
)
from app.modules.national.queries import (
    get_admin_boundaries_geojson,
    get_admin_mvt_tile,
    get_admin_unit_detail,
    get_historical_disaster_detail,
    get_historical_disaster_timeline,
    get_historical_disasters_geojson,
    get_national_data_quality,
    get_national_map_layer_geojson,
    get_national_overview,
    list_digital_twin_layers,
    list_hazard_taxonomy,
    list_historical_disasters,
    list_ingestion_jobs,
    list_model_readiness,
    list_national_datasets,
    search_admin_units,
)
from app.schemas.national import (
    AdminUnitDetailResponse,
    AdminUnitListResponse,
    DisasterReviewRequest,
    DisasterTimelineResponse,
    HazardModelReadinessItem,
    HazardTaxonomyItem,
    HistoricalDisasterDetailResponse,
    HistoricalDisasterImageItem,
    HistoricalDisasterListResponse,
    HistoricalDisasterSummary,
    HistoricalIngestionJobResponse,
    NationalDataQualityResponse,
    NationalDatasetItem,
    NationalDigitalTwinLayerItem,
    NationalOverviewResponse,
    RollbackJobRequest,
    StageDisasterImageRequest,
    StageHistoricalIngestionRequest,
    VerifyDisasterImageRequest,
)

router = APIRouter(prefix="/national", tags=["national-multi-hazard"])


@router.get(
    "/overview",
    response_model=NationalOverviewResponse,
    summary="India national multi-hazard executive overview & completeness metrics",
)
def read_national_overview(
    db: Session = Depends(get_db),  # noqa: B008
) -> NationalOverviewResponse:
    return get_national_overview(db)


@router.get(
    "/geography/units",
    response_model=AdminUnitListResponse,
    summary="Search & paginate India administrative hierarchy units (5 tiers)",
)
def read_admin_units(
    q: str | None = Query(default=None),
    level: str | None = Query(default=None),
    parent_id: int | None = Query(default=None),
    state_name: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
) -> AdminUnitListResponse:
    return search_admin_units(
        db,
        q=q,
        level=level,
        parent_id=parent_id,
        state_name=state_name,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/geography/units/{unit_id}",
    response_model=AdminUnitDetailResponse,
    summary="Inspect admin unit hierarchy, versions & recent disasters",
)
def read_admin_unit_detail(
    unit_id: int,
    db: Session = Depends(get_db),  # noqa: B008
) -> AdminUnitDetailResponse:
    return get_admin_unit_detail(db, unit_id)


@router.get(
    "/geography/boundaries",
    summary="Serve simplified EPSG:4326 GeoJSON polygons for India admin levels",
)
def read_admin_boundaries(
    level: str = Query(default="state"),
    bbox: str | None = Query(default=None, description="EPSG:4326 minx,miny,maxx,maxy"),
    parent_id: int | None = Query(default=None),
    state_name: str | None = Query(default=None),
    simplify_deg: float = Query(default=0.02, ge=0.0, le=0.5),
    limit: int = Query(default=800, ge=1, le=2000),
    db: Session = Depends(get_db),  # noqa: B008
) -> JSONResponse:
    payload: dict[str, Any] = get_admin_boundaries_geojson(
        db,
        level=level,
        bbox=bbox,
        parent_id=parent_id,
        state_name=state_name,
        simplify_deg=simplify_deg,
        limit=limit,
    )
    return JSONResponse(content=payload)


@router.get(
    "/geography/tiles/{level}/{z}/{x}/{y}.mvt",
    summary="PostGIS ST_AsMVT vector tile server for national India boundaries",
)
def read_admin_mvt_tile(
    level: str,
    z: int,
    x: int,
    y: int,
    db: Session = Depends(get_db),  # noqa: B008
) -> Response:
    tile_bytes = get_admin_mvt_tile(db, level=level, z=z, x=x, y=y)
    return Response(
        content=tile_bytes,
        media_type="application/vnd.mapbox-vector-tile",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get(
    "/hazards",
    response_model=list[HazardTaxonomyItem],
    summary="List standardized multi-hazard taxonomy categories & subtypes",
)
def read_hazard_taxonomy(
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),  # noqa: B008
) -> list[HazardTaxonomyItem]:
    return list_hazard_taxonomy(db, category=category)


@router.get(
    "/predictions/readiness",
    response_model=list[HazardModelReadinessItem],
    summary="Independent hazard-specific ML model readiness & blockers (no fabricated scores)",
)
def read_prediction_readiness(
    db: Session = Depends(get_db),  # noqa: B008
) -> list[HazardModelReadinessItem]:
    return list_model_readiness(db)


@router.get(
    "/disasters",
    response_model=HistoricalDisasterListResponse,
    summary="Query unified India-wide historical disaster registry",
)
def read_historical_disasters(
    hazard_category: str | None = Query(default=None),
    hazard_id: str | None = Query(default=None),
    state_name: str | None = Query(default=None),
    district_name: str | None = Query(default=None),
    year_from: int | None = Query(default=None),
    year_to: int | None = Query(default=None),
    severity: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    source_org: str | None = Query(default=None),
    q: str | None = Query(default=None),
    bbox: str | None = Query(default=None),
    has_images: bool | None = Query(default=None),
    verified_images_only: bool = Query(default=False),
    include_test_data: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),  # noqa: B008
) -> HistoricalDisasterListResponse:
    return list_historical_disasters(
        db,
        hazard_category=hazard_category,
        hazard_id=hazard_id,
        state_name=state_name,
        district_name=district_name,
        year_from=year_from,
        year_to=year_to,
        severity=severity,
        verification_status=verification_status,
        source_org=source_org,
        q=q,
        bbox=bbox,
        has_images=has_images,
        verified_images_only=verified_images_only,
        include_test_data=include_test_data,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/disasters/geojson",
    summary="Serve filtered EPSG:4326 GeoJSON points & cyclone tracks for National MapLibre",
)
def read_historical_disasters_geojson(
    hazard_category: str | None = Query(default=None),
    hazard_id: str | None = Query(default=None),
    state_name: str | None = Query(default=None),
    district_name: str | None = Query(default=None),
    year_from: int | None = Query(default=None),
    year_to: int | None = Query(default=None),
    severity: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    source_org: str | None = Query(default=None),
    q: str | None = Query(default=None),
    bbox: str | None = Query(default=None),
    has_images: bool | None = Query(default=None),
    verified_images_only: bool = Query(default=False),
    include_tracks: bool = Query(default=True),
    limit: int = Query(default=1500, ge=1, le=3000),
    db: Session = Depends(get_db),  # noqa: B008
) -> JSONResponse:
    return JSONResponse(
        content=get_historical_disasters_geojson(
            db,
            hazard_category=hazard_category,
            hazard_id=hazard_id,
            state_name=state_name,
            district_name=district_name,
            year_from=year_from,
            year_to=year_to,
            severity=severity,
            verification_status=verification_status,
            source_org=source_org,
            q=q,
            bbox=bbox,
            has_images=has_images,
            verified_images_only=verified_images_only,
            include_tracks=include_tracks,
            limit=limit,
        )
    )


@router.get(
    "/disasters/timeline",
    response_model=DisasterTimelineResponse,
    summary="Annual multi-hazard historical event distribution timeline",
)
def read_disaster_timeline(
    hazard_category: str | None = Query(default=None),
    state_name: str | None = Query(default=None),
    db: Session = Depends(get_db),  # noqa: B008
) -> DisasterTimelineResponse:
    return get_historical_disaster_timeline(
        db, hazard_category=hazard_category, state_name=state_name
    )


@router.get(
    "/disasters/{disaster_id}",
    response_model=HistoricalDisasterDetailResponse,
    summary="Inspect single historical disaster with multi-source evidence & audit reviews",
)
def read_historical_disaster_detail(
    disaster_id: uuid.UUID,
    db: Session = Depends(get_db),  # noqa: B008
) -> HistoricalDisasterDetailResponse:
    return get_historical_disaster_detail(db, disaster_id)


@router.post(
    "/disasters/{disaster_id}/review",
    response_model=HistoricalDisasterSummary,
    summary="Officer verification / conflict review on a historical disaster record",
)
def submit_disaster_review(
    disaster_id: uuid.UUID,
    payload: DisasterReviewRequest,
    actor: ActorContext = Depends(require_permission("incidents:verify")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> HistoricalDisasterSummary:
    try:
        updated = review_historical_disaster(
            db,
            disaster_id=disaster_id,
            new_status=payload.verification_status,
            confidence_level=payload.confidence_level,
            reason=payload.reason,
            actor=actor,
        )
    except ValueError as exc:
        err_code = (
            status.HTTP_404_NOT_FOUND
            if "not found" in str(exc).lower()
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        raise HTTPException(status_code=err_code, detail=str(exc)) from exc
    return HistoricalDisasterSummary.model_validate(updated)


@router.post(
    "/disasters/{disaster_id}/images",
    response_model=HistoricalDisasterImageItem,
    status_code=status.HTTP_201_CREATED,
    summary="Attach an unverified evidence image to a historical disaster (officer staging)",
)
def create_disaster_image(
    disaster_id: uuid.UUID,
    payload: StageDisasterImageRequest,
    actor: ActorContext = Depends(require_permission("incidents:manage")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> HistoricalDisasterImageItem:
    try:
        img = stage_disaster_image(db, disaster_id=disaster_id, payload=payload, actor=actor)
    except ValueError as exc:
        msg = str(exc)
        err_code = (
            status.HTTP_404_NOT_FOUND
            if "not found" in msg.lower()
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(status_code=err_code, detail=msg) from exc
    return HistoricalDisasterImageItem.model_validate(img)


@router.post(
    "/disasters/{disaster_id}/images/{image_id}/verify",
    response_model=HistoricalDisasterImageItem,
    summary="Verify or reject a staged historical disaster image and assign classification",
)
def verify_disaster_image_endpoint(
    disaster_id: uuid.UUID,
    image_id: uuid.UUID,
    payload: VerifyDisasterImageRequest,
    actor: ActorContext = Depends(require_permission("incidents:verify")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> HistoricalDisasterImageItem:
    try:
        img = verify_disaster_image(
            db, disaster_id=disaster_id, image_id=image_id, payload=payload, actor=actor
        )
    except ValueError as exc:
        msg = str(exc)
        err_code = (
            status.HTTP_404_NOT_FOUND
            if "not found" in msg.lower()
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        raise HTTPException(status_code=err_code, detail=msg) from exc
    return HistoricalDisasterImageItem.model_validate(img)


@router.get(
    "/map/layers/{layer_name}",
    summary="Serve clipped open-license Natural Earth India base layers (EPSG:4326)",
)
def read_national_map_layer(
    layer_name: str,
    bbox: str | None = Query(default=None),
    limit: int = Query(default=2000, ge=1, le=5000),
) -> JSONResponse:
    return JSONResponse(
        content=get_national_map_layer_geojson(layer_name, bbox=bbox, limit=limit),
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get(
    "/data-sources",
    response_model=list[NationalDatasetItem],
    summary="List all investigated Indian & International disaster data sources",
)
def read_national_datasets(
    scope: str | None = Query(default=None),
    integration_status: str | None = Query(default=None),
    db: Session = Depends(get_db),  # noqa: B008
) -> list[NationalDatasetItem]:
    return list_national_datasets(db, scope=scope, integration_status=integration_status)


@router.get(
    "/data-quality",
    response_model=NationalDataQualityResponse,
    summary="Inspect completeness, missing fields, verification coverage & gaps",
)
def read_national_data_quality(
    db: Session = Depends(get_db),  # noqa: B008
) -> NationalDataQualityResponse:
    return get_national_data_quality(db)


@router.get(
    "/digital-twin/layers",
    response_model=list[NationalDigitalTwinLayerItem],
    summary="List national & pilot digital twin layers with explicit readiness & limitations",
)
def read_digital_twin_layers(
    layer_group: str | None = Query(default=None),
    db: Session = Depends(get_db),  # noqa: B008
) -> list[NationalDigitalTwinLayerItem]:
    return list_digital_twin_layers(db, layer_group=layer_group)


@router.get(
    "/ingestion/jobs",
    response_model=list[HistoricalIngestionJobResponse],
    summary="List historical event ingestion staging & publication jobs",
)
def read_ingestion_jobs(
    actor: ActorContext = Depends(require_permission("operations:view")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[HistoricalIngestionJobResponse]:
    _ = actor
    jobs = list_ingestion_jobs(db)
    return [HistoricalIngestionJobResponse.model_validate(j) for j in jobs]


@router.post(
    "/ingestion/jobs/stage",
    response_model=HistoricalIngestionJobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Stage CSV/GeoJSON historical disaster upload for human validation & deduplication",
)
def stage_national_ingestion_job(
    payload: StageHistoricalIngestionRequest,
    actor: ActorContext = Depends(require_permission("incidents:verify")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> HistoricalIngestionJobResponse:
    raw = payload.content_text.encode("utf-8")
    try:
        job = stage_historical_ingestion(
            db,
            filename=payload.filename,
            raw_bytes=raw,
            source_name=payload.source_name,
            actor=actor,
            is_test_data=payload.is_test_data,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Failed to parse historical dataset: {exc}",
        ) from exc
    return HistoricalIngestionJobResponse.model_validate(job)


@router.post(
    "/ingestion/jobs/{job_id}/publish",
    response_model=HistoricalIngestionJobResponse,
    summary="Approve and publish staged historical ingestion job into disaster registry",
)
def approve_national_ingestion_job(
    job_id: uuid.UUID,
    actor: ActorContext = Depends(require_permission("incidents:verify")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> HistoricalIngestionJobResponse:
    try:
        job = publish_historical_ingestion_job(db, job_id=job_id, actor=actor)
    except ValueError as exc:
        err_code = (
            status.HTTP_404_NOT_FOUND
            if "not found" in str(exc).lower()
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(status_code=err_code, detail=str(exc)) from exc
    return HistoricalIngestionJobResponse.model_validate(job)


@router.post(
    "/ingestion/jobs/{job_id}/rollback",
    response_model=HistoricalIngestionJobResponse,
    summary="Roll back a published historical ingestion job & clean exclusive records",
)
def rollback_national_ingestion(
    job_id: uuid.UUID,
    payload: RollbackJobRequest,
    actor: ActorContext = Depends(require_permission("incidents:verify")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> HistoricalIngestionJobResponse:
    try:
        job = rollback_historical_ingestion_job(
            db, job_id=job_id, actor=actor, reason=payload.reason
        )
    except ValueError as exc:
        err_code = (
            status.HTTP_404_NOT_FOUND
            if "not found" in str(exc).lower()
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(status_code=err_code, detail=str(exc)) from exc
    return HistoricalIngestionJobResponse.model_validate(job)
