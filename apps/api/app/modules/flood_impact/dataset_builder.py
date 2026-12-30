"""Leakage-guarded event x locality feature matrix builder and readiness diagnostics."""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.geography import Locality, LocalityFeature, MonitoringStation
from app.models.hydrometeorology import (
    FloodEvent,
    HydrologicalObservation,
    SatelliteScene,
    WeatherObservation,
)
from app.models.prediction import LocalityFloodLabel

FEATURE_SCHEMA_VERSION = "phase_b_v1"

HYDROMET_FEATURE_COLUMNS: tuple[str, ...] = (
    "rain_24h_mm",
    "rain_48h_mm",
    "rain_72h_mm",
    "rain_antecedent_7d_mm",
    "river_level_latest_m",
    "river_level_rise_24h_m",
    "river_discharge_latest_cumecs",
)

TERRAIN_FEATURE_COLUMNS: tuple[str, ...] = (
    "elevation_mean_m",
    "elevation_min_m",
    "slope_mean_deg",
    "low_elevation_fraction",
    "hand_mean_m",
    "hand_min_m",
    "hand_le_2m_frac",
    "hand_le_5m_frac",
    "dist_nearest_classified_river_m",
    "dist_nearest_mainstem_river_m",
)

LANDCOVER_FEATURE_COLUMNS: tuple[str, ...] = (
    "landcover_builtup_frac",
    "landcover_cropland_frac",
    "landcover_water_frac",
    "landcover_tree_cover_frac",
)

HISTORICAL_SEASONAL_COLUMNS: tuple[str, ...] = (
    "prior_verified_flood_count",
    "monsoon_month_sin",
    "monsoon_month_cos",
)

ALL_FEATURE_COLUMNS: tuple[str, ...] = (
    HYDROMET_FEATURE_COLUMNS
    + TERRAIN_FEATURE_COLUMNS
    + LANDCOVER_FEATURE_COLUMNS
    + HISTORICAL_SEASONAL_COLUMNS
)

STATIC_DB_FEATURE_NAMES: tuple[str, ...] = TERRAIN_FEATURE_COLUMNS + LANDCOVER_FEATURE_COLUMNS

SUPERVISED_LABELS = {"confirmed_affected", "confirmed_unaffected"}
EXCLUDED_AMBIGUOUS_LABELS = {"unknown", "unverified"}


@dataclass(frozen=True)
class EventLocalityFeatureRow:
    """Single leakage-checked feature vector for an (event, locality) pair."""

    flood_event_id: str
    locality_id: int
    locality_name: str
    taluka_id: int
    prediction_cutoff_at: datetime
    features: dict[str, float | None]
    missing_features: list[str]
    data_freshness: dict[str, Any]
    evidence_references: list[str]
    label_status: str | None = None
    binary_target: int | None = None


@dataclass(frozen=True)
class TrainingReadinessReport:
    """Honest empirical inventory of Chandrapur readiness for ML training vs blockers."""

    status: str  # "ready" | "blocked_insufficient_labels"
    can_train_supervised_model: bool
    feature_schema_version: str
    localities_total: int
    localities_with_static_terrain: int
    localities_with_hand: int
    flood_events_total: int
    verified_events_with_dates: int
    weather_observations_total: int
    hydrological_observations_total: int
    satellite_scenes_total: int
    label_counts: dict[str, int]
    minimum_required_events: int
    minimum_required_positive_labels: int
    minimum_required_negative_labels: int
    blockers: list[str] = field(default_factory=list)
    available_capabilities: list[str] = field(default_factory=list)


def assert_no_temporal_leakage(
    timestamps: list[datetime],
    cutoff_at: datetime,
    *,
    source_name: str,
) -> None:
    """Fail closed if any input observation/event timestamp occurs after prediction_cutoff_at."""
    for ts in timestamps:
        if ts > cutoff_at:
            raise ValueError(
                f"Temporal leakage detected in {source_name}: timestamp {ts.isoformat()} "
                f"exceeds prediction_cutoff_at {cutoff_at.isoformat()}."
            )


