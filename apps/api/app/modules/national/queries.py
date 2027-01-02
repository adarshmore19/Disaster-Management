"""Query and spatial PostGIS tile/GeoJSON services for the National Multi-Hazard platform."""

from __future__ import annotations

import json
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import and_, case, exists, extract, func, or_, select, text
from sqlalchemy.orm import Session

from app.models.national import (
    NATIONAL_SRID,
    AdminBoundaryVersion,
    AdminUnit,
    HazardModelRegistry,
    HazardTaxonomy,
    HistoricalDisaster,
    HistoricalDisasterAttribution,
    HistoricalDisasterImage,
    HistoricalDisasterSource,
    HistoricalIngestionJob,
    HistoricalVerificationReview,
    NationalDatasetCatalog,
    NationalDigitalTwinLayer,
)
from app.schemas.national import (
    AdminBoundaryVersionItem,
    AdminUnitDetailResponse,
    AdminUnitListResponse,
    AdminUnitSummary,
    DataQualityGapItem,
    DisasterTimelineBucket,
    DisasterTimelineResponse,
    HazardCountItem,
    HazardModelReadinessItem,
    HazardTaxonomyItem,
    HistoricalDisasterDetailResponse,
    HistoricalDisasterImageItem,
    HistoricalDisasterListResponse,
    HistoricalDisasterSourceItem,
    HistoricalDisasterSummary,
    HistoricalVerificationReviewItem,
    NationalDataQualityResponse,
    NationalDatasetItem,
    NationalDigitalTwinLayerItem,
    NationalLevelCount,
    NationalOverviewResponse,
    StateDisasterCountItem,
    VerificationCountItem,
)


def parse_bbox_4326(bbox: str | None) -> tuple[float, float, float, float] | None:
    if not bbox:
        return None
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="bbox must be minx,miny,maxx,maxy",
        )
    try:
        minx, miny, maxx, maxy = (float(p) for p in parts)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="bbox coordinates must be numbers",
        ) from exc
    if minx >= maxx or miny >= maxy:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="bbox must have minx < maxx and miny < maxy",
        )
    return minx, miny, maxx, maxy


def get_national_overview(db: Session) -> NationalOverviewResponse:
    level_rows = db.execute(
        select(AdminUnit.level, func.count(AdminUnit.id))
        .where(AdminUnit.is_current.is_(True))
        .group_by(AdminUnit.level)
    ).all()
    admin_counts = [NationalLevelCount(level=str(r[0]), count=int(r[1])) for r in level_rows]
    level_dict = {item.level: item.count for item in admin_counts}

    total_dis = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                HistoricalDisaster.is_test_data.is_(False)
            )
        ).scalar_one()
    )
    total_src = int(db.execute(select(func.count(HistoricalDisasterSource.id))).scalar_one())
    verified_dis = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                HistoricalDisaster.is_test_data.is_(False),
                HistoricalDisaster.verification_status == "VERIFIED",
            )
        ).scalar_one()
    )
    conflicted_dis = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                HistoricalDisaster.is_test_data.is_(False),
                HistoricalDisaster.conflicting_reports_flag.is_(True),
            )
        ).scalar_one()
    )

    tax_subtypes = int(db.execute(select(func.count(HazardTaxonomy.id))).scalar_one())
    tax_cats = int(
        db.execute(select(func.count(func.distinct(HazardTaxonomy.parent_category)))).scalar_one()
    )
    total_ds = int(db.execute(select(func.count(NationalDatasetCatalog.id))).scalar_one())
    int_ds = int(
        db.execute(
            select(func.count(NationalDatasetCatalog.id)).where(
                NationalDatasetCatalog.integration_status == "INTEGRATED"
            )
        ).scalar_one()
    )

    haz_rows = db.execute(
        select(
            HistoricalDisaster.hazard_category,
            func.count(HistoricalDisaster.id),
            func.sum(HistoricalDisaster.deaths),
        )
        .where(HistoricalDisaster.is_test_data.is_(False))
        .group_by(HistoricalDisaster.hazard_category)
        .order_by(func.count(HistoricalDisaster.id).desc())
    ).all()
    by_hazard = [
        HazardCountItem(
            hazard_category=str(r[0]),
            count=int(r[1]),
            total_deaths=int(r[2]) if r[2] is not None else None,
        )
        for r in haz_rows
    ]

    ver_rows = db.execute(
        select(HistoricalDisaster.verification_status, func.count(HistoricalDisaster.id))
        .where(HistoricalDisaster.is_test_data.is_(False))
        .group_by(HistoricalDisaster.verification_status)
        .order_by(func.count(HistoricalDisaster.id).desc())
    ).all()
    by_verification = [
        VerificationCountItem(verification_status=str(r[0]), count=int(r[1])) for r in ver_rows
    ]

    crit_expr = func.sum(
        case(
            (HistoricalDisaster.severity.in_(["critical", "catastrophic"]), 1),
            else_=0,
        )
    )
    st_rows = db.execute(
        select(
            HistoricalDisaster.state_name,
            func.count(HistoricalDisaster.id),
            crit_expr,
            func.sum(HistoricalDisaster.deaths),
        )
        .where(
            HistoricalDisaster.is_test_data.is_(False),
            HistoricalDisaster.state_name.is_not(None),
        )
        .group_by(HistoricalDisaster.state_name)
        .order_by(func.count(HistoricalDisaster.id).desc())
        .limit(12)
    ).all()
    top_states = [
        StateDisasterCountItem(
            state_name=str(r[0]),
            count=int(r[1]),
            critical_or_catastrophic=int(r[2] or 0),
            total_deaths=int(r[3]) if r[3] is not None else None,
        )
        for r in st_rows
    ]

    return NationalOverviewResponse(
        admin_counts=admin_counts,
        chandrapur_pilot_localities=level_dict.get("village", 0),
        chandrapur_pilot_talukas=level_dict.get("subdistrict", 0),
        total_historical_disasters=total_dis,
        total_source_evidences=total_src,
        verified_disasters=verified_dis,
        conflicted_disasters=conflicted_dis,
        hazard_taxonomy_categories=tax_cats,
        hazard_taxonomy_subtypes=tax_subtypes,
        integrated_datasets=int_ds,
        total_registered_datasets=total_ds,
        by_hazard=by_hazard,
        by_verification=by_verification,
        top_states=top_states,
        epistemic_notice=(
            "Historical records reflect real integrated international and open catalogs "
            "(NOAA NGDC Earthquakes & Tsunamis, USGS ComCat M>=5.0, NOAA IBTrACS North "
            "Indian Ocean, NASA EONET). Missing impact fields stay NULL; ML risk models "
            "remain gated on verified hazard-specific training labels."
        ),
    )


