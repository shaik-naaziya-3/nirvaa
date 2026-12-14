from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class NotificationEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    client_event_id: Optional[str]
    incident_id: Optional[uuid.UUID]
    session_id: Optional[uuid.UUID]
    recipient_user_id: Optional[uuid.UUID]
    recipient_label: str
    channel: str
    is_simulated: bool
    delivery_status: str
    retry_count: int
    title: str
    message: str
    payload: Dict[str, Any]
    original_timestamp: datetime
    sent_at: Optional[datetime]
    delivered_at: Optional[datetime]
    failed_reason: Optional[str]
    created_at: datetime


class NearbyAssistanceItem(BaseModel):
    id: str
    name: str
    category: str  # police, hospital, transit, assistance_point
    latitude: float
    longitude: float
    distance_m: float
    address: str
    data_source: str
    is_sample_data: bool
    verification_disclaimer: str


class NearbyAssistanceResponse(BaseModel):
    latitude: float
    longitude: float
    radius_m: int
    data_source: str
    disclaimer: str
    items: List[NearbyAssistanceItem]
