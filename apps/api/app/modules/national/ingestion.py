"""National administrative geography & real multi-hazard historical ingestion pipelines."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import uuid
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, cast

from shapely import make_valid
from shapely import wkb as shapely_wkb
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, shape
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.auth import ActorContext
from app.models.data_source import DataSource
from app.models.geography import District, Locality, Taluka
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
from app.modules.national.catalogs import (
    DIGITAL_TWIN_LAYER_SEEDS,
    HAZARD_MODEL_SEEDS,
    HAZARD_TAXONOMY_SEEDS,
    NATIONAL_DATASET_SEEDS,
)
from app.modules.operations.common import record_audit_event
from app.schemas.national import StageDisasterImageRequest, VerifyDisasterImageRequest

VALID_VERIFICATION_STATUSES = {
    "RAW",
    "NEEDS_REVIEW",
    "PARTIALLY_VERIFIED",
    "VERIFIED",
    "CONFLICTED",
    "REJECTED",
}

VALID_IMAGE_STATUSES = {"UNVERIFIED", "VERIFIED", "REJECTED"}
VALID_IMAGE_CLASSIFICATIONS = {
    "EVENT_VERIFIED",
    "EVENT_ASSOCIATED",
    "SATELLITE_EVIDENCE",
    "REGIONAL_CONTEXT",
    "ILLUSTRATIVE_ONLY",
    "UNVERIFIED",
}

STATE_ALIASES: dict[str, list[str]] = {
    "Odisha": ["Orissa"],
    "Uttarakhand": ["Uttaranchal"],
    "Tamil Nadu": ["Madras"],
    "Maharashtra": ["Bombay"],
    "West Bengal": ["Bengal"],
    "Puducherry": ["Pondicherry"],
    "Jammu and Kashmir": ["Jammu & Kashmir", "Kashmir"],
    "Andaman and Nicobar Islands": ["Andaman Islands", "Nicobar Islands", "Andaman & Nicobar"],
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _to_multipolygon_wkb(geojson_geom: dict[str, Any]) -> tuple[bytes, float, float]:
    geom = shape(geojson_geom)
    if not geom.is_valid:
        geom = make_valid(geom)
    if isinstance(geom, Polygon):
        geom = MultiPolygon([geom])
    elif not isinstance(geom, MultiPolygon):
        polys = [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]
        if not polys:
            raise ValueError(f"Expected Polygon/MultiPolygon geometry, got {geom.geom_type}")
        geom = MultiPolygon(polys)
    rep = geom.representative_point()
    return bytes(shapely_wkb.dumps(geom)), float(rep.y), float(rep.x)


def _safe_date(year: Any, month: Any = None, day: Any = None) -> tuple[date | None, str]:
    try:
        y = int(year)
    except (TypeError, ValueError):
        return None, "unknown"
    if y < 1 or y > 2100:
        return None, "unknown"
    try:
        m = int(month) if month not in (None, "") else None
    except (TypeError, ValueError):
        m = None
    try:
        d = int(day) if day not in (None, "") else None
    except (TypeError, ValueError):
        d = None
    if m and 1 <= m <= 12:
        if d and 1 <= d <= 31:
            try:
                return date(y, m, d), "exact_day"
            except ValueError:
                return date(y, m, 1), "month_only"
        return date(y, m, 1), "month_only"
    return date(y, 1, 1), "year_only"


def _get_or_create_data_source(
    db: Session,
    *,
    provider: str,
    dataset_name: str,
    source_url: str,
    retrieval_method: str,
    license_name: str,
    source_crs: str,
    checksum: str,
    geographic_coverage: str,
    temporal_coverage: str,
    record_count: int,
    metadata_json: dict[str, Any] | None = None,
) -> DataSource:
    existing = db.execute(
        select(DataSource).where(
            DataSource.provider == provider,
            DataSource.dataset_name == dataset_name,
            DataSource.file_checksum == checksum,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    ds = DataSource(
        provider=provider,
        dataset_name=dataset_name,
        source_url=source_url,
        downloaded_at=datetime.now(UTC),
        retrieval_method=retrieval_method,
        license=license_name,
        source_crs=source_crs,
        target_crs="EPSG:4326",
        dataset_version="national-v1",
        file_checksum=checksum,
        geographic_coverage=geographic_coverage,
        temporal_coverage=temporal_coverage,
        validation_status="validated",
        record_count=record_count,
        metadata_json=metadata_json or {},
    )
    db.add(ds)
    db.flush()
    return ds


def sync_reference_catalogs(db: Session) -> dict[str, int]:
    """Idempotently upsert multi-hazard taxonomy, data sources, models, and digital twin layers."""
    now = datetime.now(UTC)
    for row in HAZARD_TAXONOMY_SEEDS:
        haz_obj = db.get(HazardTaxonomy, row["id"])
        if haz_obj is None:
            haz_obj = HazardTaxonomy(**row, created_at=now)
            db.add(haz_obj)
        else:
            for k, v in row.items():
                setattr(haz_obj, k, v)

    for row in NATIONAL_DATASET_SEEDS:
        ds_obj = db.get(NationalDatasetCatalog, row["id"])
        if ds_obj is None:
            ds_obj = NationalDatasetCatalog(**row)
            db.add(ds_obj)
        else:
            for k, v in row.items():
                if k == "record_count" and ds_obj.record_count > 0 and row["record_count"] == 0:
                    continue
                setattr(ds_obj, k, v)

    for row in HAZARD_MODEL_SEEDS:
        payload = {k: v for k, v in row.items() if k != "subtype_focus"}
        mod_obj = db.get(HazardModelRegistry, payload["id"])
        if mod_obj is None:
            mod_obj = HazardModelRegistry(**payload, updated_at=now)
            db.add(mod_obj)
        else:
            for k, v in payload.items():
                setattr(mod_obj, k, v)
            mod_obj.updated_at = now

    for row in DIGITAL_TWIN_LAYER_SEEDS:
        twin_obj = db.get(NationalDigitalTwinLayer, row["id"])
        if twin_obj is None:
            twin_obj = NationalDigitalTwinLayer(**row)
            db.add(twin_obj)
        else:
            for k, v in row.items():
                setattr(twin_obj, k, v)

    db.flush()
    return {
        "hazards": len(HAZARD_TAXONOMY_SEEDS),
        "datasets": len(NATIONAL_DATASET_SEEDS),
        "models": len(HAZARD_MODEL_SEEDS),
        "twin_layers": len(DIGITAL_TWIN_LAYER_SEEDS),
    }


def _find_admin_match_for_point(
    db: Session, lon: float, lat: float
) -> tuple[AdminUnit | None, str]:
    """Return deepest containing AdminUnit (district preferred, then state) via PostGIS."""
    pt_expr = func.ST_SetSRID(func.ST_MakePoint(lon, lat), NATIONAL_SRID)
    district = db.execute(
        select(AdminUnit)
        .where(
            AdminUnit.level == "district",
            AdminUnit.is_current.is_(True),
            AdminUnit.geom.is_not(None),
            func.ST_Contains(AdminUnit.geom, pt_expr),
        )
        .limit(1)
    ).scalar_one_or_none()
    if district is not None:
        return district, "district_verified"

    state = db.execute(
        select(AdminUnit)
        .where(
            AdminUnit.level == "state",
            AdminUnit.is_current.is_(True),
            AdminUnit.geom.is_not(None),
            func.ST_Contains(AdminUnit.geom, pt_expr),
        )
        .limit(1)
    ).scalar_one_or_none()
    if state is not None:
        return state, "state_verified"

    return None, "approximate_location"


def ingest_national_geography(db: Session, data_root: Path) -> dict[str, int]:
    """Ingest India Country, 36 States/UTs, 736 Districts, and link Chandrapur pilot."""
    nat_dir = data_root / "national"
    adm1_path = nat_dir / "geoboundaries_IND_ADM1_simplified.geojson"
    adm2_path = nat_dir / "geoboundaries_IND_ADM2_simplified.geojson"
    if not adm1_path.exists() or not adm2_path.exists():
        raise FileNotFoundError("Expected geoBoundaries IND ADM1 and ADM2 GeoJSON files")

    adm1_data = json.loads(adm1_path.read_text(encoding="utf-8"))
    adm2_data = json.loads(adm2_path.read_text(encoding="utf-8"))

    ds_adm1 = _get_or_create_data_source(
        db,
        provider="geoBoundaries / William & Mary",
        dataset_name="IND_ADM1_simplified_v6",
        source_url="https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/",
        retrieval_method="api_download",
        license_name="CC BY 2.5 IN",
        source_crs="EPSG:4326",
        checksum=_sha256_file(adm1_path),
        geographic_coverage="India 28 States & 8 Union Territories",
        temporal_coverage="2023-2024",
        record_count=len(adm1_data["features"]),
    )
    ds_adm2 = _get_or_create_data_source(
        db,
        provider="geoBoundaries / William & Mary",
        dataset_name="IND_ADM2_simplified_v6",
        source_url="https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/",
        retrieval_method="api_download",
        license_name="ODbL 1.0",
        source_crs="EPSG:4326",
        checksum=_sha256_file(adm2_path),
        geographic_coverage="India 736 Districts",
        temporal_coverage="2023-2024",
        record_count=len(adm2_data["features"]),
    )

    # 1. Country unit
    india_unit = db.execute(
        select(AdminUnit).where(
            AdminUnit.country_iso3 == "IND",
            AdminUnit.level == "country",
            AdminUnit.canonical_code == "IND",
            AdminUnit.version_tag == "v1",
        )
    ).scalar_one_or_none()
    if india_unit is None:
        india_unit = AdminUnit(
            level="country",
            country_iso3="IND",
            name="India",
            canonical_code="IND",
            centroid_lat=22.5937,
            centroid_lon=78.9629,
            is_current=True,
            version_tag="v1",
            source_id=ds_adm1.id,
            verification_status="verified",
            reference_date=date(2024, 1, 1),
            metadata_json={"states_uts": 36},
        )
        db.add(india_unit)
        db.flush()

    # 2. ADM1 States/UTs
    state_by_shape_id: dict[str, AdminUnit] = {}
    state_by_name: dict[str, AdminUnit] = {}
    states_count = 0
    for feat in adm1_data["features"]:
        props = feat.get("properties") or {}
        name = str(props.get("shapeName") or props.get("Name") or "").strip()
        shape_id = str(props.get("shapeID") or name).strip()
        iso_code = str(props.get("shapeISO") or props.get("ISO_Code") or "").strip() or None
        wkb_bytes, c_lat, c_lon = _to_multipolygon_wkb(feat["geometry"])
        aliases = STATE_ALIASES.get(name, [])
        if iso_code:
            aliases = [*aliases, iso_code]

        unit = db.execute(
            select(AdminUnit).where(
                AdminUnit.country_iso3 == "IND",
                AdminUnit.level == "state",
                AdminUnit.canonical_code == shape_id,
                AdminUnit.version_tag == "v1",
            )
        ).scalar_one_or_none()
        if unit is None:
            unit = AdminUnit(
                parent_id=india_unit.id,
                level="state",
                country_iso3="IND",
                name=name,
                canonical_code=shape_id,
                state_name=name,
                alternate_names=aliases,
                local_names={},
                centroid_lat=c_lat,
                centroid_lon=c_lon,
                geom=func.ST_GeomFromWKB(wkb_bytes, NATIONAL_SRID),
                is_current=True,
                version_tag="v1",
                source_id=ds_adm1.id,
                verification_status="verified",
                reference_date=date(2024, 1, 1),
                metadata_json={"iso_code": iso_code, "adm0_name": "India"},
            )
            db.add(unit)
            db.flush()
        state_by_shape_id[shape_id] = unit
        state_by_name[name.lower()] = unit
        states_count += 1

    # Populate country polygon cleanly using valid buffer(0) union of ADM1 in SQL
    db.execute(
        text(
            "UPDATE admin_units SET geom = ("
            "  SELECT ST_Multi(ST_CollectionExtract(ST_MakeValid(ST_Union(geom)), 3)) "
            "  FROM admin_units WHERE level = 'state' AND geom IS NOT NULL"
            ") WHERE id = :ind_id"
        ),
        {"ind_id": india_unit.id},
    )

    # 3. ADM2 Districts + Chandrapur pilot district link
    pilot_chandrapur = db.execute(
        select(District).where(District.name == "Chandrapur")
    ).scalar_one_or_none()

    district_count = 0
    chandrapur_unit: AdminUnit | None = None
    for feat in adm2_data["features"]:
        props = feat.get("properties") or {}
        name = str(props.get("shapeName") or props.get("Name") or "").strip()
        shape_id = str(props.get("shapeID") or name).strip()
        adm1_id = str(props.get("ADM1_ID") or "").strip()
        adm1_name = str(props.get("ADM1_NAME") or "").strip()
        parent_state = state_by_shape_id.get(adm1_id) or state_by_name.get(adm1_name.lower())
        wkb_bytes, c_lat, c_lon = _to_multipolygon_wkb(feat["geometry"])

        pilot_district_id = (
            pilot_chandrapur.id
            if pilot_chandrapur is not None
            and name.lower() == "chandrapur"
            and (parent_state is None or "maharashtra" in (parent_state.name or "").lower())
            else None
        )

        unit = db.execute(
            select(AdminUnit).where(
                AdminUnit.country_iso3 == "IND",
                AdminUnit.level == "district",
                AdminUnit.canonical_code == shape_id,
                AdminUnit.version_tag == "v1",
            )
        ).scalar_one_or_none()
        if unit is None:
            unit = AdminUnit(
                parent_id=parent_state.id if parent_state else india_unit.id,
                level="district",
                country_iso3="IND",
                name=name,
                canonical_code=shape_id,
                state_name=parent_state.name if parent_state else (adm1_name or None),
                district_name=name,
                alternate_names=[],
                local_names={},
                centroid_lat=c_lat,
                centroid_lon=c_lon,
                geom=func.ST_GeomFromWKB(wkb_bytes, NATIONAL_SRID),
                is_current=True,
                version_tag="v1",
                source_id=ds_adm2.id,
                verification_status="verified",
                reference_date=date(2024, 1, 1),
                pilot_district_id=pilot_district_id,
                metadata_json={"adm1_name": adm1_name, "shape_area_deg2": props.get("Shape_Area")},
            )
            db.add(unit)
            db.flush()
        elif pilot_district_id is not None and unit.pilot_district_id is None:
            unit.pilot_district_id = pilot_district_id

        if pilot_district_id is not None:
            chandrapur_unit = unit
        district_count += 1

    # Compute exact geodesic area_sq_km for states & districts inside PostGIS
    db.execute(
        text(
            "UPDATE admin_units "
            "SET area_sq_km = ROUND("
            "(ST_Area(geom::geography) / 1000000.0)::numeric, 2)::double precision "
            "WHERE level IN ('state', 'district') AND geom IS NOT NULL AND area_sq_km IS NULL"
        )
    )

    # 4. Sync Chandrapur Pilot Talukas (15) & Villages (1,886) into admin_units
    taluka_unit_map: dict[int, AdminUnit] = {}
    subdistrict_count = 0
    village_count = 0
    if chandrapur_unit is not None:
        talukas = db.execute(select(Taluka)).scalars().all()
        for tal in talukas:
            t_code = f"PILOT-TAL-{tal.id}"
            t_unit = db.execute(
                select(AdminUnit).where(
                    AdminUnit.country_iso3 == "IND",
                    AdminUnit.level == "subdistrict",
                    AdminUnit.canonical_code == t_code,
                    AdminUnit.version_tag == "v1",
                )
            ).scalar_one_or_none()
            if t_unit is None:
                geom_expr = func.ST_AsBinary(func.ST_Transform(Taluka.geom, NATIONAL_SRID))
                tal_wkb = cast(
                    bytes,
                    db.execute(select(geom_expr).where(Taluka.id == tal.id)).scalar_one(),
                )
                t_geom = shapely_wkb.loads(bytes(tal_wkb))
                rep = t_geom.representative_point()
                t_unit = AdminUnit(
                    parent_id=chandrapur_unit.id,
                    level="subdistrict",
                    country_iso3="IND",
                    name=tal.name,
                    canonical_code=t_code,
                    state_name="Maharashtra",
                    district_name="Chandrapur",
                    subdistrict_name=tal.name,
                    centroid_lat=float(rep.y),
                    centroid_lon=float(rep.x),
                    geom=func.ST_GeomFromWKB(bytes(tal_wkb), NATIONAL_SRID),
                    is_current=True,
                    version_tag="v1",
                    source_id=tal.source_id,
                    verification_status="verified",
                    pilot_district_id=pilot_chandrapur.id if pilot_chandrapur else None,
                    pilot_taluka_id=tal.id,
                )
                db.add(t_unit)
                db.flush()
            taluka_unit_map[tal.id] = t_unit
            subdistrict_count += 1

        # Optional DataMeet Maharashtra village code index for reconciliation
        mh_codes: dict[str, dict[str, str]] = {}
        mh_csv = data_root / "datameet/mh.csv"
        if mh_csv.exists():
            with mh_csv.open(encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if str(row.get("district_code_2011") or "").strip() == "507":
                        vname = str(row.get("village_name_2011") or "").strip().lower()
                        if vname and vname not in mh_codes:
                            mh_codes[vname] = row

        existing_villages = {
            row.pilot_locality_id
            for row in db.execute(
                select(AdminUnit.pilot_locality_id).where(
                    AdminUnit.level == "village", AdminUnit.pilot_locality_id.is_not(None)
                )
            ).all()
        }
        loc_rows = db.execute(
            select(
                Locality,
                func.ST_AsBinary(func.ST_Transform(Locality.geom, NATIONAL_SRID)),
            )
        ).all()
        for loc_raw, geom_wkb_raw in loc_rows:
            loc = cast(Locality, loc_raw)
            geom_wkb = cast(bytes, geom_wkb_raw)
            if loc.id in existing_villages:
                village_count += 1
                continue
            parent_tal = taluka_unit_map.get(loc.taluka_id) if loc.taluka_id else None
            matched_mh = mh_codes.get(loc.name.strip().lower())
            census_2011 = (
                loc.census_2011_code
                or (
                    str(matched_mh["village_code_2011"]).strip()
                    if matched_mh and matched_mh.get("village_code_2011")
                    else None
                )
            )
            v_unit = AdminUnit(
                parent_id=parent_tal.id if parent_tal else chandrapur_unit.id,
                level="village",
                country_iso3="IND",
                name=loc.name,
                canonical_code=f"PILOT-LOC-{loc.id}",
                lgd_code=loc.lgd_code,
                census_2011_code=census_2011,
                state_name="Maharashtra",
                district_name="Chandrapur",
                subdistrict_name=parent_tal.name if parent_tal else None,
                area_sq_km=loc.area_sq_km,
                centroid_lat=loc.centroid_lat,
                centroid_lon=loc.centroid_lon,
                geom=func.ST_GeomFromWKB(bytes(geom_wkb), NATIONAL_SRID),
                is_current=True,
                version_tag="v1",
                source_id=loc.source_id,
                verification_status="partially_verified",
                pilot_district_id=loc.district_id,
                pilot_taluka_id=loc.taluka_id,
                pilot_locality_id=loc.id,
                metadata_json={
                    "settlement_type": loc.locality_type,
                    "reconciliation_status": loc.reconciliation_status,
                },
            )
            db.add(v_unit)
            village_count += 1
        db.flush()

    # 5. Seed documented boundary version notes
    if db.execute(select(func.count(AdminBoundaryVersion.id))).scalar_one() == 0:
        telangana = state_by_name.get("telangana")
        ap = state_by_name.get("andhra pradesh")
        ladakh = state_by_name.get("ladakh")
        jk = state_by_name.get("jammu and kashmir")
        if telangana and ap:
            db.add(
                AdminBoundaryVersion(
                    admin_unit_id=telangana.id,
                    predecessor_unit_id=ap.id,
                    change_type="state_reorganization_split",
                    effective_date=date(2014, 6, 2),
                    reference_note=(
                        "Telangana carved out of erstwhile Andhra Pradesh "
                        "under Andhra Pradesh Reorganisation Act, 2014."
                    ),
                    source_id=ds_adm1.id,
                )
            )
        if ladakh and jk:
            db.add(
                AdminBoundaryVersion(
                    admin_unit_id=ladakh.id,
                    predecessor_unit_id=jk.id,
                    change_type="union_territory_reorganization",
                    effective_date=date(2019, 10, 31),
                    reference_note=(
                        "Union Territory of Ladakh separated from Jammu & Kashmir "
                        "under J&K Reorganisation Act, 2019."
                    ),
                    source_id=ds_adm1.id,
                )
            )

    # Update catalog counts honestly
    for cat_id, cnt in [
        ("geoboundaries_india_adm1", states_count),
        ("geoboundaries_india_adm2", district_count),
        ("chandrapur_pilot_gis", village_count),
    ]:
        cat = db.get(NationalDatasetCatalog, cat_id)
        if cat:
            cat.record_count = cnt
            cat.last_synced_at = datetime.now(UTC)
            cat.data_source_id = ds_adm1.id if "adm1" in cat_id else ds_adm2.id

    db.flush()
    return {
        "country": 1,
        "states": states_count,
        "districts": district_count,
        "subdistricts": subdistrict_count,
        "villages": village_count,
    }


def _find_duplicate_disaster(
    db: Session,
    *,
    hazard_category: str,
    start_d: date | None,
    lon: float | None,
    lat: float | None,
    day_window: int = 2,
    deg_tol: float = 1.0,
) -> HistoricalDisaster | None:
    if start_d is None or lon is None or lat is None:
        return None
    candidates = db.execute(
        select(HistoricalDisaster).where(
            HistoricalDisaster.hazard_category == hazard_category,
            HistoricalDisaster.start_date.is_not(None),
            HistoricalDisaster.latitude.is_not(None),
            HistoricalDisaster.longitude.is_not(None),
            func.abs(HistoricalDisaster.start_date - start_d) <= day_window,
            func.abs(HistoricalDisaster.latitude - lat) <= deg_tol,
            func.abs(HistoricalDisaster.longitude - lon) <= deg_tol,
        )
    ).scalars().all()
    return candidates[0] if candidates else None


def _upsert_source_record(
    db: Session,
    *,
    disaster: HistoricalDisaster,
    source_org: str,
    source_ref: str,
    source_url: str | None,
    pub_date: date | None,
    reported_deaths: int | None,
    reported_severity: str | None,
    payload: dict[str, Any],
    ingestion_job_id: uuid.UUID | None = None,
) -> bool:
    existing = db.execute(
        select(HistoricalDisasterSource).where(
            HistoricalDisasterSource.source_org == source_org,
            HistoricalDisasterSource.source_event_ref == source_ref,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return False
    conflict_note = None
    if (
        disaster.deaths is not None
        and reported_deaths is not None
        and disaster.deaths != reported_deaths
    ) or (
        reported_severity
        and disaster.severity
        and reported_severity != disaster.severity
        and disaster.primary_source_org != source_org
    ):
        disaster.conflicting_reports_flag = True
        conflict_note = (
            f"Source {source_org} differs on deaths/severity "
            f"(existing={disaster.deaths}/{disaster.severity} "
            f"vs {reported_deaths}/{reported_severity})"
        )

    db.add(
        HistoricalDisasterSource(
            disaster_id=disaster.id,
            ingestion_job_id=ingestion_job_id,
            source_org=source_org,
            source_event_ref=source_ref,
            source_url_or_doi=source_url,
            publication_date=pub_date,
            reported_deaths=reported_deaths,
            reported_severity=reported_severity,
            conflict_notes=conflict_note,
            raw_payload_json=payload,
        )
    )
    return True


def _link_attribution(
    db: Session, disaster: HistoricalDisaster, unit: AdminUnit | None, notes: str
) -> None:
    if unit is None:
        return
    exists = db.execute(
        select(HistoricalDisasterAttribution).where(
            HistoricalDisasterAttribution.disaster_id == disaster.id,
            HistoricalDisasterAttribution.admin_unit_id == unit.id,
        )
    ).scalar_one_or_none()
    if exists is None:
        db.add(
            HistoricalDisasterAttribution(
                disaster_id=disaster.id,
                admin_unit_id=unit.id,
                attribution_level=unit.level,
                verification_status=disaster.verification_status,
                notes=notes,
            )
        )


def _severity_from_damage_order(order: Any, deaths: int | None) -> str:
    if deaths is not None and deaths >= 500:
        return "catastrophic"
    if deaths is not None and deaths >= 50:
        return "critical"
    try:
        o = int(order)
    except (TypeError, ValueError):
        o = 0
    if o >= 4:
        return "catastrophic"
    if o == 3:
        return "critical"
    if o == 2 or (deaths is not None and deaths >= 5):
        return "high"
    if o == 1 or (deaths is not None and deaths >= 1):
        return "medium"
    return "medium"


def ingest_real_national_disasters(db: Session, data_root: Path) -> dict[str, int]:
    """Ingest real NGDC Earthquakes/Tsunamis, USGS Earthquakes, IBTrACS & NASA EONET."""
    nat_dir = data_root / "national"
    counts = {
        "noaa_earthquakes": 0,
        "noaa_tsunamis": 0,
        "usgs_earthquakes": 0,
        "ibtracs_cyclones": 0,
        "nasa_eonet": 0,
        "dedup_merged": 0,
    }

    # 1. NOAA NGDC Significant Earthquakes (India)
    eq_path = nat_dir / "noaa_ngdc_india_earthquakes.json"
    if eq_path.exists():
        items = json.loads(eq_path.read_text(encoding="utf-8")).get("items", [])
        for row in items:
            ref = f"ngdc-eq-{row['id']}"
            if db.execute(
                select(HistoricalDisasterSource.id).where(
                    HistoricalDisasterSource.source_org == "NOAA NCEI/NGDC",
                    HistoricalDisasterSource.source_event_ref == ref,
                )
            ).scalar_one_or_none():
                continue
            lat = float(row["latitude"]) if row.get("latitude") is not None else None
            lon = float(row["longitude"]) if row.get("longitude") is not None else None
            start_d, prec = _safe_date(row.get("year"), row.get("month"), row.get("day"))
            deaths = int(row["deathsTotal"]) if row.get("deathsTotal") is not None else (
                int(row["deaths"]) if row.get("deaths") is not None else None
            )
            injuries = int(row["injuriesTotal"]) if row.get("injuriesTotal") is not None else None
            econ = (
                float(row["damageMillionsDollarsTotal"]) * 1000.0
                if row.get("damageMillionsDollarsTotal") is not None
                else None
            )
            matched_unit, acc = (
                _find_admin_match_for_point(db, lon, lat)
                if lon is not None and lat is not None
                else (None, "unknown_location")
            )
            sev = _severity_from_damage_order(row.get("damageAmountOrderTotal"), deaths)
            loc_label = str(row.get("locationName") or "India").strip()
            mag = row.get("eqMagnitude")
            title = f"Earthquake ({loc_label})" + (f" M{mag}" if mag is not None else "")
            pt_wkb = (
                bytes(shapely_wkb.dumps(Point(lon, lat)))
                if lon is not None and lat is not None
                else None
            )

            dis = HistoricalDisaster(
                event_code=f"IND-NGDC-EQ-{row['id']}",
                event_name=title[:300],
                hazard_id="earthquake",
                hazard_category="geological",
                hazard_subtype="earthquake",
                start_date=start_d,
                end_date=start_d,
                date_precision=prec,
                country_iso3="IND",
                primary_admin_unit_id=matched_unit.id if matched_unit else None,
                state_name=matched_unit.state_name if matched_unit else None,
                district_name=matched_unit.district_name if matched_unit else None,
                location_accuracy=acc,
                latitude=lat,
                longitude=lon,
                point_geom=func.ST_GeomFromWKB(pt_wkb, NATIONAL_SRID) if pt_wkb else None,
                severity=sev,
                original_source_severity=(
                    f"NGDC intensity={row.get('intensity')}, mag={mag}, "
                    f"damageOrder={row.get('damageAmountOrderTotal')}"
                ),
                deaths=deaths,
                injuries=injuries,
                economic_loss_usd_thousands=econ,
                primary_source_org="NOAA NCEI/NGDC",
                primary_source_url=(
                    "https://www.ngdc.noaa.gov/hazel/view/hazards/"
                    f"earthquake/event-more-info/{row['id']}"
                ),
                verification_status="VERIFIED",
                confidence_level="high",
                data_limitations=(
                    "Historical macroseismic fatality counts prior to 1950 "
                    "contain estimation variance."
                ),
            )
            db.add(dis)
            db.flush()
            _upsert_source_record(
                db,
                disaster=dis,
                source_org="NOAA NCEI/NGDC",
                source_ref=ref,
                source_url=dis.primary_source_url,
                pub_date=None,
                reported_deaths=deaths,
                reported_severity=sev,
                payload=row,
            )
            _link_attribution(db, dis, matched_unit, f"Spatial point match ({acc})")
            counts["noaa_earthquakes"] += 1

    # 2. NOAA NGDC Tsunamis (India)
    ts_path = nat_dir / "noaa_ngdc_india_tsunamis.json"
    if ts_path.exists():
        items = json.loads(ts_path.read_text(encoding="utf-8")).get("items", [])
        for row in items:
            ref = f"ngdc-tsunami-{row['id']}"
            if db.execute(
                select(HistoricalDisasterSource.id).where(
                    HistoricalDisasterSource.source_org == "NOAA NCEI/NGDC Tsunami",
                    HistoricalDisasterSource.source_event_ref == ref,
                )
            ).scalar_one_or_none():
                continue
            lat = float(row["latitude"]) if row.get("latitude") is not None else None
            lon = float(row["longitude"]) if row.get("longitude") is not None else None
            start_d, prec = _safe_date(row.get("year"), row.get("month"), row.get("day"))
            deaths = int(row["deathsTotal"]) if row.get("deathsTotal") is not None else None
            matched_unit, acc = (
                _find_admin_match_for_point(db, lon, lat)
                if lon is not None and lat is not None
                else (None, "unknown_location")
            )
            sev = _severity_from_damage_order(row.get("damageAmountOrderTotal"), deaths)
            loc_label = str(row.get("locationName") or "India Coast").strip()
            pt_wkb = (
                bytes(shapely_wkb.dumps(Point(lon, lat)))
                if lon is not None and lat is not None
                else None
            )
            dis = HistoricalDisaster(
                event_code=f"IND-NGDC-TS-{row['id']}",
                event_name=f"Tsunami ({loc_label}, {row.get('year')})"[:300],
                hazard_id="tsunami",
                hazard_category="coastal_marine",
                hazard_subtype="tsunami",
                start_date=start_d,
                end_date=start_d,
                date_precision=prec,
                country_iso3="IND",
                primary_admin_unit_id=matched_unit.id if matched_unit else None,
                state_name=matched_unit.state_name if matched_unit else None,
                district_name=matched_unit.district_name if matched_unit else None,
                location_accuracy=acc if matched_unit else "approximate_location",
                latitude=lat,
                longitude=lon,
                point_geom=func.ST_GeomFromWKB(pt_wkb, NATIONAL_SRID) if pt_wkb else None,
                severity=sev,
                original_source_severity=(
                    f"validity={row.get('eventValidity')}, eqMag={row.get('eqMagnitude')}"
                ),
                deaths=deaths,
                building_damage=(
                    f"{row['housesDestroyedTotal']} houses destroyed"
                    if row.get("housesDestroyedTotal") is not None
                    else None
                ),
                primary_source_org="NOAA NCEI/NGDC Tsunami",
                primary_source_url=(
                    "https://www.ngdc.noaa.gov/hazel/view/hazards/"
                    f"tsunami/event-more-info/{row['id']}"
                ),
                verification_status=(
                    "VERIFIED" if (row.get("eventValidity") or 0) >= 3 else "PARTIALLY_VERIFIED"
                ),
                confidence_level="high" if (row.get("eventValidity") or 0) >= 3 else "medium",
                data_limitations=(
                    "Source coordinates mark trigger epicenter rather than "
                    "coastal inundation limit."
                ),
            )
            db.add(dis)
            db.flush()
            _upsert_source_record(
                db,
                disaster=dis,
                source_org="NOAA NCEI/NGDC Tsunami",
                source_ref=ref,
                source_url=dis.primary_source_url,
                pub_date=None,
                reported_deaths=deaths,
                reported_severity=sev,
                payload=row,
            )
            _link_attribution(db, dis, matched_unit, "NOAA Tsunami source match")
            counts["noaa_tsunamis"] += 1

    # 3. USGS Earthquakes M>=5.0 filtered to Indian territory or <= 0.8 deg border/island margin
    usgs_path = nat_dir / "usgs_india_earthquakes_m5.geojson"
    if usgs_path.exists():
        features = json.loads(usgs_path.read_text(encoding="utf-8")).get("features", [])
        # Precompute points inside/near India using country polygon for fast filtering
        ind_wkb = db.execute(
            select(func.ST_AsBinary(AdminUnit.geom)).where(
                AdminUnit.level == "country", AdminUnit.country_iso3 == "IND"
            )
        ).scalar_one_or_none()
        ind_poly = shapely_wkb.loads(bytes(ind_wkb)) if ind_wkb else None
        ind_margin = ind_poly.buffer(0.6) if ind_poly else None

        for feat in features:
            fid = str(feat.get("id") or "")
            if not fid:
                continue
            if db.execute(
                select(HistoricalDisasterSource.id).where(
                    HistoricalDisasterSource.source_org == "USGS ComCat",
                    HistoricalDisasterSource.source_event_ref == fid,
                )
            ).scalar_one_or_none():
                continue
            coords = (feat.get("geometry") or {}).get("coordinates") or []
            if len(coords) < 2:
                continue
            lon, lat = float(coords[0]), float(coords[1])
            pt = Point(lon, lat)
            if ind_margin is not None and not ind_margin.contains(pt):
                continue

            props = feat.get("properties") or {}
            mag = props.get("mag")
            ts_ms = props.get("time")
            start_d = (
                datetime.fromtimestamp(ts_ms / 1000.0, tz=UTC).date()
                if ts_ms is not None
                else None
            )
            sev = "critical" if (mag or 0) >= 7.0 else ("high" if (mag or 0) >= 6.0 else "medium")

            dup = _find_duplicate_disaster(
                db, hazard_category="geological", start_d=start_d, lon=lon, lat=lat
            )
            if dup is not None:
                _upsert_source_record(
                    db,
                    disaster=dup,
                    source_org="USGS ComCat",
                    source_ref=fid,
                    source_url=props.get("url"),
                    pub_date=start_d,
                    reported_deaths=None,
                    reported_severity=sev,
                    payload=props,
                )
                counts["dedup_merged"] += 1
                continue

            matched_unit, acc = _find_admin_match_for_point(db, lon, lat)
            ev_name = str(props.get("title") or f"M{mag} Earthquake ({props.get('place')})")
            depth_km = coords[2] if len(coords) > 2 else "n/a"
            dis = HistoricalDisaster(
                event_code=f"IND-USGS-{fid}",
                event_name=ev_name[:300],
                hazard_id="earthquake",
                hazard_category="geological",
                hazard_subtype="earthquake",
                start_date=start_d,
                end_date=start_d,
                date_precision="exact_day",
                country_iso3="IND",
                primary_admin_unit_id=matched_unit.id if matched_unit else None,
                state_name=matched_unit.state_name if matched_unit else None,
                district_name=matched_unit.district_name if matched_unit else None,
                location_accuracy=acc,
                latitude=lat,
                longitude=lon,
                point_geom=func.ST_GeomFromWKB(bytes(shapely_wkb.dumps(pt)), NATIONAL_SRID),
                severity=sev,
                original_source_severity=f"M{mag} ({props.get('magType')}), depth={depth_km}km",
                primary_source_org="USGS ComCat",
                primary_source_url=props.get("url"),
                verification_status=(
                    "VERIFIED" if props.get("status") == "reviewed" else "PARTIALLY_VERIFIED"
                ),
                confidence_level="high",
                data_limitations=(
                    "USGS instrumental catalog omits casualty/infrastructure figures "
                    "unless paired with NGDC/NDMA."
                ),
            )
            db.add(dis)
            db.flush()
            _upsert_source_record(
                db,
                disaster=dis,
                source_org="USGS ComCat",
                source_ref=fid,
                source_url=props.get("url"),
                pub_date=start_d,
                reported_deaths=None,
                reported_severity=sev,
                payload=props,
            )
            _link_attribution(db, dis, matched_unit, f"USGS instrumental match ({acc})")
            counts["usgs_earthquakes"] += 1

    # 4. NOAA IBTrACS North Indian Ocean Cyclones (storms intersecting India or 1.2° coastal margin)
    ib_path = nat_dir / "noaa_ibtracs_NI_v04r01.csv"
    if ib_path.exists():
        ind_wkb = db.execute(
            select(func.ST_AsBinary(AdminUnit.geom)).where(
                AdminUnit.level == "country", AdminUnit.country_iso3 == "IND"
            )
        ).scalar_one_or_none()
        ind_coast_buf = shapely_wkb.loads(bytes(ind_wkb)).buffer(1.0) if ind_wkb else None

        storms: dict[str, dict[str, Any]] = {}
        with ib_path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            next(reader, None)  # skip IBTrACS units second header row
            for r in reader:
                sid = (r.get("SID") or "").strip()
                if not sid:
                    continue
                try:
                    lat = float((r.get("LAT") or "").strip())
                    lon = float((r.get("LON") or "").strip())
                except ValueError:
                    continue
                wind_vals = []
                for col in ("NEWDELHI_WIND", "WMO_WIND", "USA_WIND"):
                    val = (r.get(col) or "").strip()
                    if val:
                        try:
                            wind_vals.append(float(val))
                        except ValueError:
                            pass
                peak_w = max(wind_vals) if wind_vals else None
                pres_vals = []
                for col in ("NEWDELHI_PRES", "WMO_PRES", "USA_PRES"):
                    val = (r.get(col) or "").strip()
                    if val:
                        try:
                            pres_vals.append(float(val))
                        except ValueError:
                            pass
                min_p = min(pres_vals) if pres_vals else None
                entry = storms.setdefault(
                    sid,
                    {
                        "name": (r.get("NAME") or "UNNAMED").strip(),
                        "season": (r.get("SEASON") or "").strip(),
                        "subbasin": (r.get("SUBBASIN") or "").strip(),
                        "coords": [],
                        "dates": [],
                        "max_wind": None,
                        "min_pres": None,
                    },
                )
                entry["coords"].append((lon, lat))
                iso_t = (r.get("ISO_TIME") or "").strip()[:10]
                if iso_t:
                    entry["dates"].append(iso_t)
                if peak_w is not None and (entry["max_wind"] is None or peak_w > entry["max_wind"]):
                    entry["max_wind"] = peak_w
                if min_p is not None and (entry["min_pres"] is None or min_p < entry["min_pres"]):
                    entry["min_pres"] = min_p

        for sid, info in storms.items():
            if len(info["coords"]) < 2:
                continue
            line = LineString(info["coords"])
            if ind_coast_buf is not None and not ind_coast_buf.intersects(line):
                continue
            if db.execute(
                select(HistoricalDisasterSource.id).where(
                    HistoricalDisasterSource.source_org == "NOAA IBTrACS v04r01",
                    HistoricalDisasterSource.source_event_ref == sid,
                )
            ).scalar_one_or_none():
                continue

            # Find a point inside India (prefer landfall point, else track midpoint inside buffer)
            anchor_lon, anchor_lat = info["coords"][len(info["coords"]) // 2]
            cyc_unit: AdminUnit | None = None
            acc = "approximate_location"
            for lon, lat in info["coords"]:
                u, a = _find_admin_match_for_point(db, lon, lat)
                if u is not None:
                    cyc_unit, acc = u, a
                    anchor_lon, anchor_lat = lon, lat
                    if a == "district_verified":
                        break

            mw = info["max_wind"]
            if mw is not None and mw >= 120:
                subtype, sev = "super_cyclonic_storm", "catastrophic"
            elif mw is not None and mw >= 90:
                subtype, sev = "extremely_severe_cyclonic_storm", "critical"
            elif mw is not None and mw >= 48:
                subtype, sev = "severe_cyclonic_storm", "high"
            else:
                subtype, sev = "tropical_cyclone", "medium"

            s_d = date.fromisoformat(info["dates"][0]) if info["dates"] else None
            e_d = date.fromisoformat(info["dates"][-1]) if info["dates"] else s_d
            cyc_label = info["name"] if info["name"] != "UNNAMED" else f"Cyclone {sid}"
            dis = HistoricalDisaster(
                event_code=f"IND-IBTRACS-{sid}",
                event_name=f"Cyclone {cyc_label} ({info['season']})"[:300],
                hazard_id=subtype,
                hazard_category="meteorological",
                hazard_subtype=subtype,
                start_date=s_d,
                end_date=e_d,
                date_precision="exact_day" if s_d else "year_only",
                country_iso3="IND",
                primary_admin_unit_id=cyc_unit.id if cyc_unit else None,
                state_name=cyc_unit.state_name if cyc_unit else None,
                district_name=cyc_unit.district_name if cyc_unit else None,
                location_accuracy=acc,
                latitude=anchor_lat,
                longitude=anchor_lon,
                point_geom=func.ST_GeomFromWKB(
                    bytes(shapely_wkb.dumps(Point(anchor_lon, anchor_lat))), NATIONAL_SRID
                ),
                footprint_geom=func.ST_GeomFromWKB(bytes(shapely_wkb.dumps(line)), NATIONAL_SRID),
                severity=sev,
                original_source_severity=(
                    f"max_wind={mw}kt, min_pres={info['min_pres']}hPa, subbasin={info['subbasin']}"
                ),
                primary_source_org="NOAA IBTrACS v04r01",
                primary_source_url=(
                    "https://www.ncei.noaa.gov/products/"
                    "international-best-track-archive"
                ),
                verification_status=(
                    "VERIFIED" if s_d and s_d.year >= 1980 else "PARTIALLY_VERIFIED"
                ),
                confidence_level="high" if s_d and s_d.year >= 1980 else "medium",
                data_limitations=(
                    "IBTrACS provides meteorological best-track winds/pressure; "
                    "casualty tallies must be paired from NDMA/EM-DAT."
                ),
            )
            db.add(dis)
            db.flush()
            _upsert_source_record(
                db,
                disaster=dis,
                source_org="NOAA IBTrACS v04r01",
                source_ref=sid,
                source_url=dis.primary_source_url,
                pub_date=e_d,
                reported_deaths=None,
                reported_severity=sev,
                payload={
                    "sid": sid,
                    "name": info["name"],
                    "season": info["season"],
                    "max_wind_kt": mw,
                    "min_pres_hpa": info["min_pres"],
                    "track_points": len(info["coords"]),
                },
            )
            _link_attribution(db, dis, cyc_unit, "Cyclone track spatial intersection")
            counts["ibtracs_cyclones"] += 1

    # 5. NASA EONET India Events (Wildfires, Floods, Severe Storms)
    eonet_path = nat_dir / "nasa_eonet_india_events.json"
    if eonet_path.exists():
        events = json.loads(eonet_path.read_text(encoding="utf-8")).get("events", [])
        for ev in events:
            eid = str(ev.get("id") or "")
            if not eid:
                continue
            if db.execute(
                select(HistoricalDisasterSource.id).where(
                    HistoricalDisasterSource.source_org == "NASA EONET v3",
                    HistoricalDisasterSource.source_event_ref == eid,
                )
            ).scalar_one_or_none():
                continue
            cats = [c.get("id") for c in ev.get("categories") or []]
            geoms = ev.get("geometry") or []
            if not geoms:
                continue
            coords_list = [
                g.get("coordinates")
                for g in geoms
                if isinstance(g.get("coordinates"), list) and len(g["coordinates"]) >= 2
            ]
            if not coords_list:
                continue
            lon, lat = float(coords_list[0][0]), float(coords_list[0][1])
            matched_unit, acc = _find_admin_match_for_point(db, lon, lat)
            # Only attribute to India registry if inside Indian ADM1/ADM2 or oceanic near islands
            if matched_unit is None and not (6.0 <= lat <= 35.8 and 68.0 <= lon <= 97.5):
                continue

            mag_vals = [
                float(g["magnitudeValue"])
                for g in geoms
                if g.get("magnitudeValue") is not None
            ]
            max_mag = max(mag_vals) if mag_vals else None
            if "floods" in cats:
                h_cat, h_id, sev = "hydrological", "riverine_flood", "high"
            elif "severeStorms" in cats:
                h_cat, h_id, sev = "meteorological", "tropical_cyclone", "high"
            else:
                h_cat = "wildfire"
                h_id = "large_scale_wildfire" if (max_mag or 0) >= 500 else "forest_fire"
                sev = "high" if (max_mag or 0) >= 1000 else "medium"

            dates = [str(g.get("date") or "")[:10] for g in geoms if g.get("date")]
            s_d = date.fromisoformat(min(dates)) if dates else None
            e_d = date.fromisoformat(max(dates)) if dates else s_d
            ext_url = (ev.get("sources") or [{}])[0].get("url") or ev.get("link")
            pt = Point(lon, lat)
            dis = HistoricalDisaster(
                event_code=f"IND-EONET-{eid}",
                event_name=str(ev.get("title") or eid)[:300],
                hazard_id=h_id,
                hazard_category=h_cat,
                hazard_subtype=h_id,
                start_date=s_d,
                end_date=e_d,
                date_precision="exact_day" if s_d else "unknown",
                country_iso3="IND",
                primary_admin_unit_id=matched_unit.id if matched_unit else None,
                state_name=matched_unit.state_name if matched_unit else None,
                district_name=matched_unit.district_name if matched_unit else None,
                location_accuracy=acc,
                latitude=lat,
                longitude=lon,
                point_geom=func.ST_GeomFromWKB(bytes(shapely_wkb.dumps(pt)), NATIONAL_SRID),
                severity=sev,
                original_source_severity=(
                    f"magnitude={max_mag} {geoms[0].get('magnitudeUnit')}"
                    if max_mag is not None
                    else None
                ),
                primary_source_org="NASA EONET v3",
                primary_source_url=ext_url,
                verification_status="PARTIALLY_VERIFIED",
                confidence_level="medium",
                data_limitations=(
                    "Satellite-detected NASA EONET/GDACS anomaly; "
                    "human socio-economic impact requires local verification."
                ),
            )
            db.add(dis)
            db.flush()
            _upsert_source_record(
                db,
                disaster=dis,
                source_org="NASA EONET v3",
                source_ref=eid,
                source_url=ext_url,
                pub_date=e_d,
                reported_deaths=None,
                reported_severity=sev,
                payload=ev,
            )
            _link_attribution(db, dis, matched_unit, "NASA EONET PostGIS containment")
            counts["nasa_eonet"] += 1

    # Sync real DB counts into national_dataset_registry
    source_count_map = {
        "noaa_ngdc_earthquakes": ("NOAA NCEI/NGDC",),
        "noaa_ngdc_tsunamis": ("NOAA NCEI/NGDC Tsunami",),
        "usgs_india_earthquakes": ("USGS ComCat",),
        "noaa_ibtracs_ni": ("NOAA IBTrACS v04r01",),
        "nasa_eonet_india": ("NASA EONET v3",),
    }
    now = datetime.now(UTC)
    for cat_id, org_tuple in source_count_map.items():
        cat = db.get(NationalDatasetCatalog, cat_id)
        if cat:
            c = db.execute(
                select(func.count(HistoricalDisasterSource.id)).where(
                    HistoricalDisasterSource.source_org.in_(org_tuple)
                )
            ).scalar_one()
            cat.record_count = int(c)
            cat.last_synced_at = now

    db.flush()
    return counts


def stage_historical_ingestion(
    db: Session,
    *,
    filename: str,
    raw_bytes: bytes,
    source_name: str,
    actor: ActorContext,
    is_test_data: bool = False,
) -> HistoricalIngestionJob:
    """Parse CSV/GeoJSON, validate vs Taxonomy & AdminUnits, deduplicate & stage job."""
    checksum = hashlib.sha256(raw_bytes).hexdigest()
    valid_hazards = {
        row.id: row.parent_category for row in db.execute(select(HazardTaxonomy)).scalars().all()
    }
    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    preview: list[dict[str, Any]] = []

    lower_name = filename.lower()
    if lower_name.endswith(".geojson") or lower_name.endswith(".json"):
        fmt = "geojson"
        data = json.loads(raw_bytes.decode("utf-8"))
        for idx, feat in enumerate(data.get("features") or [], start=1):
            props = dict(feat.get("properties") or {})
            geom = feat.get("geometry") or {}
            coords = geom.get("coordinates") if geom.get("type") == "Point" else None
            if coords and len(coords) >= 2:
                props.setdefault("longitude", coords[0])
                props.setdefault("latitude", coords[1])
            props["_row_num"] = idx
            rows.append(props)
    else:
        fmt = "csv"
        text_stream = io.StringIO(raw_bytes.decode("utf-8-sig"))
        for idx, r in enumerate(csv.DictReader(text_stream), start=1):
            item = dict(r)
            item["_row_num"] = idx
            rows.append(item)

    dedup_count = 0
    for r in rows:
        row_num = r.get("_row_num", 0)
        event_name = str(r.get("event_name") or "").strip()
        hazard_id = str(r.get("hazard_id") or "").strip()
        if not event_name:
            errors.append(
                {"row": row_num, "field": "event_name", "error": "event_name is required"}
            )
            continue
        if hazard_id not in valid_hazards:
            errors.append(
                {
                    "row": row_num,
                    "field": "hazard_id",
                    "error": f"Unknown hazard_id '{hazard_id}' (must match hazard_taxonomy)",
                }
            )
            continue

        lat_val: float | None = None
        lon_val: float | None = None
        if r.get("latitude") not in (None, "") and r.get("longitude") not in (None, ""):
            try:
                lat_val = float(r["latitude"])
                lon_val = float(r["longitude"])
                if not (-90.0 <= lat_val <= 90.0 and -180.0 <= lon_val <= 180.0):
                    raise ValueError("Out of WGS84 bounds")
            except (TypeError, ValueError) as exc:
                errors.append({"row": row_num, "field": "coordinates", "error": str(exc)})
                continue

        start_raw = str(r.get("start_date") or "").strip()
        start_d: date | None = None
        if start_raw:
            try:
                start_d = date.fromisoformat(start_raw[:10])
            except ValueError:
                errors.append(
                    {"row": row_num, "field": "start_date", "error": "Expected ISO YYYY-MM-DD"}
                )
                continue

        def _opt_int(src: dict[str, Any], k: str) -> int | None:
            v = src.get(k)
            if v in (None, "", "null", "NA", "N/A"):
                return None
            try:
                parsed = int(float(str(v)))
                return parsed if parsed >= 0 else None
            except (TypeError, ValueError):
                return None

        deaths = _opt_int(r, "deaths")
        injuries = _opt_int(r, "injuries")
        matched_unit: AdminUnit | None = None
        loc_acc = "unknown_location"
        if lon_val is not None and lat_val is not None:
            matched_unit, loc_acc = _find_admin_match_for_point(db, lon_val, lat_val)
        elif r.get("district_name"):
            dname = str(r["district_name"]).strip()
            matched_unit = db.execute(
                select(AdminUnit)
                .where(AdminUnit.level == "district", func.lower(AdminUnit.name) == dname.lower())
                .limit(1)
            ).scalar_one_or_none()
            if matched_unit:
                loc_acc = "district_verified"
        elif r.get("state_name"):
            sname = str(r["state_name"]).strip()
            matched_unit = db.execute(
                select(AdminUnit)
                .where(AdminUnit.level == "state", func.lower(AdminUnit.name) == sname.lower())
                .limit(1)
            ).scalar_one_or_none()
            if matched_unit:
                loc_acc = "state_verified"

        dup = _find_duplicate_disaster(
            db,
            hazard_category=valid_hazards[hazard_id],
            start_d=start_d,
            lon=lon_val,
            lat=lat_val,
        )
        if dup is not None:
            dedup_count += 1

        preview.append(
            {
                "row": row_num,
                "event_name": event_name,
                "hazard_id": hazard_id,
                "hazard_category": valid_hazards[hazard_id],
                "start_date": start_d.isoformat() if start_d else None,
                "latitude": lat_val,
                "longitude": lon_val,
                "reconciled_unit_id": matched_unit.id if matched_unit else None,
                "state_name": (
                    matched_unit.state_name
                    if matched_unit
                    else (r.get("state_name") or None)
                ),
                "district_name": (
                    matched_unit.district_name
                    if matched_unit
                    else (r.get("district_name") or None)
                ),
                "location_accuracy": loc_acc,
                "severity": str(r.get("severity") or "medium").lower(),
                "deaths": deaths,
                "injuries": injuries,
                "source_event_ref": str(
                    r.get("source_event_ref") or f"row-{row_num}-{checksum[:8]}"
                ),
                "source_url": str(r.get("source_url") or "") or None,
                "duplicate_of_disaster_id": str(dup.id) if dup else None,
                "raw_payload": {k: v for k, v in r.items() if k != "_row_num"},
            }
        )

    job = HistoricalIngestionJob(
        source_name=source_name,
        source_format=fmt,
        pipeline_stage="EVIDENCE_REVIEW",
        status="staged_for_review",
        file_checksum_sha256=checksum,
        total_records=len(rows),
        inserted_records=0,
        deduplicated_records=dedup_count,
        conflict_records=0,
        invalid_records=len(errors),
        validation_errors_json=errors,
        normalized_preview_json=preview,
        initiated_by=actor.actor_id,
        is_test_data=is_test_data,
    )
    db.add(job)
    db.flush()
    record_audit_event(
        db,
        actor=actor,
        action="national_ingestion_staged",
        entity_type="historical_ingestion_job",
        entity_id=str(job.id),
        new_state={
            "source_name": source_name,
            "total_records": job.total_records,
            "valid_preview": len(preview),
            "invalid": len(errors),
        },
    )
    db.commit()
    db.refresh(job)
    return job


def publish_historical_ingestion_job(
    db: Session, *, job_id: uuid.UUID, actor: ActorContext
) -> HistoricalIngestionJob:
    """Publish staged normalized records after human review into HistoricalDisaster registry."""
    job = db.get(HistoricalIngestionJob, job_id)
    if job is None:
        raise ValueError("Ingestion job not found")
    if job.status not in {"staged_for_review"}:
        raise ValueError(f"Job in status '{job.status}' cannot be published")

    inserted = 0
    deduped = 0
    conflicts = 0
    for item in job.normalized_preview_json:
        dup_id = item.get("duplicate_of_disaster_id")
        if dup_id:
            existing = db.get(HistoricalDisaster, uuid.UUID(dup_id))
            if existing is not None:
                before_conflict = existing.conflicting_reports_flag
                _upsert_source_record(
                    db,
                    disaster=existing,
                    source_org=job.source_name,
                    source_ref=item["source_event_ref"],
                    source_url=item.get("source_url"),
                    pub_date=None,
                    reported_deaths=item.get("deaths"),
                    reported_severity=item.get("severity"),
                    payload=item.get("raw_payload") or {},
                    ingestion_job_id=job.id,
                )
                deduped += 1
                if existing.conflicting_reports_flag and not before_conflict:
                    conflicts += 1
                continue

        pt_wkb = (
            bytes(shapely_wkb.dumps(Point(item["longitude"], item["latitude"])))
            if item.get("latitude") is not None and item.get("longitude") is not None
            else None
        )
        start_d = date.fromisoformat(item["start_date"]) if item.get("start_date") else None
        dis = HistoricalDisaster(
            event_code=f"IND-ING-{str(job.id)[:8]}-{item['row']}",
            event_name=item["event_name"][:300],
            hazard_id=item["hazard_id"],
            hazard_category=item["hazard_category"],
            hazard_subtype=item["hazard_id"],
            start_date=start_d,
            end_date=start_d,
            date_precision="exact_day" if start_d else "unknown",
            country_iso3="IND",
            primary_admin_unit_id=item.get("reconciled_unit_id"),
            state_name=item.get("state_name"),
            district_name=item.get("district_name"),
            location_accuracy=item.get("location_accuracy") or "unknown_location",
            latitude=item.get("latitude"),
            longitude=item.get("longitude"),
            point_geom=func.ST_GeomFromWKB(pt_wkb, NATIONAL_SRID) if pt_wkb else None,
            severity=item.get("severity") or "medium",
            deaths=item.get("deaths"),
            injuries=item.get("injuries"),
            primary_source_org=job.source_name,
            primary_source_url=item.get("source_url"),
            verification_status="NEEDS_REVIEW",
            confidence_level="medium",
            is_test_data=job.is_test_data,
        )
        db.add(dis)
        db.flush()
        _upsert_source_record(
            db,
            disaster=dis,
            source_org=job.source_name,
            source_ref=item["source_event_ref"],
            source_url=item.get("source_url"),
            pub_date=None,
            reported_deaths=item.get("deaths"),
            reported_severity=item.get("severity"),
            payload=item.get("raw_payload") or {},
            ingestion_job_id=job.id,
        )
        if item.get("reconciled_unit_id"):
            unit = db.get(AdminUnit, item["reconciled_unit_id"])
            _link_attribution(db, dis, unit, "Published from ingestion pipeline")
        inserted += 1

    job.inserted_records = inserted
    job.deduplicated_records = deduped
    job.conflict_records = conflicts
    job.pipeline_stage = "PUBLISHED"
    job.status = "published"
    job.approved_by = actor.actor_id
    job.completed_at = datetime.now(UTC)
    record_audit_event(
        db,
        actor=actor,
        action="national_ingestion_published",
        entity_type="historical_ingestion_job",
        entity_id=str(job.id),
        new_state={"inserted": inserted, "deduplicated": deduped, "conflicts": conflicts},
    )
    db.commit()
    db.refresh(job)
    return job


def rollback_historical_ingestion_job(
    db: Session, *, job_id: uuid.UUID, actor: ActorContext, reason: str
) -> HistoricalIngestionJob:
    """Roll back all source rows and exclusive HistoricalDisaster rows created by a job."""
    job = db.get(HistoricalIngestionJob, job_id)
    if job is None:
        raise ValueError("Ingestion job not found")
    if job.status != "published":
        raise ValueError("Only published ingestion jobs can be rolled back")

    sources = db.execute(
        select(HistoricalDisasterSource).where(HistoricalDisasterSource.ingestion_job_id == job.id)
    ).scalars().all()
    candidate_ids = {s.disaster_id for s in sources}
    for s in sources:
        db.delete(s)
    db.flush()

    for did in candidate_ids:
        rem_sources = db.execute(
            select(HistoricalDisasterSource).where(HistoricalDisasterSource.disaster_id == did)
        ).scalars().all()
        dis = db.get(HistoricalDisaster, did)
        if dis is None:
            continue
        if len(rem_sources) == 0:
            db.delete(dis)
        else:
            dis.conflicting_reports_flag = any(s.conflict_notes is not None for s in rem_sources)

    job.pipeline_stage = "ROLLED_BACK"
    job.status = "rolled_back"
    job.rolled_back_at = datetime.now(UTC)
    record_audit_event(
        db,
        actor=actor,
        action="national_ingestion_rolled_back",
        entity_type="historical_ingestion_job",
        entity_id=str(job.id),
        reason=reason,
    )
    db.commit()
    db.refresh(job)
    return job


def review_historical_disaster(
    db: Session,
    *,
    disaster_id: uuid.UUID,
    new_status: str,
    confidence_level: str | None,
    reason: str,
    actor: ActorContext,
) -> HistoricalDisaster:
    """Update historical disaster verification status with immutable review + audit trail."""
    if new_status not in VALID_VERIFICATION_STATUSES:
        raise ValueError(f"Unsupported verification status: {new_status}")
    dis = db.get(HistoricalDisaster, disaster_id)
    if dis is None:
        raise ValueError("Historical disaster not found")

    prev = dis.verification_status
    dis.verification_status = new_status
    if confidence_level:
        dis.confidence_level = confidence_level
    if new_status != "CONFLICTED":
        dis.conflicting_reports_flag = False
    dis.version += 1
    dis.updated_at = datetime.now(UTC)

    db.add(
        HistoricalVerificationReview(
            disaster_id=dis.id,
            reviewer_id=actor.actor_id,
            previous_status=prev,
            new_status=new_status,
            confidence_level=dis.confidence_level,
            reason=reason,
        )
    )
    record_audit_event(
        db,
        actor=actor,
        action="historical_disaster_reviewed",
        entity_type="historical_disaster",
        entity_id=str(dis.id),
        previous_state={"verification_status": prev},
        new_state={"verification_status": new_status, "confidence_level": dis.confidence_level},
        reason=reason,
    )
    db.commit()
    db.refresh(dis)
    return dis


def _resolve_public_web_root(data_root: Path) -> Path:
    return data_root.parents[1] / "apps" / "web" / "public"


def ingest_historical_disaster_images(db: Session, data_root: Path) -> dict[str, int]:
    """Idempotently ingest verified open-license historical incident images from manifest."""
    manifest_path = data_root / "national" / "incident_images_manifest.json"
    if not manifest_path.exists():
        return {"inserted": 0, "skipped_existing": 0, "missing_event": 0}

    rows = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        return {"inserted": 0, "skipped_existing": 0, "missing_event": 0}

    web_public = _resolve_public_web_root(data_root)
    inserted = 0
    skipped_existing = 0
    missing_event = 0

    for idx, entry in enumerate(rows):
        event_code = str(entry.get("event_code") or "").strip()
        sha = str(entry.get("sha256") or "").strip()
        if not event_code or not sha:
            continue
        dis = db.scalar(
            select(HistoricalDisaster).where(HistoricalDisaster.event_code == event_code)
        )
        if dis is None:
            missing_event += 1
            continue

        existing = db.scalar(
            select(HistoricalDisasterImage).where(
                HistoricalDisasterImage.disaster_id == dis.id,
                HistoricalDisasterImage.sha256 == sha,
            )
        )
        local_rel = str(entry.get("local_asset_path") or "").lstrip("/")
        is_broken = bool(local_rel and not (web_public / local_rel).exists())
        if existing is not None:
            if existing.is_broken != is_broken:
                existing.is_broken = is_broken
            skipped_existing += 1
            continue

        cap_raw = entry.get("capture_date")
        pub_raw = entry.get("publication_date")
        ver_status = str(entry.get("verification_status") or "UNVERIFIED").upper()
        cls_val = str(entry.get("evidence_classification") or "UNVERIFIED").upper()
        if ver_status not in VALID_IMAGE_STATUSES:
            ver_status = "UNVERIFIED"
        if cls_val not in VALID_IMAGE_CLASSIFICATIONS:
            cls_val = "UNVERIFIED"

        img = HistoricalDisasterImage(
            disaster_id=dis.id,
            filename=str(entry.get("filename") or f"{event_code}_{idx}.jpg"),
            local_asset_path=entry.get("local_asset_path"),
            thumbnail_path=entry.get("thumbnail_path"),
            source_url=str(entry.get("url") or ""),
            source_page_url=entry.get("source_page"),
            original_source=str(entry.get("original_source") or "Open Archive"),
            publisher=str(entry.get("publisher") or "Public Archive"),
            caption=str(entry.get("caption") or dis.event_name),
            description=entry.get("description"),
            image_type=str(entry.get("image_type") or "official_photograph"),
            capture_date=date.fromisoformat(cap_raw) if isinstance(cap_raw, str) else None,
            publication_date=date.fromisoformat(pub_raw) if isinstance(pub_raw, str) else None,
            geographic_association=entry.get("geographic_association"),
            license=str(entry.get("license") or "Unknown"),
            attribution=str(entry.get("attribution") or "Public Source"),
            verification_status=ver_status,
            evidence_classification=cls_val,
            evidence_confidence=str(entry.get("evidence_confidence") or "high"),
            sha256=sha,
            size_bytes=int(entry["size_bytes"]) if entry.get("size_bytes") is not None else None,
            display_order=idx,
            is_broken=is_broken,
            verified_by="system_manifest_ingestor" if ver_status == "VERIFIED" else None,
            verified_at=datetime.now(UTC) if ver_status == "VERIFIED" else None,
        )
        db.add(img)
        inserted += 1

    db.flush()
    return {
        "inserted": inserted,
        "skipped_existing": skipped_existing,
        "missing_event": missing_event,
    }


def stage_disaster_image(
    db: Session,
    *,
    disaster_id: uuid.UUID,
    payload: StageDisasterImageRequest,
    actor: ActorContext,
) -> HistoricalDisasterImage:
    """Attach an evidence image to a historical event (starts UNVERIFIED for officer review)."""
    dis = db.get(HistoricalDisaster, disaster_id)
    if dis is None:
        raise ValueError("Historical disaster not found")

    sha = (
        payload.sha256.strip()
        if payload.sha256
        else hashlib.sha256(f"{disaster_id}:{payload.source_url}".encode()).hexdigest()
    )
    existing = db.scalar(
        select(HistoricalDisasterImage).where(
            HistoricalDisasterImage.disaster_id == dis.id,
            HistoricalDisasterImage.sha256 == sha,
        )
    )
    if existing is not None:
        raise ValueError("Duplicate image SHA-256 already attached to this event")

    img = HistoricalDisasterImage(
        disaster_id=dis.id,
        filename=payload.filename.strip(),
        local_asset_path=payload.local_asset_path,
        thumbnail_path=payload.thumbnail_path,
        source_url=payload.source_url.strip(),
        source_page_url=payload.source_page_url,
        original_source=payload.original_source.strip(),
        publisher=payload.publisher.strip(),
        caption=payload.caption.strip(),
        description=payload.description,
        image_type=payload.image_type.strip(),
        capture_date=payload.capture_date,
        publication_date=payload.publication_date,
        geographic_association=payload.geographic_association,
        license=payload.license.strip(),
        attribution=payload.attribution.strip(),
        verification_status="UNVERIFIED",
        evidence_classification="UNVERIFIED",
        evidence_confidence="medium",
        sha256=sha,
        size_bytes=payload.size_bytes,
        is_broken=False,
        is_test_data=payload.is_test_data,
    )
    db.add(img)
    record_audit_event(
        db,
        actor=actor,
        action="historical_disaster_image.staged",
        entity_type="historical_disaster_image",
        entity_id=str(img.id),
        new_state={"disaster_id": str(dis.id), "filename": img.filename, "status": "UNVERIFIED"},
    )
    db.commit()
    db.refresh(img)
    return img


def verify_disaster_image(
    db: Session,
    *,
    disaster_id: uuid.UUID,
    image_id: uuid.UUID,
    payload: VerifyDisasterImageRequest,
    actor: ActorContext,
) -> HistoricalDisasterImage:
    """Explicitly classify & verify/reject a historical incident image with audit logging."""
    status_val = payload.verification_status.strip().upper()
    cls_val = payload.evidence_classification.strip().upper()
    if status_val not in VALID_IMAGE_STATUSES:
        raise ValueError(f"Unsupported verification_status: {payload.verification_status}")
    if cls_val not in VALID_IMAGE_CLASSIFICATIONS:
        raise ValueError(f"Unsupported evidence_classification: {payload.evidence_classification}")

    img = db.scalar(
        select(HistoricalDisasterImage).where(
            HistoricalDisasterImage.id == image_id,
            HistoricalDisasterImage.disaster_id == disaster_id,
        )
    )
    if img is None:
        raise ValueError("Historical disaster image not found")

    prev = {
        "verification_status": img.verification_status,
        "evidence_classification": img.evidence_classification,
    }
    img.verification_status = status_val
    img.evidence_classification = cls_val
    img.evidence_confidence = payload.evidence_confidence.strip().lower()
    if payload.is_broken is not None:
        img.is_broken = payload.is_broken
    img.verified_by = actor.actor_id
    img.verified_at = datetime.now(UTC)
    if status_val == "REJECTED":
        img.rejection_reason = payload.reason.strip()
    else:
        img.rejection_reason = None

    record_audit_event(
        db,
        actor=actor,
        action="historical_disaster_image.verified",
        entity_type="historical_disaster_image",
        entity_id=str(img.id),
        previous_state=prev,
        new_state={
            "verification_status": status_val,
            "evidence_classification": cls_val,
        },
        reason=payload.reason.strip(),
    )
    db.commit()
    db.refresh(img)
    return img