def search_admin_units(
    db: Session,
    *,
    q: str | None = None,
    level: str | None = None,
    parent_id: int | None = None,
    state_name: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> AdminUnitListResponse:
    conds: list[Any] = [AdminUnit.is_current.is_(True)]
    if level:
        conds.append(AdminUnit.level == level)
    if parent_id is not None:
        conds.append(AdminUnit.parent_id == parent_id)
    if state_name:
        conds.append(func.lower(AdminUnit.state_name) == state_name.strip().lower())
    if q:
        pat = f"%{q.strip().lower()}%"
        conds.append(
            or_(
                func.lower(AdminUnit.name).like(pat),
                func.lower(func.coalesce(AdminUnit.lgd_code, "")).like(pat),
                func.lower(func.coalesce(AdminUnit.census_2011_code, "")).like(pat),
                func.lower(func.coalesce(AdminUnit.canonical_code, "")).like(pat),
                func.lower(func.coalesce(AdminUnit.state_name, "")).like(pat),
            )
        )

    where_clause = and_(*conds)
    total = int(
        db.execute(select(func.count(AdminUnit.id)).where(where_clause)).scalar_one()
    )
    rows = db.execute(
        select(AdminUnit)
        .where(where_clause)
        .order_by(AdminUnit.level, AdminUnit.name)
        .limit(limit)
        .offset(offset)
    ).scalars().all()
    return AdminUnitListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[AdminUnitSummary.model_validate(r) for r in rows],
    )


def get_admin_unit_detail(db: Session, unit_id: int) -> AdminUnitDetailResponse:
    row = db.execute(
        select(
            AdminUnit,
            func.ST_AsGeoJSON(func.ST_SimplifyPreserveTopology(AdminUnit.geom, 0.005), 5),
        )
        .where(AdminUnit.id == unit_id)
        .limit(1)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admin unit not found")
    unit: AdminUnit = row[0]
    geom_json = json.loads(row[1]) if row[1] else None

    parent = db.get(AdminUnit, unit.parent_id) if unit.parent_id else None
    children_total = int(
        db.execute(
            select(func.count(AdminUnit.id)).where(
                AdminUnit.parent_id == unit.id, AdminUnit.is_current.is_(True)
            )
        ).scalar_one()
    )
    children = db.execute(
        select(AdminUnit)
        .where(AdminUnit.parent_id == unit.id, AdminUnit.is_current.is_(True))
        .order_by(AdminUnit.name)
        .limit(100)
    ).scalars().all()

    if unit.level == "country":
        dis_filter = HistoricalDisaster.country_iso3 == unit.country_iso3
    elif unit.level == "state":
        dis_filter = or_(
            HistoricalDisaster.primary_admin_unit_id == unit.id,
            func.lower(func.coalesce(HistoricalDisaster.state_name, "")) == unit.name.lower(),
        )
    elif unit.level == "district":
        dis_filter = or_(
            HistoricalDisaster.primary_admin_unit_id == unit.id,
            and_(
                func.lower(func.coalesce(HistoricalDisaster.district_name, ""))
                == unit.name.lower(),
                func.lower(func.coalesce(HistoricalDisaster.state_name, ""))
                == (unit.state_name or "").lower(),
            ),
        )
    else:
        dis_filter = HistoricalDisaster.primary_admin_unit_id == unit.id

    dis_cnt = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                dis_filter, HistoricalDisaster.is_test_data.is_(False)
            )
        ).scalar_one()
    )
    recent_dis = db.execute(
        select(HistoricalDisaster)
        .where(dis_filter, HistoricalDisaster.is_test_data.is_(False))
        .order_by(HistoricalDisaster.start_date.desc().nullslast())
        .limit(15)
    ).scalars().all()

    versions = db.execute(
        select(AdminBoundaryVersion).where(
            or_(
                AdminBoundaryVersion.admin_unit_id == unit.id,
                AdminBoundaryVersion.predecessor_unit_id == unit.id,
            )
        )
    ).scalars().all()

    return AdminUnitDetailResponse(
        unit=AdminUnitSummary.model_validate(unit),
        parent=AdminUnitSummary.model_validate(parent) if parent else None,
        children=[AdminUnitSummary.model_validate(c) for c in children],
        children_total=children_total,
        disaster_count=dis_cnt,
        recent_disasters=[HistoricalDisasterSummary.model_validate(d) for d in recent_dis],
        boundary_versions=[AdminBoundaryVersionItem.model_validate(v) for v in versions],
        geometry_geojson=geom_json,
    )


