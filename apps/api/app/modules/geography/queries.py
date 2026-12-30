"""PostGIS spatial queries transforming EPSG:32644 storage geometries to RFC 7946 GeoJSON."""

from __future__ import annotations

import json
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.data_source import DataSource
from app.models.geography import (
    PILOT_SRID,
    District,
    LgdReconciliationDecision,
    Locality,
    LocalityFeature,
    MonitoringStation,
    RasterDataset,
    RiverSegment,
    Taluka,
)
from app.modules.geography.lgd_service import get_latest_reconciliation_run
from app.schemas.geography import (
    DataSourceSummary,
    DistrictDetailResponse,
    GeoJsonFeature,
    GeoJsonFeatureCollectionResponse,
    LgdDecisionListResponse,
    LgdDecisionSummary,
    LocalityDetailResponse,
    LocalityFeatureItem,
    PaginationMeta,
    RasterDatasetSummary,
)


def parse_bbox(bbox_raw: str | None) -> tuple[float, float, float, float] | None:
    """Parse and validate an EPSG:4326 bbox query parameter 'minx,miny,maxx,maxy'."""
    if bbox_raw is None or not bbox_raw.strip():
        return None
    parts = [p.strip() for p in bbox_raw.split(",")]
    if len(parts) != 4:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="bbox must have exactly 4 comma-separated floats: minx,miny,maxx,maxy",
        )
    try:
        minx, miny, maxx, maxy = (float(p) for p in parts)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="bbox coordinates must be valid numbers",
        ) from exc

    if not (-180.0 <= minx < maxx <= 180.0 and -90.0 <= miny < maxy <= 90.0):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "bbox bounds are invalid or inverted "
                "(expected -180<=minx<maxx<=180, -90<=miny<maxy<=90)"
            ),
        )
    return minx, miny, maxx, maxy


def _bbox_filter_expr(geom_col: Any, bbox: tuple[float, float, float, float]) -> Any:
    minx, miny, maxx, maxy = bbox
    envelope_32644 = func.ST_Transform(
        func.ST_MakeEnvelope(minx, miny, maxx, maxy, 4326),
        PILOT_SRID,
    )
    return func.ST_Intersects(geom_col, envelope_32644)


def _geojson_expr(geom_col: Any, simplify_m: float = 0.0) -> Any:
    target = (
        func.ST_SimplifyPreserveTopology(geom_col, simplify_m)
        if simplify_m > 0
        else geom_col
    )
    return func.ST_AsGeoJSON(func.ST_Transform(target, 4326), 6)


def _to_source_summary(src: DataSource) -> DataSourceSummary:
    return DataSourceSummary(
        id=src.id,
        provider=src.provider,
        dataset_name=src.dataset_name,
        source_url=src.source_url,
        downloaded_at=src.downloaded_at,
        retrieval_method=src.retrieval_method,
        license=src.license,
        source_crs=src.source_crs,
        target_crs=src.target_crs,
        dataset_version=src.dataset_version,
        file_checksum=src.file_checksum,
        geographic_coverage=src.geographic_coverage,
        temporal_coverage=src.temporal_coverage,
        validation_status=src.validation_status,
        record_count=src.record_count,
    )


def list_districts(
    session: Session,
    *,
    limit: int,
    offset: int,
    bbox: tuple[float, float, float, float] | None = None,
    simplify_m: float = 0.0,
) -> GeoJsonFeatureCollectionResponse:
    filters = []
    if bbox is not None:
        filters.append(_bbox_filter_expr(District.geom, bbox))

    total = int(
        session.execute(select(func.count(District.id)).where(*filters)).scalar_one()
    )
    stmt = (
        select(District, _geojson_expr(District.geom, simplify_m).label("geojson"))
        .where(*filters)
        .order_by(District.id)
        .limit(limit)
        .offset(offset)
    )
    rows = session.execute(stmt).all()
    features = [
        GeoJsonFeature(
            id=row.District.id,
            geometry=json.loads(row.geojson),
            properties={
                "id": row.District.id,
                "name": row.District.name,
                "state_name": row.District.state_name,
                "census_2011_code": row.District.census_2011_code,
                "lgd_code": row.District.lgd_code,
                "area_sq_km": row.District.area_sq_km,
                "source_id": str(row.District.source_id),
            },
        )
        for row in rows
    ]
    return GeoJsonFeatureCollectionResponse(
        features=features,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
        metadata={"storage_crs": f"EPSG:{PILOT_SRID}", "output_crs": "EPSG:4326"},
    )


