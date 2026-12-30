"""Phase C event-specific Flood Digital Twin service logic."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Float as SAFloat
from sqlalchemy import cast, func, select
from sqlalchemy.orm import Session

from app.models.digital_twin import DigitalTwinSimulationRun
from app.models.geography import (
    District,
    Locality,
    LocalityFeature,
    MonitoringStation,
    RiverSegment,
    Taluka,
)
from app.models.hydrometeorology import (
    FloodEvent,
    FloodEventEvidence,
    HydrologicalObservation,
    SatelliteScene,
    WeatherObservation,
)
from app.models.prediction import EventLocalityPrediction, LocalityFloodLabel, PredictionModelRun
from app.schemas.digital_twin import (
    DigitalTwinLayerSpec,
    DigitalTwinLocalityDossierResponse,
    DigitalTwinLocalityOverlayResponse,
    DigitalTwinSimulationRunItem,
    DigitalTwinStateResponse,
    DigitalTwinTimelineResponse,
    DigitalTwinTimelineSnapshot,
    HydraulicSimulationReadiness,
)
from app.schemas.geography import PaginationMeta

OUTPUT_SRID = 4326
EVIDENCE_SEPARATION_NOTICE = (
    "Evidence domains strictly separated: (1) Rust D8 HAND is static terrain drainage exposure, "
    "(2) ML predictions are calibrated relative event impact scores, (3) Sentinel-1 extents are "
    "remotely sensed inundation, and (4) hydrodynamic simulation requires verified channel "
    "bathymetry, Manning roughness, and upstream discharge hydrographs."
)


def _serialize_sim_run(run: DigitalTwinSimulationRun) -> DigitalTwinSimulationRunItem:
    return DigitalTwinSimulationRunItem(
        id=str(run.id),
        flood_event_id=str(run.flood_event_id) if run.flood_event_id else None,
        scenario_name=run.scenario_name,
        simulation_kind=run.simulation_kind,
        engine_name=run.engine_name,
        status=run.status,
        parameters=run.parameters_json,
        summary=run.summary_json,
        limitations_text=run.limitations_text,
        created_at=run.created_at,
    )


def build_hydraulic_readiness(session: Session) -> HydraulicSimulationReadiness:
    """Audit live DB and raster assets for hydrodynamic simulation readiness."""
    hydro_count = int(session.scalar(select(func.count(HydrologicalObservation.id))) or 0)
    hand_count = int(
        session.scalar(
            select(func.count(func.distinct(LocalityFeature.locality_id))).where(
                LocalityFeature.feature_name == "hand_mean_m"
            )
        )
        or 0
    )

    missing_inputs: list[str] = []
    if hydro_count == 0:
        missing_inputs.append(
            "Time-series upstream discharge & gauge water-level hydrographs (0 rows in PostGIS)."
        )
    missing_inputs.extend(
        [
            "Surveyed river cross-sections / channel bathymetry below water surface.",
            "CWC stage-discharge rating curves at Bamni (Wardha) & Pauni (Wainganga).",
            "Calibrated floodplain Manning's n roughness grid (derived from land cover + field).",
        ]
    )

    return HydraulicSimulationReadiness(
        engine_planned="lisflood_fp_or_hec_ras_coupled",
        status="blocked_missing_hydraulic_inputs",
        can_run_physical_simulation=False,
        missing_hydraulic_inputs=missing_inputs,
        terrain_hand_ready=hand_count > 0,
        terrain_hand_engine="rust_sentinelai_hand_kernel_d8",
        evidence_separation_notice=EVIDENCE_SEPARATION_NOTICE,
    )


def build_digital_twin_state(
    session: Session,
    *,
    event_id: uuid.UUID | None = None,
) -> DigitalTwinStateResponse:
    """Compile live 12-layer digital twin manifest and hydraulic simulation readiness."""
    district = session.scalar(select(District).limit(1))
    district_name = district.name if district else "Chandrapur"

    selected_event: FloodEvent | None = None
    if event_id is not None:
        selected_event = session.scalar(select(FloodEvent).where(FloodEvent.id == event_id))

    district_cnt = int(session.scalar(select(func.count(District.id))) or 0)
    taluka_cnt = int(session.scalar(select(func.count(Taluka.id))) or 0)
    locality_cnt = int(session.scalar(select(func.count(Locality.id))) or 0)
    river_cnt = int(session.scalar(select(func.count(RiverSegment.id))) or 0)
    station_cnt = int(session.scalar(select(func.count(MonitoringStation.id))) or 0)
    hand_cnt = int(
        session.scalar(
            select(func.count(func.distinct(LocalityFeature.locality_id))).where(
                LocalityFeature.feature_name == "hand_mean_m"
            )
        )
        or 0
    )
    hand_ts = session.scalar(
        select(func.max(LocalityFeature.processing_timestamp)).where(
            LocalityFeature.feature_name == "hand_mean_m"
        )
    )
    wc_cnt = int(
        session.scalar(
            select(func.count(func.distinct(LocalityFeature.locality_id))).where(
                LocalityFeature.feature_name == "landcover_builtup_frac"
            )
        )
        or 0
    )
    wc_ts = session.scalar(
        select(func.max(LocalityFeature.processing_timestamp)).where(
            LocalityFeature.feature_name == "landcover_builtup_frac"
        )
    )

    weather_cnt = int(session.scalar(select(func.count(WeatherObservation.id))) or 0)
    weather_ts = session.scalar(select(func.max(WeatherObservation.observation_date)))

    hist_ev_cnt = int(session.scalar(select(func.count(FloodEventEvidence.id))) or 0)
    sat_flood_cnt = int(
        session.scalar(
            select(func.count(SatelliteScene.id)).where(
                SatelliteScene.flood_extent_available.is_(True)
            )
        )
        or 0
    )
    sat_ts = session.scalar(select(func.max(SatelliteScene.acquisition_date)))

    if event_id is not None:
        pred_cnt = int(
            session.scalar(
                select(func.count(EventLocalityPrediction.id)).where(
                    EventLocalityPrediction.flood_event_id == event_id
                )
            )
            or 0
        )
        pred_ts = session.scalar(
            select(func.max(EventLocalityPrediction.prediction_timestamp)).where(
                EventLocalityPrediction.flood_event_id == event_id
            )
        )
    else:
        pred_cnt = int(session.scalar(select(func.count(EventLocalityPrediction.id))) or 0)
        pred_ts = session.scalar(select(func.max(EventLocalityPrediction.prediction_timestamp)))

    hand_raster_exists = Path("data/processed/chandrapur_hand_32644.tif").exists()

    layers = [
        DigitalTwinLayerSpec(
            layer_id="district_boundary",
            title="District Boundary",
            category="administrative",
            evidence_type="base_geography",
            status="available" if district_cnt > 0 else "unavailable",
            record_count=district_cnt,
            source_dataset="DataMeet / Census 2011 (EPSG:32644)",
            endpoint="/api/v1/geography/districts",
            notes="Canonical Chandrapur administrative polygon.",
        ),
        DigitalTwinLayerSpec(
            layer_id="taluka_boundaries",
            title="Taluka Boundaries",
            category="administrative",
            evidence_type="base_geography",
            status="available" if taluka_cnt > 0 else "unavailable",
            record_count=taluka_cnt,
            source_dataset="DataMeet Sub-district Aggregations",
            endpoint="/api/v1/geography/talukas",
            notes="15 Chandrapur taluka/tehsil boundaries.",
        ),
        DigitalTwinLayerSpec(
            layer_id="locality_polygons",
            title="Locality Polygons & LGD Identity",
            category="administrative",
            evidence_type="base_geography",
            status="available" if locality_cnt > 0 else "unavailable",
            record_count=locality_cnt,
            source_dataset="DataMeet Maharashtra Villages + LGD Audit",
            endpoint="/api/v1/digital-twin/localities/overlay",
            notes="Village/town boundaries; unverified LGD identities remain explicitly marked.",
        ),
        DigitalTwinLayerSpec(
            layer_id="river_networks",
            title="HydroRIVERS Network",
            category="hydrology",
            evidence_type="base_geography",
            status="available" if river_cnt > 0 else "unavailable",
            record_count=river_cnt,
            source_dataset="HydroRIVERS v1.0 (Wardha/Wainganga/Pranhita DAG)",
            endpoint="/api/v1/geography/rivers",
            notes="Mainstem & tributary connectivity; unnamed tributaries remain NULL.",
        ),
        DigitalTwinLayerSpec(
            layer_id="monitoring_stations",
            title="Monitoring Stations (CWC / IMERG Anchors)",
            category="hydrology",
            evidence_type="station_reference",
            status="available" if station_cnt > 0 else "unavailable",
            record_count=station_cnt,
            source_dataset="INDOFLOODS Metadata Registry",
            endpoint="/api/v1/geography/stations",
            notes="Verified gauge anchor locations (Bamni, Pauni & neighboring stations).",
        ),
        DigitalTwinLayerSpec(
            layer_id="terrain_hand",
            title="Rust D8 HAND Drainage Susceptibility",
            category="terrain",
            evidence_type="terrain_susceptibility",
            status="available" if hand_cnt > 0 else "unavailable",
            record_count=hand_cnt,
            source_dataset=(
                "Copernicus DEM GLO-30 + HydroRIVERS (sentinelai_hand_kernel"
                + ("; GeoTIFF exported)" if hand_raster_exists else ")")
            ),
            freshness_timestamp=hand_ts,
            endpoint="/api/v1/digital-twin/localities/overlay",
            notes=(
                "Static Height Above Nearest Drainage (meters); physical terrain metric ONLY, "
                "not an event flood prediction or hydraulic inundation model."
            ),
        ),
        DigitalTwinLayerSpec(
            layer_id="landcover_worldcover",
            title="ESA WorldCover Exposure (Built-up / Cropland / Water)",
            category="exposure",
            evidence_type="exposure_baseline",
            status="available" if wc_cnt > 0 else "unavailable",
            record_count=wc_cnt,
            source_dataset="ESA WorldCover v200 (2021, 10m -> EPSG:32644)",
            freshness_timestamp=wc_ts,
            endpoint="/api/v1/digital-twin/localities/overlay",
            notes="Land-cover composition for infrastructure/agricultural exposure context.",
        ),
        DigitalTwinLayerSpec(
            layer_id="rainfall_observations",
            title="Locality Rainfall Observations",
            category="meteorology",
            evidence_type="meteorological_observation",
            status="available" if weather_cnt > 0 else "unavailable",
            record_count=weather_cnt,
            source_dataset="IMD / GPM IMERG Zonal Rainfall",
            freshness_timestamp=weather_ts,
            endpoint="/api/v1/hydrometeorology/rainfall",
            notes="Available once gridded IMD/GPM rainfall datasets are ingested.",
        ),
        DigitalTwinLayerSpec(
            layer_id="historical_flood_evidence",
            title="Verified Historical Flood Evidence",
            category="evidence",
            evidence_type="historical_evidence",
            status="available" if hist_ev_cnt > 0 else "unavailable",
            record_count=hist_ev_cnt,
            source_dataset="INDOFLOODS / Official DDMA Locality Records",
            endpoint="/api/v1/hydrometeorology/flood-events",
            notes="Locality records only; district reports never coerced to villages.",
        ),
        DigitalTwinLayerSpec(
            layer_id="satellite_flood_extent",
            title="Sentinel-1 SAR Observed Flood Extent",
            category="evidence",
            evidence_type="satellite_observed_inundation",
            status="available" if sat_flood_cnt > 0 else "unavailable",
            record_count=sat_flood_cnt,
            source_dataset="Copernicus Sentinel-1 IW GRD Water Mask",
            freshness_timestamp=sat_ts,
            endpoint="/api/v1/hydrometeorology/satellite-scenes",
            notes="Remotely sensed surface water footprint when scene flood masks are ingested.",
        ),
        DigitalTwinLayerSpec(
            layer_id="predicted_locality_risk",
            title="ML Event Locality Risk Scores",
            category="prediction",
            evidence_type="ml_impact_prediction",
            status="available" if pred_cnt > 0 else "unavailable",
            record_count=pred_cnt,
            source_dataset="SentinelAI Phase B Event Impact Pipeline",
            freshness_timestamp=pred_ts,
            endpoint=(
                f"/api/v1/predictions/events/{selected_event.id}" if selected_event else None
            ),
            notes="Relative event-specific risk score + explanation; supervised human review only.",
        ),
        DigitalTwinLayerSpec(
            layer_id="critical_infrastructure",
            title="Critical Infrastructure & Shelters",
            category="infrastructure",
            evidence_type="exposure_infrastructure",
            status="unavailable",
            record_count=0,
            source_dataset="OSM / PMGSY Roads / Verified Shelter Registry (Pending)",
            endpoint=None,
            notes="Unavailable: no verified Chandrapur shelter/road datasets ingested yet.",
        ),
    ]

    recent_runs = list(
        session.scalars(
            select(DigitalTwinSimulationRun)
            .order_by(DigitalTwinSimulationRun.created_at.desc())
            .limit(10)
        ).all()
    )

    return DigitalTwinStateResponse(
        district_name=district_name,
        storage_crs="EPSG:32644",
        output_crs="EPSG:4326",
        selected_event_id=str(selected_event.id) if selected_event else None,
        selected_event_name=selected_event.event_name if selected_event else None,
        layers=layers,
        hydraulic_readiness=build_hydraulic_readiness(session),
        recent_simulation_runs=[_serialize_sim_run(r) for r in recent_runs],
    )


def build_event_timeline(
    session: Session,
    flood_event_id: uuid.UUID,
) -> DigitalTwinTimelineResponse:
    """Assemble chronological event snapshots from real timestamped DB tables only."""
    event = session.scalar(select(FloodEvent).where(FloodEvent.id == flood_event_id))
    if event is None:
        raise ValueError(f"FloodEvent {flood_event_id} not found.")

    snapshots: list[DigitalTwinTimelineSnapshot] = []

    weather_days = session.execute(
        select(
            func.date_trunc("day", WeatherObservation.observation_date).label("day_ts"),
            func.count(WeatherObservation.id).label("cnt"),
            func.avg(WeatherObservation.value_mm).label("avg_mm"),
        )
        .group_by("day_ts")
        .order_by("day_ts")
        .limit(90)
    ).all()
    for row in weather_days:
        if row.day_ts is None:
            continue
        snapshots.append(
            DigitalTwinTimelineSnapshot(
                timestamp=row.day_ts,
                snapshot_kind="rainfall_daily_aggregate",
                source_table="weather_observations",
                record_count=int(row.cnt),
                summary=(
                    f"Mean locality rainfall {float(row.avg_mm or 0.0):.1f} mm "
                    f"across {row.cnt} records."
                ),
            )
        )

    hydro_slots = session.execute(
        select(
            func.date_trunc("hour", HydrologicalObservation.observation_time).label("hr_ts"),
            func.count(HydrologicalObservation.id).label("cnt"),
        )
        .group_by("hr_ts")
        .order_by("hr_ts")
        .limit(90)
    ).all()
    for row in hydro_slots:
        if row.hr_ts is None:
            continue
        snapshots.append(
            DigitalTwinTimelineSnapshot(
                timestamp=row.hr_ts,
                snapshot_kind="hydrological_gauge_reading",
                source_table="hydrological_observations",
                record_count=int(row.cnt),
                summary=f"{row.cnt} gauge water-level / discharge readings recorded.",
            )
        )

    sat_scenes = session.scalars(
        select(SatelliteScene).order_by(SatelliteScene.acquisition_date.asc()).limit(50)
    ).all()
    for sc in sat_scenes:
        snapshots.append(
            DigitalTwinTimelineSnapshot(
                timestamp=sc.acquisition_date,
                snapshot_kind="satellite_acquisition",
                source_table="satellite_scenes",
                record_count=1,
                summary=f"Sentinel-1 {sc.scene_id} ({sc.processing_status})",
            )
        )

    pred_batches = session.execute(
        select(
            EventLocalityPrediction.prediction_timestamp,
            func.count(EventLocalityPrediction.id).label("cnt"),
        )
        .where(EventLocalityPrediction.flood_event_id == flood_event_id)
        .group_by(EventLocalityPrediction.prediction_timestamp)
        .order_by(EventLocalityPrediction.prediction_timestamp.asc())
    ).all()
    for ts, cnt in pred_batches:
        snapshots.append(
            DigitalTwinTimelineSnapshot(
                timestamp=ts,
                snapshot_kind="ml_prediction_batch",
                source_table="event_locality_predictions",
                record_count=int(cnt),
                summary=f"Calibrated ML risk scores issued for {cnt} localities.",
            )
        )

    snapshots.sort(key=lambda s: s.timestamp)
    empty_reason = (
        "No timestamped weather, gauge, satellite, or prediction snapshots recorded yet; "
        "SentinelAI never fabricates synthetic timeline frames."
        if not snapshots
        else None
    )
    return DigitalTwinTimelineResponse(
        flood_event_id=str(event.id),
        event_name=event.event_name,
        start_date=event.start_date,
        end_date=event.end_date,
        snapshot_count=len(snapshots),
        snapshots=snapshots,
        empty_reason=empty_reason,
    )


def get_locality_twin_overlay(
    session: Session,
    *,
    simplify_m: float = 150.0,
    event_id: uuid.UUID | None = None,
    taluka_id: int | None = None,
    limit: int = 2000,
    offset: int = 0,
) -> DigitalTwinLocalityOverlayResponse:
    """Return compact GeoJSON polygons enriched with Rust HAND & optional event predictions."""
    geom_expr = func.ST_Transform(
        func.ST_SimplifyPreserveTopology(Locality.geom, max(0.0, simplify_m))
        if simplify_m > 0
        else Locality.geom,
        OUTPUT_SRID,
    )
    filters = []
    if taluka_id is not None:
        filters.append(Locality.taluka_id == taluka_id)

    total = int(session.scalar(select(func.count(Locality.id)).where(*filters)) or 0)
    rows = session.execute(
        select(
            Locality.id,
            Locality.name,
            Locality.locality_type,
            Locality.reconciliation_status,
            Locality.area_sq_km,
            Taluka.name.label("taluka_name"),
            func.ST_AsGeoJSON(geom_expr, 5).label("geojson"),
        )
        .outerjoin(Taluka, Taluka.id == Locality.taluka_id)
        .where(*filters)
        .order_by(Locality.id)
        .limit(limit)
        .offset(offset)
    ).all()

    loc_ids = [int(r.id) for r in rows]
    hand_mean_map: dict[int, float] = {}
    hand_le_2m_map: dict[int, float] = {}
    elev_mean_map: dict[int, float] = {}
    builtup_map: dict[int, float] = {}

    if loc_ids:
        feat_rows = session.execute(
            select(
                LocalityFeature.locality_id,
                LocalityFeature.feature_name,
                cast(LocalityFeature.feature_value, SAFloat),
            )
            .where(
                LocalityFeature.locality_id.in_(loc_ids),
                LocalityFeature.feature_name.in_(
                    [
                        "hand_mean_m",
                        "hand_le_2m_frac",
                        "elevation_mean_m",
                        "landcover_builtup_frac",
                    ]
                ),
            )
            .order_by(LocalityFeature.processing_timestamp.asc())
        ).all()
        for lid, fname, val in feat_rows:
            if val is None:
                continue
            lid_i = int(lid)
            if fname == "hand_mean_m":
                hand_mean_map[lid_i] = float(val)
            elif fname == "hand_le_2m_frac":
                hand_le_2m_map[lid_i] = float(val)
            elif fname == "elevation_mean_m":
                elev_mean_map[lid_i] = float(val)
            elif fname == "landcover_builtup_frac":
                builtup_map[lid_i] = float(val)

    pred_map: dict[int, tuple[float, str, str]] = {}
    if event_id is not None and loc_ids:
        latest_run = session.scalar(
            select(PredictionModelRun.id)
            .where(PredictionModelRun.status == "completed")
            .order_by(PredictionModelRun.created_at.desc())
            .limit(1)
        )
        if latest_run is not None:
            preds = session.execute(
                select(
                    EventLocalityPrediction.locality_id,
                    EventLocalityPrediction.risk_score,
                    EventLocalityPrediction.risk_category,
                    EventLocalityPrediction.confidence_tier,
                ).where(
                    EventLocalityPrediction.flood_event_id == event_id,
                    EventLocalityPrediction.model_run_id == latest_run,
                    EventLocalityPrediction.locality_id.in_(loc_ids),
                )
            ).all()
            for lid, r_score, r_cat, c_tier in preds:
                pred_map[int(lid)] = (float(r_score), str(r_cat), str(c_tier))

    features: list[dict[str, Any]] = []
    for row in rows:
        lid = int(row.id)
        pred_info = pred_map.get(lid)
        features.append(
            {
                "type": "Feature",
                "id": lid,
                "geometry": json.loads(row.geojson),
                "properties": {
                    "id": lid,
                    "name": row.name,
                    "locality_type": row.locality_type,
                    "taluka_name": row.taluka_name,
                    "reconciliation_status": row.reconciliation_status,
                    "is_identity_unverified": row.reconciliation_status != "confirmed_lgd",
                    "area_sq_km": row.area_sq_km,
                    "hand_mean_m": hand_mean_map.get(lid),
                    "hand_le_2m_frac": hand_le_2m_map.get(lid),
                    "elevation_mean_m": elev_mean_map.get(lid),
                    "landcover_builtup_frac": builtup_map.get(lid),
                    "risk_score": pred_info[0] if pred_info else None,
                    "risk_category": pred_info[1] if pred_info else None,
                    "confidence_tier": pred_info[2] if pred_info else None,
                },
            }
        )

    return DigitalTwinLocalityOverlayResponse(
        features=features,
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
        metadata={
            "storage_crs": "EPSG:32644",
            "output_crs": "EPSG:4326",
            "simplify_m": simplify_m,
            "event_id": str(event_id) if event_id else None,
            "hand_evidence_note": (
                "hand_mean_m / hand_le_2m_frac reflect static D8 DEM drainage relief only."
            ),
        },
    )


def get_locality_twin_dossier(
    session: Session,
    locality_id: int,
    *,
    event_id: uuid.UUID | None = None,
) -> DigitalTwinLocalityDossierResponse:
    """Return full integrated twin inspection dossier for one Chandrapur locality."""
    row = session.execute(
        select(
            Locality,
            Taluka.name.label("taluka_name"),
            func.ST_Y(
                func.ST_Transform(func.ST_Centroid(Locality.geom), OUTPUT_SRID)
            ).label("lat"),
            func.ST_X(
                func.ST_Transform(func.ST_Centroid(Locality.geom), OUTPUT_SRID)
            ).label("lon"),
        )
        .outerjoin(Taluka, Taluka.id == Locality.taluka_id)
        .where(Locality.id == locality_id)
    ).first()
    if row is None:
        raise ValueError(f"Locality {locality_id} not found.")

    loc: Locality = row.Locality
    feat_rows = session.scalars(
        select(LocalityFeature)
        .where(LocalityFeature.locality_id == locality_id)
        .order_by(LocalityFeature.processing_timestamp.asc())
    ).all()
    feats = {
        f.feature_name: float(f.feature_value)
        for f in feat_rows
        if f.feature_value is not None
    }

    terrain = {
        "elevation_mean_m": feats.get("elevation_mean_m"),
        "elevation_min_m": feats.get("elevation_min_m"),
        "slope_mean_deg": feats.get("slope_mean_deg"),
        "hand_mean_m": feats.get("hand_mean_m"),
        "hand_min_m": feats.get("hand_min_m"),
        "hand_le_2m_frac": feats.get("hand_le_2m_frac"),
        "hand_le_5m_frac": feats.get("hand_le_5m_frac"),
    }
    landcover = {
        "builtup_frac": feats.get("landcover_builtup_frac"),
        "cropland_frac": feats.get("landcover_cropland_frac"),
        "tree_cover_frac": feats.get("landcover_tree_cover_frac"),
        "water_frac": feats.get("landcover_water_frac"),
    }
    river_prox = {
        "dist_nearest_classified_river_m": feats.get("dist_nearest_classified_river_m"),
        "dist_nearest_mainstem_river_m": feats.get("dist_nearest_mainstem_river_m"),
    }

    gt_payload: dict[str, Any] | None = None
    pred_payload: dict[str, Any] | None = None
    if event_id is not None:
        lbl = session.scalar(
            select(LocalityFloodLabel).where(
                LocalityFloodLabel.flood_event_id == event_id,
                LocalityFloodLabel.locality_id == locality_id,
            )
        )
        if lbl is not None:
            gt_payload = {
                "label_status": lbl.label_status,
                "confidence": lbl.confidence,
                "evidence_type": lbl.evidence_type,
                "evidence_reference": lbl.evidence_reference,
                "observed_at": lbl.observed_at.isoformat() if lbl.observed_at else None,
            }
        pred = session.scalar(
            select(EventLocalityPrediction)
            .join(PredictionModelRun, PredictionModelRun.id == EventLocalityPrediction.model_run_id)
            .where(
                EventLocalityPrediction.flood_event_id == event_id,
                EventLocalityPrediction.locality_id == locality_id,
            )
            .order_by(PredictionModelRun.created_at.desc())
            .limit(1)
        )
        if pred is not None:
            pred_payload = {
                "risk_score": pred.risk_score,
                "risk_category": pred.risk_category,
                "confidence_tier": pred.confidence_tier,
                "uncertainty_interval": pred.uncertainty_interval,
                "top_drivers": pred.top_drivers_json,
                "missing_data_warnings": pred.missing_data_warnings,
                "explanation_summary": pred.explanation_summary,
            }

    notes = [
        "HAND drainage heights (Rust D8 kernel) measure static relief above nearest river.",
        "Event ML predictions require verified training labels and officer supervision.",
    ]
    if loc.reconciliation_status != "confirmed_lgd":
        notes.append(
            f"Locality identity status is '{loc.reconciliation_status}' (not yet LGD-confirmed)."
        )

    return DigitalTwinLocalityDossierResponse(
        locality_id=loc.id,
        name=loc.name,
        locality_type=loc.locality_type,
        taluka_name=row.taluka_name,
        reconciliation_status=loc.reconciliation_status,
        is_identity_unverified=loc.reconciliation_status != "confirmed_lgd",
        lgd_code=loc.lgd_code,
        area_sq_km=loc.area_sq_km,
        centroid_lat=float(row.lat),
        centroid_lon=float(row.lon),
        terrain_metrics=terrain,
        landcover_metrics=landcover,
        river_proximity=river_prox,
        ground_truth_label=gt_payload,
        event_prediction=pred_payload,
        evidence_separation_notes=notes,
    )


def evaluate_hydraulic_boundary_run(
    session: Session,
    *,
    scenario_name: str,
    flood_event_id: uuid.UUID | None = None,
) -> DigitalTwinSimulationRunItem:
    """Record an auditable hydraulic simulation boundary check (never fakes inundation)."""
    readiness = build_hydraulic_readiness(session)
    run = DigitalTwinSimulationRun(
        id=uuid.uuid4(),
        flood_event_id=flood_event_id,
        scenario_name=scenario_name,
        simulation_kind="hydraulic_boundary_check",
        engine_name=readiness.engine_planned,
        status=readiness.status,
        parameters_json={"terrain_hand_ready": readiness.terrain_hand_ready},
        summary_json={
            "missing_inputs_count": len(readiness.missing_hydraulic_inputs),
            "missing_hydraulic_inputs": readiness.missing_hydraulic_inputs,
        },
        limitations_text=readiness.evidence_separation_notice,
        created_at=datetime.now(UTC),
    )
    session.add(run)
    session.commit()
    session.refresh(run)
    return _serialize_sim_run(run)