def get_admin_boundaries_geojson(
    db: Session,
    *,
    level: str = "state",
    bbox: str | None = None,
    parent_id: int | None = None,
    state_name: str | None = None,
    simplify_deg: float = 0.02,
    limit: int = 800,
) -> dict[str, Any]:
    bounds = parse_bbox_4326(bbox)
    conds: list[Any] = [
        AdminUnit.level == level,
        AdminUnit.is_current.is_(True),
        AdminUnit.geom.is_not(None),
    ]
    if parent_id is not None:
        conds.append(AdminUnit.parent_id == parent_id)
    if state_name:
        conds.append(
            func.lower(func.coalesce(AdminUnit.state_name, "")) == state_name.strip().lower()
        )
    if bounds is not None:
        env = func.ST_MakeEnvelope(*bounds, NATIONAL_SRID)
        conds.append(func.ST_Intersects(AdminUnit.geom, env))

    geom_expr = (
        func.ST_SimplifyPreserveTopology(AdminUnit.geom, simplify_deg)
        if simplify_deg > 0
        else AdminUnit.geom
    )
    rows = (
        db.execute(
            select(
                AdminUnit.id.label("id"),
                AdminUnit.parent_id.label("parent_id"),
                AdminUnit.level.label("level"),
                AdminUnit.name.label("name"),
                AdminUnit.canonical_code.label("canonical_code"),
                AdminUnit.lgd_code.label("lgd_code"),
                AdminUnit.state_name.label("state_name"),
                AdminUnit.district_name.label("district_name"),
                AdminUnit.area_sq_km.label("area_sq_km"),
                AdminUnit.verification_status.label("verification_status"),
                AdminUnit.pilot_district_id.label("pilot_district_id"),
                func.ST_AsGeoJSON(geom_expr, 5).label("geom_geojson"),
            )
            .where(and_(*conds))
            .order_by(AdminUnit.name)
            .limit(limit)
        )
        .mappings()
        .all()
    )

    features = []
    for r in rows:
        if not r["geom_geojson"]:
            continue
        features.append(
            {
                "type": "Feature",
                "id": r["id"],
                "geometry": json.loads(str(r["geom_geojson"])),
                "properties": {
                    "id": r["id"],
                    "parent_id": r["parent_id"],
                    "level": r["level"],
                    "name": r["name"],
                    "canonical_code": r["canonical_code"],
                    "lgd_code": r["lgd_code"],
                    "state_name": r["state_name"],
                    "district_name": r["district_name"],
                    "area_sq_km": r["area_sq_km"],
                    "verification_status": r["verification_status"],
                    "pilot_district_id": r["pilot_district_id"],
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "metadata": {"level": level, "srid": "EPSG:4326", "count": len(features)},
        "features": features,
    }


def get_admin_mvt_tile(db: Session, *, level: str, z: int, x: int, y: int) -> bytes:
    if level not in {"country", "state", "district", "subdistrict", "village"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported admin level"
        )
    tol = max(0.0, 0.06 / (2 ** max(0, z - 2))) if z < 8 else 0.0
    sql = text(
        """
        WITH bounds AS (SELECT ST_TileEnvelope(:z, :x, :y) AS geom),
        mvtgeom AS (
            SELECT
                au.id,
                au.name,
                au.level,
                au.state_name,
                au.district_name,
                au.canonical_code,
                au.verification_status,
                ST_AsMVTGeom(
                    ST_Transform(
                        CASE
                            WHEN :tol > 0 THEN ST_SimplifyPreserveTopology(au.geom, :tol)
                            ELSE au.geom
                        END,
                        3857
                    ),
                    bounds.geom,
                    4096,
                    64,
                    true
                ) AS geom
            FROM admin_units au, bounds
            WHERE au.level = :level
              AND au.is_current = true
              AND au.geom IS NOT NULL
              AND au.geom && ST_Transform(bounds.geom, 4326)
        )
        SELECT COALESCE(ST_AsMVT(mvtgeom.*, :layer_name, 4096, 'geom'), ''::bytea)
        FROM mvtgeom
        WHERE geom IS NOT NULL
        """
    )
    raw: bytes | memoryview = db.execute(
        sql, {"z": z, "x": x, "y": y, "tol": tol, "level": level, "layer_name": level}
    ).scalar_one()
    return bytes(raw)


def list_hazard_taxonomy(
    db: Session, *, category: str | None = None
) -> list[HazardTaxonomyItem]:
    cnt_map = {
        str(r[0]): int(r[1])
        for r in db.execute(
            select(HistoricalDisaster.hazard_id, func.count(HistoricalDisaster.id))
            .where(HistoricalDisaster.is_test_data.is_(False))
            .group_by(HistoricalDisaster.hazard_id)
        ).all()
    }
    stmt = select(HazardTaxonomy).order_by(
        HazardTaxonomy.parent_category, HazardTaxonomy.subtype_name
    )
    if category:
        stmt = stmt.where(HazardTaxonomy.parent_category == category)
    rows = db.execute(stmt).scalars().all()
    items = []
    for r in rows:
        item = HazardTaxonomyItem.model_validate(r)
        item.historical_event_count = cnt_map.get(r.id, 0)
        items.append(item)
    return items


def list_model_readiness(db: Session) -> list[HazardModelReadinessItem]:
    rows = db.execute(select(HazardModelRegistry).order_by(HazardModelRegistry.id)).scalars().all()
    return [HazardModelReadinessItem.model_validate(r) for r in rows]


def _build_disaster_filters(
    *,
    hazard_category: str | None = None,
    hazard_id: str | None = None,
    state_name: str | None = None,
    district_name: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    severity: str | None = None,
    verification_status: str | None = None,
    source_org: str | None = None,
    q: str | None = None,
    bbox: str | None = None,
    has_images: bool | None = None,
    verified_images_only: bool = False,
    include_test_data: bool = False,
) -> list[Any]:
    conds: list[Any] = []
    if not include_test_data:
        conds.append(HistoricalDisaster.is_test_data.is_(False))
    if hazard_category:
        conds.append(HistoricalDisaster.hazard_category == hazard_category)
    if hazard_id:
        conds.append(HistoricalDisaster.hazard_id == hazard_id)
    if state_name:
        conds.append(
            func.lower(func.coalesce(HistoricalDisaster.state_name, ""))
            == state_name.strip().lower()
        )
    if district_name:
        conds.append(
            func.lower(func.coalesce(HistoricalDisaster.district_name, ""))
            == district_name.strip().lower()
        )
    if year_from is not None:
        conds.append(
            HistoricalDisaster.start_date.is_not(None)
        )
        conds.append(extract("year", HistoricalDisaster.start_date) >= year_from)
    if year_to is not None:
        conds.append(
            HistoricalDisaster.start_date.is_not(None)
        )
        conds.append(extract("year", HistoricalDisaster.start_date) <= year_to)
    if severity:
        conds.append(HistoricalDisaster.severity == severity)
    if verification_status:
        conds.append(HistoricalDisaster.verification_status == verification_status)
    if source_org:
        conds.append(
            func.lower(HistoricalDisaster.primary_source_org).like(f"%{source_org.strip().lower()}%")
        )
    if q:
        pat = f"%{q.strip().lower()}%"
        conds.append(
            or_(
                func.lower(HistoricalDisaster.event_name).like(pat),
                func.lower(HistoricalDisaster.event_code).like(pat),
                func.lower(func.coalesce(HistoricalDisaster.state_name, "")).like(pat),
                func.lower(func.coalesce(HistoricalDisaster.district_name, "")).like(pat),
            )
        )
    bounds = parse_bbox_4326(bbox)
    if bounds is not None:
        env = func.ST_MakeEnvelope(*bounds, NATIONAL_SRID)
        conds.append(HistoricalDisaster.point_geom.is_not(None))
        conds.append(func.ST_Intersects(HistoricalDisaster.point_geom, env))
    if verified_images_only:
        conds.append(
            exists(
                select(HistoricalDisasterImage.id).where(
                    HistoricalDisasterImage.disaster_id == HistoricalDisaster.id,
                    HistoricalDisasterImage.verification_status == "VERIFIED",
                    HistoricalDisasterImage.is_broken.is_(False),
                )
            )
        )
    elif has_images is True:
        conds.append(
            exists(
                select(HistoricalDisasterImage.id).where(
                    HistoricalDisasterImage.disaster_id == HistoricalDisaster.id,
                    HistoricalDisasterImage.verification_status != "REJECTED",
                    HistoricalDisasterImage.is_broken.is_(False),
                )
            )
        )
    elif has_images is False:
        conds.append(
            ~exists(
                select(HistoricalDisasterImage.id).where(
                    HistoricalDisasterImage.disaster_id == HistoricalDisaster.id,
                    HistoricalDisasterImage.verification_status != "REJECTED",
                    HistoricalDisasterImage.is_broken.is_(False),
                )
            )
        )
    return conds


def _fetch_disaster_image_stats(
    db: Session, disaster_ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, str | None, bool]]:
    """Return {disaster_id: (active_count, primary_thumbnail_url, has_verified_imagery)}."""
    if not disaster_ids:
        return {}
    imgs = (
        db.execute(
            select(HistoricalDisasterImage)
            .where(
                HistoricalDisasterImage.disaster_id.in_(disaster_ids),
                HistoricalDisasterImage.verification_status != "REJECTED",
                HistoricalDisasterImage.is_broken.is_(False),
            )
            .order_by(
                HistoricalDisasterImage.display_order.asc(),
                HistoricalDisasterImage.created_at.asc(),
            )
        )
        .scalars()
        .all()
    )
    grouped: dict[uuid.UUID, list[HistoricalDisasterImage]] = {}
    for im in imgs:
        grouped.setdefault(im.disaster_id, []).append(im)

    out: dict[uuid.UUID, tuple[int, str | None, bool]] = {}
    for did, items in grouped.items():
        verified = [i for i in items if i.verification_status == "VERIFIED"]
        lead = verified[0] if verified else items[0]
        thumb = lead.thumbnail_path or lead.local_asset_path or lead.source_url
        out[did] = (len(items), thumb, bool(verified))
    return out


def list_historical_disasters(
    db: Session,
    *,
    limit: int = 50,
    offset: int = 0,
    **filters: Any,
) -> HistoricalDisasterListResponse:
    conds = _build_disaster_filters(**filters)
    where_clause = and_(*conds) if conds else text("TRUE")
    total = int(
        db.execute(select(func.count(HistoricalDisaster.id)).where(where_clause)).scalar_one()
    )
    stmt = (
        select(HistoricalDisaster)
        .where(where_clause)
        .order_by(HistoricalDisaster.start_date.desc().nullslast(), HistoricalDisaster.event_name)
        .limit(limit)
        .offset(offset)
    )
    rows = db.execute(stmt).scalars().all()
    stats = _fetch_disaster_image_stats(db, [r.id for r in rows])
    items: list[HistoricalDisasterSummary] = []
    for r in rows:
        summary = HistoricalDisasterSummary.model_validate(r)
        cnt, thumb, has_ver = stats.get(r.id, (0, None, False))
        summary.image_count = cnt
        summary.primary_thumbnail_url = thumb
        summary.has_verified_imagery = has_ver
        items.append(summary)
    return HistoricalDisasterListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=items,
    )