def get_district_detail(session: Session, district_id: int) -> DistrictDetailResponse:
    row = session.execute(
        select(District, _geojson_expr(District.geom, 0.0).label("geojson"))
        .where(District.id == district_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail=f"District {district_id} not found")

    district: District = row.District
    src = session.get(DataSource, district.source_id)
    if src is None:
        raise HTTPException(status_code=500, detail="District source provenance missing")

    taluka_count = int(
        session.execute(
            select(func.count(Taluka.id)).where(Taluka.district_id == district.id)
        ).scalar_one()
    )
    locality_count = int(
        session.execute(
            select(func.count(Locality.id)).where(Locality.district_id == district.id)
        ).scalar_one()
    )

    return DistrictDetailResponse(
        id=district.id,
        name=district.name,
        state_name=district.state_name,
        census_2011_code=district.census_2011_code,
        lgd_code=district.lgd_code,
        area_sq_km=district.area_sq_km,
        taluka_count=taluka_count,
        locality_count=locality_count,
        source=_to_source_summary(src),
        geometry=json.loads(row.geojson),
    )


def list_localities(
    session: Session,
    *,
    limit: int,
    offset: int,
    district_id: int | None = None,
    taluka_id: int | None = None,
    search: str | None = None,
    bbox: tuple[float, float, float, float] | None = None,
    simplify_m: float = 40.0,
) -> GeoJsonFeatureCollectionResponse:
    filters: list[Any] = []
    if district_id is not None:
        filters.append(Locality.district_id == district_id)
    if taluka_id is not None:
        filters.append(Locality.taluka_id == taluka_id)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            Locality.name.ilike(pattern)
            | Locality.census_2011_code.ilike(pattern)
            | Locality.sub_district_name.ilike(pattern)
        )
    if bbox is not None:
        filters.append(_bbox_filter_expr(Locality.geom, bbox))

    total = int(
        session.execute(select(func.count(Locality.id)).where(*filters)).scalar_one()
    )
    stmt = (
        select(Locality, _geojson_expr(Locality.geom, simplify_m).label("geojson"))
        .where(*filters)
        .order_by(Locality.id)
        .limit(limit)
        .offset(offset)
    )
    rows = session.execute(stmt).all()
    features = [
        GeoJsonFeature(
            id=row.Locality.id,
            geometry=json.loads(row.geojson),
            properties={
                "id": row.Locality.id,
                "district_id": row.Locality.district_id,
                "taluka_id": row.Locality.taluka_id,
                "name": row.Locality.name,
                "locality_type": row.Locality.locality_type,
                "census_2011_code": row.Locality.census_2011_code,
                "lgd_code": row.Locality.lgd_code,
                "sub_district_name": row.Locality.sub_district_name,
                "reconciliation_status": row.Locality.reconciliation_status,
                "is_duplicate_name_in_taluka": row.Locality.is_duplicate_name_in_taluka,
                "is_geometry_repaired": row.Locality.is_geometry_repaired,
                "area_sq_km": row.Locality.area_sq_km,
                "centroid_lat": row.Locality.centroid_lat,
                "centroid_lon": row.Locality.centroid_lon,
                "source_id": str(row.Locality.source_id),
            },
        )
        for row in rows
    ]
    return GeoJsonFeatureCollectionResponse(
        features=features,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
        metadata={
            "storage_crs": f"EPSG:{PILOT_SRID}",
            "output_crs": "EPSG:4326",
            "simplify_tolerance_m": simplify_m,
        },
    )


