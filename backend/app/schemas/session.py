from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


JourneyStage = Literal["TRAVEL", "ARRIVAL", "MEETUP", "RETURN", "COMPLETED"]
LifecycleStatus = Literal[
    "CREATED", "ACTIVE", "PAUSED", "WARNING", "EMERGENCY", "COMPLETED", "CANCELLED"
]
ConfirmationStatus = Literal["NONE", "PENDING", "CONFIRMED", "OVERDUE"]
SessionAction = Literal[
    "START",
    "PAUSE",
    "RESUME",
    "ADVANCE_STAGE",
    "CONFIRM_STAGE",
    "CHECKIN",
    "MARK_MISSED_CHECKIN",
    "COMPLETE",
    "CANCEL",
]


class SafetySessionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    origin_label: str = Field(min_length=2, max_length=160)
    destination_label: str = Field(min_length=2, max_length=160)
    meetup_label: Optional[str] = Field(default=None, max_length=160)
    origin_lat: float = Field(ge=-90.0, le=90.0)
    origin_lng: float = Field(ge=-180.0, le=180.0)
    destination_lat: float = Field(ge=-90.0, le=90.0)
    destination_lng: float = Field(ge=-180.0, le=180.0)
    planned_route: List[List[float]] = Field(default_factory=list)
    expected_duration_minutes: int = Field(default=30, ge=5, le=720)
    checkin_interval_minutes: int = Field(default=10, ge=1, le=120)
    is_simulation_session: bool = True

    @field_validator("planned_route")
    @classmethod
    def validate_route(cls, v: List[List[float]]) -> List[List[float]]:
        for pt in v:
            if len(pt) != 2:
                raise ValueError("Each planned_route waypoint must be [lat, lng]")
            lat, lng = pt
            if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
                raise ValueError("Route waypoint coordinates out of range")
        return v


class SessionTransitionRequest(BaseModel):
    action: SessionAction
    target_stage: Optional[JourneyStage] = None
    reason: Optional[str] = Field(default=None, max_length=300)


class SessionTransitionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    from_stage: str
    to_stage: str
    from_lifecycle_status: str
    to_lifecycle_status: str
    transition_type: str
    trigger_source: str
    reason: Optional[str]
    actor_user_id: Optional[uuid.UUID]
    created_at: datetime


class SafetySessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    passenger_id: uuid.UUID
    title: str
    origin_label: str
    destination_label: str
    meetup_label: Optional[str]
    origin_lat: Optional[float]
    origin_lng: Optional[float]
    destination_lat: Optional[float]
    destination_lng: Optional[float]
    planned_route: List[List[float]]
    expected_duration_minutes: int
    checkin_interval_minutes: int
    journey_stage: str
    lifecycle_status: str
    disclosure_state: str
    confirmation_status: str
    last_confirmed_at: Optional[datetime]
    next_checkin_due_at: Optional[datetime]
    missed_checkins_count: int
    is_simulation_session: bool
    started_at: Optional[datetime]
    paused_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    disclosure_applied: Optional[str] = None