def get_historical_disasters_geojson(
    db: Session,
    *,
    include_tracks: bool = True,
    limit: int = 1500,
    **filters: Any,
) -> dict[str, Any]:
    conds = _build_disaster_filters(**filters)
    conds.append(
        or_(
            HistoricalDisaster.point_geom.is_not(None),
            HistoricalDisaster.footprint_geom.is_not(None),
        )
    )
    rows = (
        db.execute(
            select(
                HistoricalDisaster.id.label("id"),
                HistoricalDisaster.event_code.label("event_code"),
                HistoricalDisaster.event_name.label("event_name"),
                HistoricalDisaster.hazard_id.label("hazard_id"),
                HistoricalDisaster.hazard_category.label("hazard_category"),
                HistoricalDisaster.hazard_subtype.label("hazard_subtype"),
                HistoricalDisaster.start_date.label("start_date"),
                HistoricalDisaster.state_name.label("state_name"),
                HistoricalDisaster.district_name.label("district_name"),
                HistoricalDisaster.location_accuracy.label("location_accuracy"),
                HistoricalDisaster.severity.label("severity"),
                HistoricalDisaster.deaths.label("deaths"),
                HistoricalDisaster.primary_source_org.label("primary_source_org"),
                HistoricalDisaster.verification_status.label("verification_status"),
                HistoricalDisaster.conflicting_reports_flag.label("conflicting_reports_flag"),
                func.ST_AsGeoJSON(HistoricalDisaster.point_geom, 5).label("point_geojson"),
                func.ST_AsGeoJSON(
                    func.ST_SimplifyPreserveTopology(HistoricalDisaster.footprint_geom, 0.03), 4
                ).label("footprint_geojson"),
            )
            .where(and_(*conds))
            .order_by(HistoricalDisaster.start_date.desc().nullslast())
            .limit(limit)
        )
        .mappings()
        .all()
    )

    features: list[dict[str, Any]] = []
    track_features: list[dict[str, Any]] = []
    img_stats = _fetch_disaster_image_stats(db, [r["id"] for r in rows])
    for r in rows:
        sd = r["start_date"]
        img_cnt, img_thumb, img_ver = img_stats.get(r["id"], (0, None, False))
        props = {
            "id": str(r["id"]),
            "event_code": r["event_code"],
            "event_name": r["event_name"],
            "hazard_id": r["hazard_id"],
            "hazard_category": r["hazard_category"],
            "hazard_subtype": r["hazard_subtype"],
            "start_date": sd.isoformat() if sd else None,
            "state_name": r["state_name"],
            "district_name": r["district_name"],
            "location_accuracy": r["location_accuracy"],
            "severity": r["severity"],
            "deaths": r["deaths"],
            "primary_source_org": r["primary_source_org"],
            "verification_status": r["verification_status"],
            "conflicting_reports_flag": r["conflicting_reports_flag"],
            "image_count": img_cnt,
            "primary_thumbnail_url": img_thumb,
            "has_verified_imagery": img_ver,
        }
        if r["point_geojson"]:
            features.append(
                {
                    "type": "Feature",
                    "id": str(r["id"]),
                    "geometry": json.loads(str(r["point_geojson"])),
                    "properties": {**props, "feature_kind": "point"},
                }
            )
        if include_tracks and r["footprint_geojson"]:
            track_features.append(
                {
                    "type": "Feature",
                    "id": f"{r['id']}-track",
                    "geometry": json.loads(str(r["footprint_geojson"])),
                    "properties": {**props, "feature_kind": "footprint_or_track"},
                }
            )

    return {
        "type": "FeatureCollection",
        "metadata": {
            "srid": "EPSG:4326",
            "point_count": len(features),
            "track_count": len(track_features),
        },
        "features": features,
        "track_features": track_features,
    }