def _to_decision_summary(
    dec: LgdReconciliationDecision, loc: Locality
) -> LgdDecisionSummary:
    return LgdDecisionSummary(
        id=dec.id,
        run_id=dec.run_id,
        locality_id=loc.id,
        locality_name=loc.name,
        sub_district_name=loc.sub_district_name,
        census_2011_code=loc.census_2011_code,
        assigned_lgd_code=loc.lgd_code,
        match_category=dec.match_category,
        candidate_lgd_code=dec.candidate_lgd_code,
        candidate_village_name=dec.candidate_village_name,
        candidate_sub_district=dec.candidate_sub_district,
        matching_rule=dec.matching_rule,
        decision_status=dec.decision_status,
        decided_by=dec.decided_by,
        decided_at=dec.decided_at,
        decision_note=dec.decision_note,
    )


def list_locality_features(
    session: Session, locality_id: int
) -> list[LocalityFeatureItem]:
    loc_exists = session.scalar(select(Locality.id).where(Locality.id == locality_id))
    if loc_exists is None:
        raise HTTPException(status_code=404, detail=f"Locality {locality_id} not found")

    ranked = (
        select(
            LocalityFeature.id.label("lf_id"),
            func.row_number()
            .over(
                partition_by=LocalityFeature.feature_name,
                order_by=(
                    LocalityFeature.processing_timestamp.desc(),
                    LocalityFeature.id.desc(),
                ),
            )
            .label("rn"),
        )
        .where(LocalityFeature.locality_id == locality_id)
        .subquery()
    )
    rows = session.scalars(
        select(LocalityFeature)
        .join(ranked, LocalityFeature.id == ranked.c.lf_id)
        .where(ranked.c.rn == 1)
        .order_by(LocalityFeature.feature_name)
    ).all()
    return [
        LocalityFeatureItem(
            feature_name=row.feature_name,
            feature_value=row.feature_value if row.feature_value is not None else 0.0,
            unit=row.unit,
            source_dataset=row.source_dataset,
            source_id=row.source_id,
            processing_timestamp=row.processing_timestamp,
            processing_version=row.processing_version,
            validity_status=row.validity_status,
            metadata_json=row.metadata_json or {},
        )
        for row in rows
    ]


