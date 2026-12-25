"""Append-only helper for DataSource provenance registration."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.data_source import DataSource


def register_data_source(
    session: Session,
    *,
    provider: str,
    dataset_name: str,
    source_url: str,
    downloaded_at: datetime,
    retrieval_method: str,
    license_name: str,
    source_crs: str | None,
    target_crs: str | None,
    dataset_version: str | None,
    file_checksum: str,
    geographic_coverage: str,
    temporal_coverage: str | None,
    validation_status: str,
    record_count: int | None = None,
    metadata_json: dict[str, Any] | None = None,
) -> tuple[DataSource, bool]:
    """Insert a new DataSource or return the existing immutable match (never overwrite)."""
    existing = session.execute(
        select(DataSource).where(
            DataSource.provider == provider,
            DataSource.dataset_name == dataset_name,
            DataSource.file_checksum == file_checksum,
        )
    ).scalar_one_or_none()

    if existing is not None:
        return existing, False

    record = DataSource(
        provider=provider,
        dataset_name=dataset_name,
        source_url=source_url,
        downloaded_at=downloaded_at,
        retrieval_method=retrieval_method,
        license=license_name,
        source_crs=source_crs,
        target_crs=target_crs,
        dataset_version=dataset_version,
        file_checksum=file_checksum,
        geographic_coverage=geographic_coverage,
        temporal_coverage=temporal_coverage,
        validation_status=validation_status,
        record_count=record_count,
        metadata_json=metadata_json,
    )
    session.add(record)
    session.flush()
    return record, True