def get_historical_disaster_timeline(
    db: Session, *, hazard_category: str | None = None, state_name: str | None = None
) -> DisasterTimelineResponse:
    conds: list[Any] = [
        HistoricalDisaster.is_test_data.is_(False),
        HistoricalDisaster.start_date.is_not(None),
    ]
    if hazard_category:
        conds.append(HistoricalDisaster.hazard_category == hazard_category)
    if state_name:
        conds.append(
            func.lower(func.coalesce(HistoricalDisaster.state_name, ""))
            == state_name.strip().lower()
        )
    yr = extract("year", HistoricalDisaster.start_date).label("yr")
    rows = db.execute(
        select(yr, HistoricalDisaster.hazard_category, func.count(HistoricalDisaster.id))
        .where(and_(*conds))
        .group_by(yr, HistoricalDisaster.hazard_category)
        .order_by(yr)
    ).all()

    by_year: dict[int, DisasterTimelineBucket] = {}
    for y_raw, cat, cnt in rows:
        y = int(y_raw)
        b = by_year.get(y)
        if b is None:
            b = DisasterTimelineBucket(year=y, total=0, by_category={})
            by_year[y] = b
        b.by_category[str(cat)] = b.by_category.get(str(cat), 0) + int(cnt)
        b.total += int(cnt)
    return DisasterTimelineResponse(buckets=list(by_year.values()))