def assert_no_unknown_as_unaffected(label_statuses: list[str]) -> list[int]:
    """Validate label statuses strictly; forbid mapping 'unknown'/'unverified' to negative class."""
    targets: list[int] = []
    for status in label_statuses:
        if status == "confirmed_affected":
            targets.append(1)
        elif status == "confirmed_unaffected":
            targets.append(0)
        elif status in EXCLUDED_AMBIGUOUS_LABELS:
            raise ValueError(
                f"Label status '{status}' must never be mapped to negative class (0); "
                "exclude unknown/unverified records before supervised training."
            )
        else:
            raise ValueError(f"Unsupported label_status '{status}'.")
    return targets


def assert_event_holdout_split(
    train_rows: list[EventLocalityFeatureRow],
    eval_rows: list[EventLocalityFeatureRow],
    *,
    split_strategy: str,
) -> None:
    """Verify zero group overlap between training and evaluation partitions."""
    if split_strategy == "temporal_event_holdout":
        overlap = {r.flood_event_id for r in train_rows} & {r.flood_event_id for r in eval_rows}
        if overlap:
            raise ValueError(
                f"Event holdout leakage detected: flood_event_ids {sorted(overlap)} "
                "appear in both training and evaluation splits."
            )
    elif split_strategy == "spatial_taluka_holdout":
        overlap_t = {r.taluka_id for r in train_rows} & {r.taluka_id for r in eval_rows}
        if overlap_t:
            raise ValueError(
                f"Spatial taluka holdout leakage detected: taluka_ids {sorted(overlap_t)} "
                "appear in both training and evaluation splits."
            )


def feature_rows_to_matrix(rows: list[EventLocalityFeatureRow]) -> np.ndarray:
    """Convert ordered feature dicts to a deterministic float64 NumPy design matrix."""
    arr = np.full((len(rows), len(ALL_FEATURE_COLUMNS)), np.nan, dtype=np.float64)
    for i, row in enumerate(rows):
        for j, col in enumerate(ALL_FEATURE_COLUMNS):
            val = row.features.get(col)
            if val is not None and math.isfinite(float(val)):
                arr[i, j] = float(val)
    return arr


