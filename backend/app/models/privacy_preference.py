from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PrivacyPreference(Base):
    __tablename__ = "privacy_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    share_with_trusted_contacts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Disclosure levels: NONE, STATUS_ONLY, APPROXIMATE, EXACT
    normal_disclosure_level: Mapped[str] = mapped_column(String(24), default="STATUS_ONLY", nullable=False)
    warning_disclosure_level: Mapped[str] = mapped_column(String(24), default="APPROXIMATE", nullable=False)
    emergency_disclosure_level: Mapped[str] = mapped_column(String(24), default="EXACT", nullable=False)
    completed_disclosure_level: Mapped[str] = mapped_column(String(24), default="NONE", nullable=False)

    allow_temporary_links: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    allow_ml_risk_assessment: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    location_retention_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    auto_purge_location_on_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user = relationship("User", back_populates="privacy_preference")