def get_historical_disaster_detail(
    db: Session, disaster_id: uuid.UUID
) -> HistoricalDisasterDetailResponse:
    row = db.execute(
        select(HistoricalDisaster, func.ST_AsGeoJSON(HistoricalDisaster.footprint_geom, 5))
        .where(HistoricalDisaster.id == disaster_id)
        .limit(1)
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Historical disaster not found"
        )
    dis: HistoricalDisaster = row[0]
    fp_json = json.loads(row[1]) if row[1] else None

    attrs = db.execute(
        select(AdminUnit)
        .join(
            HistoricalDisasterAttribution,
            HistoricalDisasterAttribution.admin_unit_id == AdminUnit.id,
        )
        .where(HistoricalDisasterAttribution.disaster_id == dis.id)
    ).scalars().all()
    sources = db.execute(
        select(HistoricalDisasterSource)
        .where(HistoricalDisasterSource.disaster_id == dis.id)
        .order_by(HistoricalDisasterSource.imported_at.desc())
    ).scalars().all()
    reviews = db.execute(
        select(HistoricalVerificationReview)
        .where(HistoricalVerificationReview.disaster_id == dis.id)
        .order_by(HistoricalVerificationReview.reviewed_at.desc())
    ).scalars().all()
    images = db.execute(
        select(HistoricalDisasterImage)
        .where(
            HistoricalDisasterImage.disaster_id == dis.id,
            HistoricalDisasterImage.verification_status != "REJECTED",
        )
        .order_by(
            HistoricalDisasterImage.display_order.asc(),
            HistoricalDisasterImage.created_at.asc(),
        )
    ).scalars().all()

    summary = HistoricalDisasterSummary.model_validate(dis)
    active_imgs = [im for im in images if not im.is_broken]
    verified_imgs = [im for im in active_imgs if im.verification_status == "VERIFIED"]
    summary.image_count = len(active_imgs)
    summary.has_verified_imagery = bool(verified_imgs)
    if verified_imgs or active_imgs:
        lead = verified_imgs[0] if verified_imgs else active_imgs[0]
        summary.primary_thumbnail_url = (
            lead.thumbnail_path or lead.local_asset_path or lead.source_url
        )

    return HistoricalDisasterDetailResponse(
        disaster=summary,
        missing_persons=dis.missing_persons,
        affected_households=dis.affected_households,
        affected_villages=dis.affected_villages,
        building_damage=dis.building_damage,
        road_damage=dis.road_damage,
        bridge_damage=dis.bridge_damage,
        infrastructure_damage=dis.infrastructure_damage,
        agricultural_damage_ha=dis.agricultural_damage_ha,
        livestock_losses=dis.livestock_losses,
        economic_loss_usd_thousands=dis.economic_loss_usd_thousands,
        primary_source_url=dis.primary_source_url,
        data_limitations=dis.data_limitations,
        footprint_geojson=fp_json,
        attributions=[AdminUnitSummary.model_validate(a) for a in attrs],
        sources=[HistoricalDisasterSourceItem.model_validate(s) for s in sources],
        reviews=[HistoricalVerificationReviewItem.model_validate(rv) for rv in reviews],
        images=[HistoricalDisasterImageItem.model_validate(im) for im in images],
    )