def assess_training_readiness(
    session: Session,
    *,
    min_events: int = 3,
    min_positives: int = 25,
    min_negatives: int = 25,
) -> TrainingReadinessReport:
    """Audit live PostGIS tables and report exact empirical ML readiness or blockers."""
    localities_total = int(session.scalar(select(func.count(Locality.id))) or 0)
    localities_with_terrain = int(
        session.scalar(
            select(func.count(func.distinct(LocalityFeature.locality_id))).where(
                LocalityFeature.feature_name == "elevation_mean_m"
            )
        )
        or 0
    )
    localities_with_hand = int(
        session.scalar(
            select(func.count(func.distinct(LocalityFeature.locality_id))).where(
                LocalityFeature.feature_name == "hand_mean_m"
            )
        )
        or 0
    )
    flood_events_total = int(session.scalar(select(func.count(FloodEvent.id))) or 0)
    verified_events_with_dates = int(
        session.scalar(
            select(func.count(FloodEvent.id)).where(FloodEvent.start_date.is_not(None))
        )
        or 0
    )
    weather_total = int(session.scalar(select(func.count(WeatherObservation.id))) or 0)
    hydro_total = int(session.scalar(select(func.count(HydrologicalObservation.id))) or 0)
    sat_total = int(session.scalar(select(func.count(SatelliteScene.id))) or 0)

    label_rows = session.execute(
        select(LocalityFloodLabel.label_status, func.count(LocalityFloodLabel.id)).group_by(
            LocalityFloodLabel.label_status
        )
    ).all()
    label_counts: dict[str, int] = {
        "confirmed_affected": 0,
        "confirmed_unaffected": 0,
        "unverified": 0,
        "unknown": 0,
    }
    for status, cnt in label_rows:
        label_counts[str(status)] = int(cnt)

    labeled_events = int(
        session.scalar(
            select(func.count(func.distinct(LocalityFloodLabel.flood_event_id))).where(
                LocalityFloodLabel.label_status.in_(SUPERVISED_LABELS)
            )
        )
        or 0
    )

    blockers: list[str] = []
    if flood_events_total == 0 or verified_events_with_dates < min_events:
        blockers.append(
            f"Historical flood event registry has {verified_events_with_dates} dated events "
            f"(minimum {min_events} required for temporal event holdout evaluation)."
        )
    if label_counts["confirmed_affected"] < min_positives:
        blockers.append(
            f"Confirmed affected locality labels: {label_counts['confirmed_affected']} "
            f"(minimum {min_positives} required; district-level records cannot substitute for "
            "village-level ground truth)."
        )
    if label_counts["confirmed_unaffected"] < min_negatives:
        blockers.append(
            f"Confirmed unaffected locality labels: {label_counts['confirmed_unaffected']} "
            f"(minimum {min_negatives} required; 'unknown' labels are never coerced to 0)."
        )
    if labeled_events < min_events:
        blockers.append(
            f"Distinct flood events with supervised locality labels: {labeled_events} "
            f"(minimum {min_events} required)."
        )
    if weather_total == 0:
        blockers.append(
            "Weather observations (IMD/GPM rainfall time series) count is 0 in PostGIS."
        )
    if hydro_total == 0:
        blockers.append(
            "Hydrological observations (CWC water level/discharge) count is 0 in PostGIS."
        )

    available = [
        f"Chandrapur locality polygons & LGD registry ({localities_total} localities)",
        (
            f"Static Copernicus GLO-30 DEM, slope, river distance, and ESA WorldCover features "
            f"({localities_with_terrain}/{localities_total} localities)"
        ),
        (
            f"Rust-accelerated D8 HAND terrain metrics "
            f"({localities_with_hand}/{localities_total} localities)"
        ),
        (
            f"Sentinel-1 satellite catalog records present: {sat_total}; "
            "dataset builder & leakage guards operational"
        ),
    ]

    can_train = len(blockers) == 0
    return TrainingReadinessReport(
        status="ready" if can_train else "blocked_insufficient_labels",
        can_train_supervised_model=can_train,
        feature_schema_version=FEATURE_SCHEMA_VERSION,
        localities_total=localities_total,
        localities_with_static_terrain=localities_with_terrain,
        localities_with_hand=localities_with_hand,
        flood_events_total=flood_events_total,
        verified_events_with_dates=verified_events_with_dates,
        weather_observations_total=weather_total,
        hydrological_observations_total=hydro_total,
        satellite_scenes_total=sat_total,
        label_counts=label_counts,
        minimum_required_events=min_events,
        minimum_required_positive_labels=min_positives,
        minimum_required_negative_labels=min_negatives,
        blockers=blockers,
        available_capabilities=available,
    )


