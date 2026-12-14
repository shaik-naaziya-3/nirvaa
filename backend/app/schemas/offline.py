from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


OfflineEventType = Literal["GPS_EVENT", "STAGE_CONFIRMATION", "CHECKIN", "SOS"]


class OfflineEventItem(BaseModel):
    client_event_id: str = Field(min_length=4, max_length=64)
    session_id: Optional[uuid.UUID] = None
    event_type: OfflineEventType
    original_timestamp: datetime
    payload: Dict[str, Any]


class OfflineSyncRequest(BaseModel):
    events: List[OfflineEventItem] = Field(min_length=1, max_length=100)


class OfflineSyncItemResult(BaseModel):
    client_event_id: str
    event_type: str
    status: Literal["DELIVERED", "DUPLICATE_IGNORED", "FAILED"]
    detail: str
    original_timestamp: datetime


class OfflineSyncResponse(BaseModel):
    delivered_count: int
    duplicate_count: int
    failed_count: int
    results: List[OfflineSyncItemResult]