def list_national_datasets(
    db: Session, *, scope: str | None = None, integration_status: str | None = None
) -> list[NationalDatasetItem]:
    conds: list[Any] = []
    if scope:
        conds.append(NationalDatasetCatalog.scope == scope)
    if integration_status:
        conds.append(NationalDatasetCatalog.integration_status == integration_status)
    rows = db.execute(
        select(NationalDatasetCatalog)
        .where(and_(*conds) if conds else text("TRUE"))
        .order_by(NationalDatasetCatalog.integration_status, NationalDatasetCatalog.name)
    ).scalars().all()
    return [NationalDatasetItem.model_validate(r) for r in rows]


def list_digital_twin_layers(
    db: Session, *, layer_group: str | None = None
) -> list[NationalDigitalTwinLayerItem]:
    stmt = select(NationalDigitalTwinLayer).order_by(
        NationalDigitalTwinLayer.layer_group, NationalDigitalTwinLayer.title
    )
    if layer_group:
        stmt = stmt.where(NationalDigitalTwinLayer.layer_group == layer_group)
    rows = db.execute(stmt).scalars().all()
    return [NationalDigitalTwinLayerItem.model_validate(r) for r in rows]


def get_national_data_quality(db: Session) -> NationalDataQualityResponse:
    base = HistoricalDisaster.is_test_data.is_(False)
    total = int(db.execute(select(func.count(HistoricalDisaster.id)).where(base)).scalar_one())
    missing_deaths = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                base, HistoricalDisaster.deaths.is_(None)
            )
        ).scalar_one()
    )
    missing_coords = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                base, HistoricalDisaster.point_geom.is_(None)
            )
        ).scalar_one()
    )
    district_ver = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                base, HistoricalDisaster.location_accuracy == "district_verified"
            )
        ).scalar_one()
    )
    state_only = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                base, HistoricalDisaster.location_accuracy == "state_verified"
            )
        ).scalar_one()
    )
    approx_loc = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                base, HistoricalDisaster.location_accuracy == "approximate_location"
            )
        ).scalar_one()
    )
    unver = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                base,
                HistoricalDisaster.verification_status.in_(
                    ["RAW", "NEEDS_REVIEW", "PARTIALLY_VERIFIED"]
                ),
            )
        ).scalar_one()
    )
    conflicts = int(
        db.execute(
            select(func.count(HistoricalDisaster.id)).where(
                base, HistoricalDisaster.conflicting_reports_flag.is_(True)
            )
        ).scalar_one()
    )
    total_states = int(
        db.execute(
            select(func.count(AdminUnit.id)).where(AdminUnit.level == "state")
        ).scalar_one()
    )
    states_with_sub = int(
        db.execute(
            select(func.count(func.distinct(AdminUnit.state_name))).where(
                AdminUnit.level == "subdistrict"
            )
        ).scalar_one()
    )

    gaps = [
        DataQualityGapItem(
            dimension="Village & Subdistrict Coverage",
            status="pilot_complete_national_partial",
            detail=(
                "Chandrapur (Maharashtra) has complete 15 Talukas + 1,886 Villages; "
                "remaining states require bulk LGD/Census GIS supply."
            ),
            missing_or_partial_count=max(0, total_states - states_with_sub),
        ),
        DataQualityGapItem(
            dimension="Null Casualty & Socio-Economic Fields",
            status="strictly_null_preserved",
            detail=(
                "Instrumental catalogs (USGS, NASA EONET, IBTrACS) do not supply "
                "fatality tallies; left NULL rather than zero-filled."
            ),
            missing_or_partial_count=missing_deaths,
        ),
        DataQualityGapItem(
            dimension="Indian Agency Portal Authentication",
            status="gated_sources_documented",
            detail=(
                "NDMIS, NRSC Bhuvan, GSI Bhukosh, India-WRIS/NWIC, and LGD CAPTCHA "
                "portals remain documented as gated/manual until credentials are supplied."
            ),
        ),
        DataQualityGapItem(
            dimension="Cross-Catalog Conflicts",
            status="flagged_for_review",
            detail=(
                "Events where multi-source severity/fatality figures diverge remain "
                "flagged with conflicting_reports_flag=true."
            ),
            missing_or_partial_count=conflicts,
        ),
    ]
    return NationalDataQualityResponse(
        total_disasters=total,
        missing_deaths_count=missing_deaths,
        missing_coordinates_count=missing_coords,
        district_verified_count=district_ver,
        state_only_count=state_only,
        approximate_location_count=approx_loc,
        unverified_or_partial_count=unver,
        conflicted_reports_count=conflicts,
        states_with_subdistricts=states_with_sub,
        total_states=total_states,
        gaps=gaps,
    )