def get_locality_detail(session: Session, locality_id: int) -> LocalityDetailResponse:
    row = session.execute(
        select(Locality, _geojson_expr(Locality.geom, 0.0).label("geojson")).where(
            Locality.id == locality_id
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Locality {locality_id} not found")

    loc: Locality = row.Locality
    src = session.get(DataSource, loc.source_id)
    if src is None:
        raise HTTPException(status_code=500, detail="Locality source provenance missing")

    latest_dec = session.scalar(
        select(LgdReconciliationDecision)
        .where(LgdReconciliationDecision.locality_id == loc.id)
        .order_by(LgdReconciliationDecision.created_at.desc(), LgdReconciliationDecision.id.desc())
        .limit(1)
    )

    return LocalityDetailResponse(
        id=loc.id,
        district_id=loc.district_id,
        taluka_id=loc.taluka_id,
        name=loc.name,
        locality_type=loc.locality_type,
        census_2011_code=loc.census_2011_code,
        census_2001_code=loc.census_2001_code,
        lgd_code=loc.lgd_code,
        sub_district_name=loc.sub_district_name,
        source_record_id=loc.source_record_id,
        reconciliation_status=loc.reconciliation_status,
        is_duplicate_name_in_taluka=loc.is_duplicate_name_in_taluka,
        is_geometry_repaired=loc.is_geometry_repaired,
        geometry_repair_note=loc.geometry_repair_note,
        area_sq_km=loc.area_sq_km,
        centroid_lat=loc.centroid_lat,
        centroid_lon=loc.centroid_lon,
        source=_to_source_summary(src),
        geometry=json.loads(row.geojson),
        features=list_locality_features(session, loc.id),
        latest_reconciliation_decision=(
            _to_decision_summary(latest_dec, loc) if latest_dec is not None else None
        ),
    )


def list_reconciliation_decisions(
    session: Session,
    *,
    match_category: str | None = None,
    decision_status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> LgdDecisionListResponse:
    latest_run = get_latest_reconciliation_run(session)
    if latest_run is None:
        return LgdDecisionListResponse(
            items=[], pagination=PaginationMeta(total=0, limit=limit, offset=offset)
        )

    filters: list[Any] = [LgdReconciliationDecision.run_id == latest_run.id]
    if match_category:
        filters.append(LgdReconciliationDecision.match_category == match_category)
    if decision_status:
        filters.append(LgdReconciliationDecision.decision_status == decision_status)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            Locality.name.ilike(pattern)
            | Locality.sub_district_name.ilike(pattern)
            | LgdReconciliationDecision.candidate_village_name.ilike(pattern)
        )

    total = int(
        session.execute(
            select(func.count(LgdReconciliationDecision.id))
            .select_from(LgdReconciliationDecision)
            .join(Locality, Locality.id == LgdReconciliationDecision.locality_id)
            .where(*filters)
        ).scalar_one()
    )
    rows = session.execute(
        select(LgdReconciliationDecision, Locality)
        .join(Locality, Locality.id == LgdReconciliationDecision.locality_id)
        .where(*filters)
        .order_by(LgdReconciliationDecision.id)
        .limit(limit)
        .offset(offset)
    ).all()
    items = [_to_decision_summary(row.LgdReconciliationDecision, row.Locality) for row in rows]
    return LgdDecisionListResponse(
        items=items,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


def list_rivers(
    session: Session,
    *,
    limit: int,
    offset: int,
    min_order: int | None = None,
    river_system: str | None = None,
    river_role: str | None = None,
    hydrological_scope: str | None = None,
    bbox: tuple[float, float, float, float] | None = None,
    simplify_m: float = 25.0,
) -> GeoJsonFeatureCollectionResponse:
    filters: list[Any] = []
    if min_order is not None:
        filters.append(RiverSegment.river_order >= min_order)
    if river_system is not None:
        if river_system.lower() == "unclassified":
            filters.append(RiverSegment.river_system.is_(None))
        else:
            filters.append(RiverSegment.river_system == river_system)
    if river_role is not None:
        filters.append(RiverSegment.river_role == river_role)
    if hydrological_scope is not None:
        filters.append(RiverSegment.hydrological_scope == hydrological_scope)
    if bbox is not None:
        filters.append(_bbox_filter_expr(RiverSegment.geom, bbox))

    total = int(
        session.execute(select(func.count(RiverSegment.id)).where(*filters)).scalar_one()
    )
    stmt = (
        select(RiverSegment, _geojson_expr(RiverSegment.geom, simplify_m).label("geojson"))
        .where(*filters)
        .order_by(RiverSegment.river_order.desc().nullslast(), RiverSegment.id)
        .limit(limit)
        .offset(offset)
    )
    rows = session.execute(stmt).all()
    features = [
        GeoJsonFeature(
            id=row.RiverSegment.id,
            geometry=json.loads(row.geojson),
            properties={
                "id": row.RiverSegment.id,
                "source_river_id": row.RiverSegment.source_river_id,
                "main_river_id": row.RiverSegment.main_river_id,
                "next_down_id": row.RiverSegment.next_down_id,
                "name": row.RiverSegment.name,
                "river_system": row.RiverSegment.river_system,
                "river_role": row.RiverSegment.river_role,
                "attribution_confidence": row.RiverSegment.attribution_confidence,
                "attribution_method": row.RiverSegment.attribution_method,
                "attribution_provenance": row.RiverSegment.attribution_provenance,
                "hydrological_scope": row.RiverSegment.hydrological_scope,
                "river_order": row.RiverSegment.river_order,
                "stream_order_type": row.RiverSegment.stream_order_type,
                "length_km": row.RiverSegment.length_km,
                "catchment_sq_km": row.RiverSegment.catchment_sq_km,
                "source_id": str(row.RiverSegment.source_id),
            },
        )
        for row in rows
    ]
    return GeoJsonFeatureCollectionResponse(
        features=features,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
        metadata={"storage_crs": f"EPSG:{PILOT_SRID}", "output_crs": "EPSG:4326"},
    )


def list_stations(
    session: Session,
    *,
    limit: int,
    offset: int,
    verification_status: str | None = None,
    bbox: tuple[float, float, float, float] | None = None,
) -> GeoJsonFeatureCollectionResponse:
    filters: list[Any] = []
    if verification_status:
        filters.append(MonitoringStation.verification_status == verification_status)
    if bbox is not None:
        filters.append(MonitoringStation.geom.is_not(None))
        filters.append(_bbox_filter_expr(MonitoringStation.geom, bbox))

    total = int(
        session.execute(select(func.count(MonitoringStation.id)).where(*filters)).scalar_one()
    )
    stmt = (
        select(
            MonitoringStation,
            func.ST_AsGeoJSON(func.ST_Transform(MonitoringStation.geom, 4326)).label("geojson"),
        )
        .where(*filters)
        .order_by(MonitoringStation.id)
        .limit(limit)
        .offset(offset)
    )
    rows = session.execute(stmt).all()
    features = [
        GeoJsonFeature(
            id=row.MonitoringStation.id,
            geometry=json.loads(row.geojson) if row.geojson is not None else None,
            properties={
                "id": row.MonitoringStation.id,
                "station_code": row.MonitoringStation.station_code,
                "name": row.MonitoringStation.name,
                "river_name": row.MonitoringStation.river_name,
                "basin_name": row.MonitoringStation.basin_name,
                "admin_district": row.MonitoringStation.admin_district,
                "station_type": row.MonitoringStation.station_type,
                "verification_status": row.MonitoringStation.verification_status,
                "is_inside_chandrapur": row.MonitoringStation.is_inside_chandrapur,
                "source_crs": row.MonitoringStation.source_crs,
                "latitude": row.MonitoringStation.latitude,
                "longitude": row.MonitoringStation.longitude,
                "warning_level_m": row.MonitoringStation.warning_level_m,
                "danger_level_m": row.MonitoringStation.danger_level_m,
                "high_flood_level_m": row.MonitoringStation.high_flood_level_m,
                "historical_data_availability": (
                    row.MonitoringStation.historical_data_availability
                ),
                "last_verified_at": (
                    row.MonitoringStation.last_verified_at.isoformat()
                    if row.MonitoringStation.last_verified_at
                    else None
                ),
                "provenance_note": row.MonitoringStation.provenance_note,
                "source_id": str(row.MonitoringStation.source_id),
            },
        )
        for row in rows
    ]
    return GeoJsonFeatureCollectionResponse(
        features=features,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
        metadata={"storage_crs": f"EPSG:{PILOT_SRID}", "output_crs": "EPSG:4326"},
    )


def list_data_sources(session: Session) -> list[DataSourceSummary]:
    sources = session.execute(
        select(DataSource).order_by(DataSource.created_at.desc())
    ).scalars()
    return [_to_source_summary(src) for src in sources]


def list_rasters(session: Session) -> list[RasterDatasetSummary]:
    rows = session.execute(
        select(RasterDataset, DataSource)
        .join(DataSource, RasterDataset.source_id == DataSource.id)
        .order_by(RasterDataset.id)
    ).all()
    return [
        RasterDatasetSummary(
            id=row.RasterDataset.id,
            dataset_kind=row.RasterDataset.dataset_kind,
            tile_id=row.RasterDataset.tile_id,
            raw_file_path=row.RasterDataset.raw_file_path,
            processed_file_path=row.RasterDataset.processed_file_path,
            source_crs=row.RasterDataset.source_crs,
            target_crs=row.RasterDataset.target_crs,
            resolution_m=row.RasterDataset.resolution_m,
            nodata_value=row.RasterDataset.nodata_value,
            acquisition_date=row.RasterDataset.acquisition_date,
            processing_history=row.RasterDataset.processing_history,
            bounds_4326=row.RasterDataset.bounds_4326,
            source=_to_source_summary(row.DataSource),
        )
        for row in rows
    ]