def build_event_feature_matrix(
    session: Session,
    flood_event_id: uuid.UUID,
    *,
    prediction_cutoff_at: datetime | None = None,
    only_supervised_labeled: bool = False,
) -> list[EventLocalityFeatureRow]:
    """Assemble leakage-safe (event, locality) feature rows as of prediction_cutoff_at."""
    event = session.scalar(select(FloodEvent).where(FloodEvent.id == flood_event_id))
    if event is None:
        raise ValueError(f"FloodEvent {flood_event_id} not found.")

    cutoff = prediction_cutoff_at or event.start_date
    if cutoff is None:
        raise ValueError(
            f"FloodEvent {flood_event_id} has no start_date and no cutoff timestamp was supplied."
        )

    localities = list(
        session.scalars(select(Locality).order_by(Locality.id)).all()
    )
    if not localities:
        return []

    # 1. Latest static terrain / HAND / landcover features per locality.
    feature_rows = session.execute(
        select(
            LocalityFeature.locality_id,
            LocalityFeature.feature_name,
            LocalityFeature.feature_value,
            LocalityFeature.processing_timestamp,
        ).where(LocalityFeature.feature_name.in_(STATIC_DB_FEATURE_NAMES))
    ).all()
    static_by_loc: dict[int, dict[str, tuple[float, datetime]]] = {}
    for loc_id, fname, fval, ts in feature_rows:
        if fval is None:
            continue
        loc_map = static_by_loc.setdefault(int(loc_id), {})
        prev = loc_map.get(str(fname))
        if prev is None or ts > prev[1]:
            loc_map[str(fname)] = (float(fval), ts)

    # 2. Weather observations strictly <= cutoff (window: cutoff - 7d .. cutoff).
    w_start_7d = cutoff - timedelta(days=7)
    w_start_72h = cutoff - timedelta(hours=72)
    w_start_48h = cutoff - timedelta(hours=48)
    w_start_24h = cutoff - timedelta(hours=24)

    weather_rows = session.execute(
        select(
            WeatherObservation.locality_id,
            WeatherObservation.observation_date,
            WeatherObservation.value_mm,
        ).where(
            WeatherObservation.observation_date <= cutoff,
            WeatherObservation.observation_date >= w_start_7d,
            WeatherObservation.validation_status != "rejected",
            WeatherObservation.value_mm.is_not(None),
        )
    ).all()
    assert_no_temporal_leakage(
        [r.observation_date for r in weather_rows], cutoff, source_name="weather_observations"
    )
    weather_by_loc: dict[int, list[tuple[datetime, float]]] = {}
    latest_rain_ts: datetime | None = None
    for w_loc_id, obs_ts, val_mm in weather_rows:
        if w_loc_id is not None and val_mm is not None:
            weather_by_loc.setdefault(int(w_loc_id), []).append((obs_ts, float(val_mm)))
        if latest_rain_ts is None or obs_ts > latest_rain_ts:
            latest_rain_ts = obs_ts

    # 3. Hydrological gauge observations strictly <= cutoff.
    hydro_rows = session.execute(
        select(
            HydrologicalObservation.monitoring_station_id,
            HydrologicalObservation.observation_time,
            HydrologicalObservation.measurement_type,
            HydrologicalObservation.value,
        )
        .join(
            MonitoringStation,
            MonitoringStation.id == HydrologicalObservation.monitoring_station_id,
        )
        .where(
            HydrologicalObservation.observation_time <= cutoff,
            HydrologicalObservation.observation_time >= w_start_7d,
            HydrologicalObservation.verification_status != "unverified_excluded",
            HydrologicalObservation.value.is_not(None),
        )
        .order_by(HydrologicalObservation.observation_time.asc())
    ).all()
    assert_no_temporal_leakage(
        [r.observation_time for r in hydro_rows],
        cutoff,
        source_name="hydrological_observations",
    )
    latest_level: float | None = None
    level_24h_ago: float | None = None
    latest_discharge: float | None = None
    latest_hydro_ts: datetime | None = None
    for _st_id, obs_ts, m_type, val in hydro_rows:
        if latest_hydro_ts is None or obs_ts > latest_hydro_ts:
            latest_hydro_ts = obs_ts
        if m_type == "water_level" and val is not None:
            latest_level = float(val)
            if obs_ts <= w_start_24h:
                level_24h_ago = float(val)
        elif m_type == "discharge" and val is not None:
            latest_discharge = float(val)
    river_rise_24h = (
        round(latest_level - level_24h_ago, 4)
        if latest_level is not None and level_24h_ago is not None
        else None
    )

    # 4. Prior verified flood label count strictly BEFORE current event start.
    prior_cutoff = event.start_date or cutoff
    prior_rows = session.execute(
        select(LocalityFloodLabel.locality_id, func.count(LocalityFloodLabel.id))
        .join(FloodEvent, FloodEvent.id == LocalityFloodLabel.flood_event_id)
        .where(
            LocalityFloodLabel.label_status == "confirmed_affected",
            FloodEvent.id != event.id,
            FloodEvent.end_date.is_not(None),
            FloodEvent.end_date < prior_cutoff,
        )
        .group_by(LocalityFloodLabel.locality_id)
    ).all()
    prior_count_map = {int(r[0]): int(r[1]) for r in prior_rows}

    # 5. Labels for THIS event (if present).
    label_rows = session.scalars(
        select(LocalityFloodLabel).where(LocalityFloodLabel.flood_event_id == flood_event_id)
    ).all()
    label_by_loc = {int(lbl.locality_id): lbl for lbl in label_rows}

    angle = 2.0 * math.pi * (cutoff.month / 12.0)
    month_sin = round(math.sin(angle), 6)
    month_cos = round(math.cos(angle), 6)

    built_rows: list[EventLocalityFeatureRow] = []
    for loc in localities:
        lbl = label_by_loc.get(loc.id)
        lbl_status = lbl.label_status if lbl is not None else None
        if only_supervised_labeled and lbl_status not in SUPERVISED_LABELS:
            continue

        binary_target: int | None = None
        if lbl_status == "confirmed_affected":
            binary_target = 1
        elif lbl_status == "confirmed_unaffected":
            binary_target = 0

        loc_weather = weather_by_loc.get(loc.id, [])
        if loc_weather:
            r24 = sum(v for ts, v in loc_weather if ts > w_start_24h)
            r48 = sum(v for ts, v in loc_weather if ts > w_start_48h)
            r72 = sum(v for ts, v in loc_weather if ts > w_start_72h)
            r7d = sum(v for _, v in loc_weather)
        else:
            r24 = r48 = r72 = r7d = None  # type: ignore[assignment]

        feats: dict[str, float | None] = {
            "rain_24h_mm": round(r24, 3) if r24 is not None else None,
            "rain_48h_mm": round(r48, 3) if r48 is not None else None,
            "rain_72h_mm": round(r72, 3) if r72 is not None else None,
            "rain_antecedent_7d_mm": round(r7d, 3) if r7d is not None else None,
            "river_level_latest_m": round(latest_level, 3) if latest_level is not None else None,
            "river_level_rise_24h_m": river_rise_24h,
            "river_discharge_latest_cumecs": (
                round(latest_discharge, 3) if latest_discharge is not None else None
            ),
        }

        loc_static = static_by_loc.get(loc.id, {})
        for fname in STATIC_DB_FEATURE_NAMES:
            feats[fname] = loc_static[fname][0] if fname in loc_static else None

        feats["prior_verified_flood_count"] = float(prior_count_map.get(loc.id, 0))
        feats["monsoon_month_sin"] = month_sin
        feats["monsoon_month_cos"] = month_cos

        missing = [k for k in ALL_FEATURE_COLUMNS if feats.get(k) is None]
        ev_refs: list[str] = []
        if lbl is not None and lbl.evidence_reference:
            ev_refs.append(lbl.evidence_reference)
        if loc_weather:
            ev_refs.append("weather_observations")
        if hydro_rows:
            ev_refs.append("hydrological_observations")
        if loc_static:
            ev_refs.append("locality_features (DEM/HAND/WorldCover)")

        built_rows.append(
            EventLocalityFeatureRow(
                flood_event_id=str(flood_event_id),
                locality_id=loc.id,
                locality_name=loc.name,
                taluka_id=int(loc.taluka_id or 0),
                prediction_cutoff_at=cutoff,
                features=feats,
                missing_features=missing,
                data_freshness={
                    "prediction_cutoff_at": cutoff.isoformat(),
                    "latest_rainfall_at": latest_rain_ts.isoformat() if latest_rain_ts else None,
                    "latest_hydro_at": latest_hydro_ts.isoformat() if latest_hydro_ts else None,
                    "static_feature_count": len(loc_static),
                    "missing_feature_count": len(missing),
                },
                evidence_references=ev_refs,
                label_status=lbl_status,
                binary_target=binary_target,
            )
        )

    return built_rows