def list_ingestion_jobs(
    db: Session, *, limit: int = 30
) -> list[HistoricalIngestionJob]:
    return list(
        db.execute(
            select(HistoricalIngestionJob)
            .order_by(HistoricalIngestionJob.created_at.desc())
            .limit(limit)
        )
        .scalars()
        .all()
    )


NATIONAL_LAYER_FILES: dict[str, tuple[str, str]] = {
    "rivers": ("india_rivers.geojson", "Natural Earth 10m Rivers & Lake Centerlines"),
    "lakes": ("india_lakes.geojson", "Natural Earth 10m Lakes & Reservoirs"),
    "roads": ("india_roads.geojson", "Natural Earth 10m Major Highways & Roads"),
    "railroads": ("india_railroads.geojson", "Natural Earth 10m Rail Network"),
    "populated_places": ("india_populated_places.geojson", "Natural Earth 10m Populated Places"),
}


@lru_cache(maxsize=8)
def _load_national_layer_raw(layer_name: str) -> dict[str, Any]:
    if layer_name not in NATIONAL_LAYER_FILES:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unsupported map layer '{layer_name}'.",
        )
    filename, _ = NATIONAL_LAYER_FILES[layer_name]
    repo_root = Path(__file__).resolve().parents[5]
    path = repo_root / "data" / "raw" / "national" / "layers" / filename
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    return dict(json.loads(path.read_text(encoding="utf-8")))


def _geom_intersects_bbox(geom: dict[str, Any], bounds: tuple[float, float, float, float]) -> bool:
    minx, miny, maxx, maxy = bounds
    gtype = geom.get("type")
    coords = geom.get("coordinates")
    if not coords:
        return False

    def _walk(node: Any) -> bool:
        if isinstance(node, (list, tuple)) and node and isinstance(node[0], (int, float)):
            x, y = float(node[0]), float(node[1])
            return minx <= x <= maxx and miny <= y <= maxy
        if isinstance(node, (list, tuple)):
            return any(_walk(child) for child in node)
        return False

    if gtype == "Point":
        x, y = float(coords[0]), float(coords[1])
        return minx <= x <= maxx and miny <= y <= maxy
    return _walk(coords)


def get_national_map_layer_geojson(
    layer_name: str,
    *,
    bbox: str | None = None,
    limit: int = 2000,
) -> dict[str, Any]:
    """Serve clipped open-license Natural Earth India base-detail GeoJSON layers (EPSG:4326)."""
    if layer_name not in NATIONAL_LAYER_FILES:
        allowed = ", ".join(sorted(NATIONAL_LAYER_FILES))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unsupported map layer '{layer_name}'. Allowed: {allowed}",
        )
    _, attribution = NATIONAL_LAYER_FILES[layer_name]
    raw = _load_national_layer_raw(layer_name)
    features = list(raw.get("features") or [])
    bounds = parse_bbox_4326(bbox)
    if bounds is not None:
        features = [
            f
            for f in features
            if isinstance(f.get("geometry"), dict) and _geom_intersects_bbox(f["geometry"], bounds)
        ]
    limited = features[:limit]
    return {
        "type": "FeatureCollection",
        "metadata": {
            "layer": layer_name,
            "srid": "EPSG:4326",
            "source": attribution,
            "license": "Public Domain (Natural Earth)",
            "returned_count": len(limited),
            "total_available": len(raw.get("features") or []),
        },
        "features": limited,
    }
