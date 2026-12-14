from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AccessLog(Base):
    __tablename__ = "access_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("safety_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    passenger_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    viewer_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    temp_token_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    access_channel: Mapped[str] = mapped_column(String(32), nullable=False)
    disclosure_state: Mapped[str] = mapped_column(String(24), nullable=False)
    disclosure_applied: Mapped[str] = mapped_column(String(24), nullable=False)
    decision_reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
