from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


TriggerType = Literal["MANUAL_SOS", "DISCREET_DISTRESS", "MISSED_CHECKIN_ESCALATION"]
IncidentStatus = Literal["ACTIVE", "ACKNOWLEDGED", "RESOLVED", "FALSE_ALARM"]


class EmergencyTriggerRequest(BaseModel):
    session_id: Optional[uuid.UUID] = None
    client_event_id: Optional[str] = Field(default=None, min_length=4, max_length=64)
    trigger_type: TriggerType = "MANUAL_SOS"
    is_discreet: bool = False
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    is_simulated_location: bool = True
    notes: Optional[str] = Field(default=None, max_length=500)
    recorded_at: Optional[datetime] = None


class IncidentResolveRequest(BaseModel):
    status: Literal["RESOLVED", "FALSE_ALARM"] = "RESOLVED"
    resolution_notes: Optional[str] = Field(default=None, max_length=500)


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: Optional[uuid.UUID]
    passenger_id: uuid.UUID
    client_event_id: Optional[str]
    trigger_type: str
    is_discreet: bool
    ml_independent: bool
    status: str
    triggered_lat: Optional[float]
    triggered_lng: Optional[float]
    is_simulated_location: bool
    notes: Optional[str]
    triggered_at: datetime
    acknowledged_by_id: Optional[uuid.UUID]
    acknowledged_at: Optional[datetime]
    resolved_by_id: Optional[uuid.UUID]
    resolved_at: Optional[datetime]
    resolution_notes: Optional[str]
    disclosure_applied: Optional[str] = None
