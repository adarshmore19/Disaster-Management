"""Versioned GIS API endpoints under /api/v1/geography."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, require_operator
from app.db.session import get_db
from app.modules.geography.lgd_service import (
    build_reconciliation_summary,
    export_reconciliation_csv,
    get_latest_reconciliation_run,
    record_manual_decision,
    run_lgd_reconciliation,
)
from app.modules.geography.queries import (
    get_district_detail,
    get_locality_detail,
    list_data_sources,
    list_districts,
    list_localities,
    list_locality_features,
    list_rasters,
    list_reconciliation_decisions,
    list_rivers,
    list_stations,
    parse_bbox,
)
from app.schemas.geography import (
    DataSourceSummary,
    DistrictDetailResponse,
    GeoJsonFeatureCollectionResponse,
    LgdCsvImportRequest,
    LgdDecisionActionRequest,
    LgdDecisionListResponse,
    LgdDecisionSummary,
    LgdReconciliationSummaryResponse,
    LocalityDetailResponse,
    LocalityFeatureItem,
    RasterDatasetSummary,
)

router = APIRouter(prefix="/geography", tags=["geography"])


@router.get(
    "/districts",
    response_model=GeoJsonFeatureCollectionResponse,
    summary="List administrative districts as GeoJSON",
)
def get_districts(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    bbox: str | None = Query(default=None, description="EPSG:4326 bbox: minx,miny,maxx,maxy"),
    simplify_m: float = Query(default=50.0, ge=0.0, le=1000.0),
    db: Session = Depends(get_db),  # noqa: B008
) -> GeoJsonFeatureCollectionResponse:
    return list_districts(
        db,
        limit=limit,
        offset=offset,
        bbox=parse_bbox(bbox),
        simplify_m=simplify_m,
    )


@router.get(
    "/districts/{district_id}",
    response_model=DistrictDetailResponse,
    summary="Get district detail and GeoJSON boundary",
)
def get_district(
    district_id: int,
    db: Session = Depends(get_db),  # noqa: B008
) -> DistrictDetailResponse:
    return get_district_detail(db, district_id)


@router.get(
    "/localities",
    response_model=GeoJsonFeatureCollectionResponse,
    summary="List localities/villages with pagination and bbox filtering",
)
def get_localities(
    limit: int = Query(default=200, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    district_id: int | None = Query(default=None, ge=1),
    taluka_id: int | None = Query(default=None, ge=1),
    search: str | None = Query(default=None, max_length=100),
    bbox: str | None = Query(default=None, description="EPSG:4326 bbox: minx,miny,maxx,maxy"),
    simplify_m: float = Query(default=40.0, ge=0.0, le=500.0),
    db: Session = Depends(get_db),  # noqa: B008
) -> GeoJsonFeatureCollectionResponse:
    return list_localities(
        db,
        limit=limit,
        offset=offset,
        district_id=district_id,
        taluka_id=taluka_id,
        search=search,
        bbox=parse_bbox(bbox),
        simplify_m=simplify_m,
    )


@router.get(
    "/localities/{locality_id}",
    response_model=LocalityDetailResponse,
    summary="Get locality polygon detail, reconciliation provenance, and features",
)
def get_locality(
    locality_id: int,
    db: Session = Depends(get_db),  # noqa: B008
) -> LocalityDetailResponse:
    return get_locality_detail(db, locality_id)


@router.get(
    "/localities/{locality_id}/features",
    response_model=list[LocalityFeatureItem],
    summary="Get extracted terrain, river distance, and land-cover features for a locality",
)
def get_locality_features(
    locality_id: int,
    db: Session = Depends(get_db),  # noqa: B008
) -> list[LocalityFeatureItem]:
    return list_locality_features(db, locality_id)


@router.get(
    "/rivers",
    response_model=GeoJsonFeatureCollectionResponse,
    summary="List river network segments with hydrological attribution and bbox filtering",
)
def get_rivers(
    limit: int = Query(default=500, ge=1, le=3000),
    offset: int = Query(default=0, ge=0),
    min_order: int | None = Query(default=None, ge=1, le=12),
    river_system: str | None = Query(
        default=None, max_length=64, description="Wardha, Wainganga, Pranhita, or unclassified"
    ),
    river_role: str | None = Query(
        default=None, max_length=32, description="mainstem, tributary, or unclassified"
    ),
    hydrological_scope: str | None = Query(
        default=None, max_length=32, description="chandrapur_local or upstream_catchment"
    ),
    bbox: str | None = Query(default=None, description="EPSG:4326 bbox: minx,miny,maxx,maxy"),
    simplify_m: float = Query(default=25.0, ge=0.0, le=500.0),
    db: Session = Depends(get_db),  # noqa: B008
) -> GeoJsonFeatureCollectionResponse:
    return list_rivers(
        db,
        limit=limit,
        offset=offset,
        min_order=min_order,
        river_system=river_system,
        river_role=river_role,
        hydrological_scope=hydrological_scope,
        bbox=parse_bbox(bbox),
        simplify_m=simplify_m,
    )


@router.get(
    "/stations",
    response_model=GeoJsonFeatureCollectionResponse,
    summary="List monitoring station metadata and verified coordinates",
)
def get_stations(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    verification_status: str | None = Query(default=None, max_length=64),
    bbox: str | None = Query(default=None, description="EPSG:4326 bbox: minx,miny,maxx,maxy"),
    db: Session = Depends(get_db),  # noqa: B008
) -> GeoJsonFeatureCollectionResponse:
    return list_stations(
        db,
        limit=limit,
        offset=offset,
        verification_status=verification_status,
        bbox=parse_bbox(bbox),
    )


@router.get(
    "/data-sources",
    response_model=list[DataSourceSummary],
    summary="List registered GIS data sources and checksums",
)
def get_data_sources(
    db: Session = Depends(get_db),  # noqa: B008
) -> list[DataSourceSummary]:
    return list_data_sources(db)


@router.get(
    "/rasters",
    response_model=list[RasterDatasetSummary],
    summary="List registered terrain and land-cover raster datasets",
)
def get_rasters(
    db: Session = Depends(get_db),  # noqa: B008
) -> list[RasterDatasetSummary]:
    return list_rasters(db)


@router.get(
    "/reconciliation/summary",
    response_model=LgdReconciliationSummaryResponse,
    summary="Get live administrative LGD reconciliation status and counts",
)
def get_reconciliation_summary(
    db: Session = Depends(get_db),  # noqa: B008
) -> LgdReconciliationSummaryResponse:
    return LgdReconciliationSummaryResponse(**build_reconciliation_summary(db))


@router.get(
    "/reconciliation/decisions",
    response_model=LgdDecisionListResponse,
    summary="List per-locality LGD reconciliation matches/candidates for operator review",
)
def get_reconciliation_decisions(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    match_category: str | None = Query(default=None, max_length=32),
    decision_status: str | None = Query(default=None, max_length=32),
    search: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),  # noqa: B008
) -> LgdDecisionListResponse:
    return list_reconciliation_decisions(
        db,
        match_category=match_category,
        decision_status=decision_status,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/reconciliation/lgd-csv",
    response_model=LgdReconciliationSummaryResponse,
    summary="Validate an officially exported LGD village CSV and run matching without merging",
)
def upload_lgd_csv_for_reconciliation(
    payload: LgdCsvImportRequest,
    actor: ActorContext = Depends(require_operator),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> LgdReconciliationSummaryResponse:
    created_by = actor.actor_id if actor.authenticated else payload.created_by
    run_lgd_reconciliation(
        db,
        csv_content=payload.csv_content,
        file_name=payload.file_name,
        created_by=created_by,
        apply_exact_matches=payload.apply_exact_matches,
    )
    return LgdReconciliationSummaryResponse(**build_reconciliation_summary(db))


@router.post(
    "/reconciliation/decisions/{decision_id}",
    response_model=LgdDecisionSummary,
    summary="Record manual operator confirm or reject decision with provenance",
)
def review_reconciliation_decision(
    decision_id: int,
    payload: LgdDecisionActionRequest,
    actor: ActorContext = Depends(require_operator),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> LgdDecisionSummary:
    decided_by = actor.actor_id if actor.authenticated else payload.decided_by
    decision, loc = record_manual_decision(
        db,
        decision_id=decision_id,
        action=payload.action,
        decided_by=decided_by,
        lgd_code=payload.lgd_code,
        note=payload.note,
    )
    return LgdDecisionSummary(
        id=decision.id,
        run_id=decision.run_id,
        locality_id=loc.id,
        locality_name=loc.name,
        sub_district_name=loc.sub_district_name,
        census_2011_code=loc.census_2011_code,
        assigned_lgd_code=loc.lgd_code,
        match_category=decision.match_category,
        candidate_lgd_code=decision.candidate_lgd_code,
        candidate_village_name=decision.candidate_village_name,
        candidate_sub_district=decision.candidate_sub_district,
        matching_rule=decision.matching_rule,
        decision_status=decision.decision_status,
        decided_by=decision.decided_by,
        decided_at=decision.decided_at,
        decision_note=decision.decision_note,
    )


@router.get(
    "/reconciliation/report",
    summary="Download administrative reconciliation report (JSON or CSV)",
)
def download_reconciliation_report(
    report_format: Literal["json", "csv"] = Query(default="json", alias="format"),
    db: Session = Depends(get_db),  # noqa: B008
) -> Response:
    if report_format == "csv":
        csv_body = export_reconciliation_csv(db)
        return Response(
            content=csv_body,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": (
                    'attachment; filename="chandrapur_reconciliation_report.csv"'
                )
            },
        )

    latest_run = get_latest_reconciliation_run(db)
    summary = build_reconciliation_summary(db)
    payload = {
        "summary": summary,
        "report": latest_run.report_json if latest_run is not None else {},
    }
    return JSONResponse(
        content=payload,
        headers={
            "Content-Disposition": (
                'attachment; filename="chandrapur_reconciliation_report.json"'
            )
        },
    )

