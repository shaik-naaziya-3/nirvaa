from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GpsEvent(Base):
    __tablename__ = "gps_events"
    __table_args__ = (
        UniqueConstraint("session_id", "client_event_id", name="uq_gps_session_client_event"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("safety_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    client_event_id: Mapped[str] = mapped_column(String(64), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    accuracy_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    speed_mps: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    heading_deg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    gps_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    connectivity_status: Mapped[str] = mapped_column(String(24), default="ONLINE", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source: Mapped[str] = mapped_column(String(24), default="SIMULATOR", nullable=False)

    route_deviation_m: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    stop_duration_s: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    signal_loss_duration_s: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("SafetySession", back_populates="gps_events")
