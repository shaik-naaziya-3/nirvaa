from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("safety_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    gps_event_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("gps_events.id", ondelete="SET NULL"), nullable=True
    )
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(24), nullable=False)  # LOW, MODERATE, HIGH, CRITICAL
    rule_score: Mapped[float] = mapped_column(Float, nullable=False)
    ml_risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    ml_prediction: Mapped[str] = mapped_column(String(32), nullable=False)
    model_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    gps_reliability: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), default="unavailable", nullable=False)

    triggered_rules: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    feature_vector: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    feature_contributions: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    explainable_assessment: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("SafetySession", back_populates="risk_assessments")
