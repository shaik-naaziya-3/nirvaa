from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SafetySession(Base):
    __tablename__ = "safety_sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    passenger_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    origin_label: Mapped[str] = mapped_column(String(160), nullable=False)
    destination_label: Mapped[str] = mapped_column(String(160), nullable=False)
    meetup_label: Mapped[str | None] = mapped_column(String(160), nullable=True)

    origin_lat: Mapped[float] = mapped_column(Float, nullable=False)
    origin_lng: Mapped[float] = mapped_column(Float, nullable=False)
    destination_lat: Mapped[float] = mapped_column(Float, nullable=False)
    destination_lng: Mapped[float] = mapped_column(Float, nullable=False)
    planned_route: Mapped[List[List[float]]] = mapped_column(JSON, default=list, nullable=False)

    expected_duration_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    checkin_interval_minutes: Mapped[int] = mapped_column(Integer, default=10, nullable=False)

    # Separated Journey Stage vs Lifecycle Status
    # Journey stages: TRAVEL -> ARRIVAL -> MEETUP -> RETURN -> COMPLETED
    journey_stage: Mapped[str] = mapped_column(String(24), default="TRAVEL", nullable=False)
    # Lifecycle status: CREATED, ACTIVE, PAUSED, WARNING, EMERGENCY, COMPLETED, CANCELLED
    lifecycle_status: Mapped[str] = mapped_column(String(24), default="CREATED", nullable=False)
    # Confirmation status: NONE, PENDING, CONFIRMED, OVERDUE
    confirmation_status: Mapped[str] = mapped_column(String(24), default="NONE", nullable=False)

    last_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_checkin_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    missed_checkins_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_simulation_session: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    passenger = relationship("User", back_populates="safety_sessions")
    transitions = relationship(
        "SessionStateTransition",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="SessionStateTransition.created_at",
    )
    gps_events = relationship(
        "GpsEvent",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="GpsEvent.recorded_at",
    )
    risk_assessments = relationship(
        "RiskAssessment",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="RiskAssessment.created_at",
    )
    incidents = relationship(
        "IncidentEvent",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    temporary_tokens = relationship(
        "TemporaryAccessToken",
        back_populates="session",
        cascade="all, delete-orphan",
    )

    @property
    def disclosure_state(self) -> str:
        if self.lifecycle_status == "EMERGENCY":
            return "EMERGENCY"
        if self.lifecycle_status == "WARNING":
            return "WARNING"
        if self.lifecycle_status in {"COMPLETED", "CANCELLED"} or self.journey_stage == "COMPLETED":
            return "COMPLETED"
        return "NORMAL"


class SessionStateTransition(Base):
    __tablename__ = "session_state_transitions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("safety_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    from_stage: Mapped[str] = mapped_column(String(24), nullable=False)
    to_stage: Mapped[str] = mapped_column(String(24), nullable=False)
    from_lifecycle_status: Mapped[str] = mapped_column(String(24), nullable=False)
    to_lifecycle_status: Mapped[str] = mapped_column(String(24), nullable=False)
    transition_type: Mapped[str] = mapped_column(String(32), nullable=False)
    trigger_source: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("SafetySession", back_populates="transitions")
