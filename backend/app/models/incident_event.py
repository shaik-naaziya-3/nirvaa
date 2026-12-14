from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IncidentEvent(Base):
    __tablename__ = "incident_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("safety_sessions.id", ondelete="SET NULL"), index=True, nullable=True
    )
    passenger_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    client_event_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    trigger_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # MANUAL_SOS, DISCREET_DISTRESS, MISSED_CHECKIN_ESCALATION
    is_discreet: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ml_independent: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), default="ACTIVE", nullable=False
    )  # ACTIVE, ACKNOWLEDGED, RESOLVED, FALSE_ALARM

    triggered_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    triggered_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_simulated_location: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    acknowledged_by_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    session = relationship("SafetySession", back_populates="incidents")
