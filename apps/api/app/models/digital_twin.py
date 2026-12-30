"""SQLAlchemy models for digital twin terrain scenarios and hydraulic simulation audit runs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DigitalTwinSimulationRun(Base):
    """Audit record for terrain susceptibility or hydraulic boundary evaluations."""

    __tablename__ = "digital_twin_simulation_runs"
    __table_args__ = (
        Index("ix_digital_twin_sim_runs_event_created", "flood_event_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flood_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("flood_events.id", ondelete="SET NULL"),
        nullable=True,
    )
    scenario_name: Mapped[str] = mapped_column(String(120), nullable=False)
    simulation_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    engine_name: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(48), nullable=False)
    parameters_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    limitations_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

