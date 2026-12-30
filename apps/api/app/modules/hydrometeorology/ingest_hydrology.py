"""Hydrological gauge observations and historical flood-event ingestion adapters.

Supports CWC/India-WRIS gauge CSVs and INDOFLOODS / district-level flood event
registries with strict station verification and zero district-to-village label fabrication.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.geography import District, MonitoringStation
from app.models.hydrometeorology import FloodEvent, HydrologicalObservation
from app.modules.geography.data_source_registry import register_data_source
from app.modules.geography.geometry_utils import compute_sha256
from app.modules.hydrometeorology.ingest_rainfall import PROCESSING_VERSION, TARGET_CRS

VERIFIED_STATION_STATUSES = frozenset({"verified_cwc", "verified"})


@dataclass(frozen=True)
class StationLookupEntry:
    """Minimal verified/unverified station metadata needed for gauge CSV validation."""

    id: int
    station_code: str
    verification_status: str


@dataclass(frozen=True)
class ParsedGaugeBatch:
    """Deterministic result of parsing a CWC gauge CSV against known stations."""

    observations: list[dict[str, Any]]
    excluded_unverified_rows: int
    unmatched_station_codes: list[str]
    matched_station_codes: list[str]


def _normalize_utc(dt: datetime | pd.Timestamp) -> datetime:
    py_dt = dt.to_pydatetime() if isinstance(dt, pd.Timestamp) else dt
    if py_dt.tzinfo is None:
        return py_dt.replace(tzinfo=UTC)
    return py_dt.astimezone(UTC)


def parse_cwc_gauge_csv(
    df: pd.DataFrame,
    stations_by_code: dict[str, StationLookupEntry],
) -> ParsedGaugeBatch:
    """Parse CWC gauge rows into separate `water_level` and `discharge` records.

    - Matches strictly on `station_id` -> `MonitoringStation.station_code`.
    - Excludes any station whose `verification_status` is not verified.
    - Keeps `water_level` (`m`) and `discharge` (`cms`) as distinct typed observations.
    """
    if df.empty:
        return ParsedGaugeBatch(
            observations=[],
            excluded_unverified_rows=0,
            unmatched_station_codes=[],
            matched_station_codes=[],
        )

    observations: list[dict[str, Any]] = []
    excluded_unverified_rows = 0
    unmatched_codes: set[str] = set()
    matched_codes: set[str] = set()

    for _, row in df.iterrows():
        raw_code = str(row.get("station_id", "") or "").strip()
        if not raw_code:
            continue
        station = stations_by_code.get(raw_code)
        if station is None:
            unmatched_codes.add(raw_code)
            continue
        if station.verification_status not in VERIFIED_STATION_STATUSES:
            excluded_unverified_rows += 1
            continue

        obs_time_raw = row.get("observation_time")
        if pd.isna(obs_time_raw):
            continue
        obs_time = _normalize_utc(pd.to_datetime(obs_time_raw, utc=False))
        matched_codes.add(raw_code)

        for measurement_type, value_col, unit in (
            ("water_level", "water_level_m", "m"),
            ("discharge", "discharge_cms", "cms"),
        ):
            if value_col not in df.columns:
                continue
            raw_val = pd.to_numeric(row.get(value_col), errors="coerce")
            if pd.isna(raw_val):
                continue
            val_float = float(raw_val)
            observations.append(
                {
                    "monitoring_station_id": station.id,
                    "observation_time": obs_time,
                    "measurement_type": measurement_type,
                    "raw_value": val_float,
                    "value": val_float,
                    "unit": unit,
                    "normalized_unit": unit,
                    "verification_status": "verified",
                    "quality_flag": "raw",
                    "processing_version": PROCESSING_VERSION,
                }
            )

    return ParsedGaugeBatch(
        observations=observations,
        excluded_unverified_rows=excluded_unverified_rows,
        unmatched_station_codes=sorted(unmatched_codes),
        matched_station_codes=sorted(matched_codes),
    )


def ingest_cwc_gauge_data(
    file_path: Path,
    data_source_id: uuid.UUID | None,
    ingestion_run_id: uuid.UUID | None,
    session: Session,
) -> dict[str, Any]:
    """Ingest CWC / India-WRIS gauge CSV into `hydrological_observations`.

    Expected columns: `station_id, observation_time, water_level_m, discharge_cms`
    """
    if not file_path.exists():
        raise FileNotFoundError(f"CWC gauge file not found: {file_path}")

    df = pd.read_csv(file_path, parse_dates=["observation_time"])
    stations = list(session.scalars(select(MonitoringStation)).all())
    stations_by_code = {
        s.station_code: StationLookupEntry(
            id=int(s.id),
            station_code=s.station_code,
            verification_status=s.verification_status,
        )
        for s in stations
    }

    parsed = parse_cwc_gauge_csv(df, stations_by_code)

    resolved_source_id = data_source_id
    if resolved_source_id is None:
        src, _ = register_data_source(
            session,
            provider="Central Water Commission (CWC) / India-WRIS",
            dataset_name=f"CWC Gauge Observations ({file_path.name})",
            source_url="https://indiawris.gov.in/wris/",
            downloaded_at=datetime.now(UTC),
            retrieval_method="local_csv_import",
            license_name="National Water Data Policy",
            source_crs="EPSG:4326",
            target_crs=TARGET_CRS,
            dataset_version="cwc_gauge_v1",
            file_checksum=compute_sha256(file_path),
            geographic_coverage="Godavari Basin (Wardha & Wainganga gauges)",
            temporal_coverage=None,
            validation_status="raw",
            record_count=len(parsed.observations),
        )
        resolved_source_id = src.id

    rows = [
        {
            "id": uuid.uuid4(),
            "data_source_id": resolved_source_id,
            "ingestion_run_id": ingestion_run_id,
            **obs,
        }
        for obs in parsed.observations
    ]

    inserted_total = 0
    batch_size = 1000
    for i in range(0, len(rows), batch_size):
        stmt = (
            pg_insert(HydrologicalObservation)
            .values(rows[i : i + batch_size])
            .on_conflict_do_nothing(
                index_elements=[
                    "data_source_id",
                    "monitoring_station_id",
                    "observation_time",
                    "measurement_type",
                ]
            )
        )
        res = session.execute(stmt)
        inserted_total += int(getattr(res, "rowcount", 0) or 0)

    session.flush()
    return {
        "records_processed": len(rows),
        "records_inserted": inserted_total,
        "stations_matched": len(parsed.matched_station_codes),
        "excluded_unverified_rows": parsed.excluded_unverified_rows,
        "unmatched_station_codes": parsed.unmatched_station_codes,
        "ingestion_status": "completed",
    }


def parse_indofloods_events_csv(
    df: pd.DataFrame,
    *,
    district_id: int | None,
    target_district_name: str = "Chandrapur",
) -> list[dict[str, Any]]:
    """Parse district-level historical flood event rows without inventing locality labels."""
    if df.empty:
        return []

    events: list[dict[str, Any]] = []
    target_norm = target_district_name.strip().lower()

    for _, row in df.iterrows():
        district_val = str(row.get("district", "") or "").strip().lower()
        if district_val != target_norm:
            continue

        source_record_id = str(row.get("event_id", "") or "").strip() or None
        event_name = str(row.get("event_name", "") or "").strip() or (
            f"{target_district_name} flood {source_record_id or 'unknown'}"
        )
        event_type = str(row.get("event_type", "") or "").strip() or "riverine_flood"

        start_raw = row.get("start_date")
        end_raw = row.get("end_date")
        start_dt = (
            _normalize_utc(pd.to_datetime(start_raw, dayfirst=True))
            if pd.notna(start_raw)
            else None
        )
        end_dt = (
            _normalize_utc(pd.to_datetime(end_raw, dayfirst=True))
            if pd.notna(end_raw)
            else None
        )

        events.append(
            {
                "event_name": event_name,
                "event_type": event_type,
                "start_date": start_dt,
                "end_date": end_dt,
                "district_id": district_id,
                "source_record_id": source_record_id,
                "source_references": {
                    "source": "indofloods",
                    "source_record_id": source_record_id,
                    "scope": "district_level_only",
                },
                "evidence_confidence": "low",
                "verification_status": "raw",
                "processing_version": PROCESSING_VERSION,
            }
        )

    return events


def ingest_indofloods_events(
    file_path: Path,
    data_source_id: uuid.UUID | None,
    ingestion_run_id: uuid.UUID | None,
    session: Session,
) -> dict[str, Any]:
    """Ingest district-level historical flood events into `flood_events` (never locality labels)."""
    if not file_path.exists():
        raise FileNotFoundError(f"INDOFLOODS events file not found: {file_path}")

    df = pd.read_csv(file_path)
    chandrapur = session.scalar(select(District).where(District.name == "Chandrapur"))
    district_id = int(chandrapur.id) if chandrapur is not None else None

    if data_source_id is None:
        register_data_source(
            session,
            provider="HydroSense Lab IIT Delhi",
            dataset_name=f"Historical Flood Events ({file_path.name})",
            source_url="https://zenodo.org/records/14584654",
            downloaded_at=datetime.now(UTC),
            retrieval_method="local_csv_import",
            license_name="CC BY 4.0",
            source_crs=None,
            target_crs=None,
            dataset_version="v1",
            file_checksum=compute_sha256(file_path),
            geographic_coverage="Chandrapur District, Maharashtra",
            temporal_coverage=None,
            validation_status="raw",
            record_count=len(df),
        )

    parsed_events = parse_indofloods_events_csv(df, district_id=district_id)
    rows = [
        {
            "id": uuid.uuid4(),
            "ingestion_run_id": ingestion_run_id,
            **event,
        }
        for event in parsed_events
    ]

    inserted_total = 0
    batch_size = 500
    for i in range(0, len(rows), batch_size):
        stmt = (
            pg_insert(FloodEvent)
            .values(rows[i : i + batch_size])
            .on_conflict_do_nothing()
        )
        res = session.execute(stmt)
        inserted_total += int(getattr(res, "rowcount", 0) or 0)

    session.flush()
    return {
        "events_processed": len(rows),
        "events_inserted": inserted_total,
        "ingestion_status": "completed",
    }


__all__ = [
    "ParsedGaugeBatch",
    "StationLookupEntry",
    "ingest_cwc_gauge_data",
    "ingest_indofloods_events",
    "parse_cwc_gauge_csv",
    "parse_indofloods_events_csv",
]
