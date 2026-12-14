from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


NormalDisclosure = Literal["NONE", "STATUS_ONLY", "APPROXIMATE", "EXACT"]
WarningDisclosure = Literal["STATUS_ONLY", "APPROXIMATE", "EXACT"]
EmergencyDisclosure = Literal["APPROXIMATE", "EXACT"]
CompletedDisclosure = Literal["NONE", "STATUS_ONLY"]
TokenMaxDisclosure = Literal["STATUS_ONLY", "APPROXIMATE", "EXACT", "POLICY_BASED"]


class PrivacyPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: uuid.UUID
    share_with_trusted_contacts: bool
    normal_disclosure_level: str
    warning_disclosure_level: str
    emergency_disclosure_level: str
    completed_disclosure_level: str
    allow_temporary_links: bool
    allow_ml_risk_assessment: bool
    location_retention_hours: int
    auto_purge_location_on_complete: bool
    updated_at: datetime


class PrivacyPreferenceUpdate(BaseModel):
    share_with_trusted_contacts: Optional[bool] = None
    normal_disclosure_level: Optional[NormalDisclosure] = None
    warning_disclosure_level: Optional[WarningDisclosure] = None
    emergency_disclosure_level: Optional[EmergencyDisclosure] = None
    completed_disclosure_level: Optional[CompletedDisclosure] = None
    allow_temporary_links: Optional[bool] = None
    allow_ml_risk_assessment: Optional[bool] = None
    location_retention_hours: Optional[int] = Field(default=None, ge=1, le=720)
    auto_purge_location_on_complete: Optional[bool] = None


class TemporaryAccessTokenCreate(BaseModel):
    session_id: uuid.UUID
    label: str = Field(default="Temporary Safety Link", min_length=2, max_length=120)
    expires_in_minutes: int = Field(default=60, ge=5, le=1440)
    max_disclosure_level: TokenMaxDisclosure = "POLICY_BASED"


class TemporaryAccessTokenCreatedResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    label: str
    max_disclosure_level: str
    expires_at: datetime
    share_token: str  # Returned ONLY at creation time
    share_path: str
    created_at: datetime


class TemporaryAccessTokenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    label: str
    max_disclosure_level: str
    expires_at: datetime
    revoked_at: Optional[datetime]
    view_count: int
    last_accessed_at: Optional[datetime]
    created_at: datetime


class AccessLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    passenger_id: uuid.UUID
    viewer_user_id: Optional[uuid.UUID]
    temp_token_id: Optional[uuid.UUID]
    access_channel: str
    disclosure_state: str
    disclosure_applied: str
    decision_reason: str
    created_at: datetime


class PurgeLocationResponse(BaseModel):
    session_id: Optional[uuid.UUID] = None
    deleted_gps_events: int
    message: str
