from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


InvitationStatus = Literal["PENDING", "ACCEPTED", "REVOKED"]


class EmergencyContactCreate(BaseModel):
    contact_name: str = Field(min_length=2, max_length=120)
    contact_email: EmailStr
    contact_phone: Optional[str] = Field(default=None, max_length=32)
    relationship_label: str = Field(default="Trusted Contact", min_length=2, max_length=64)
    can_view_live_location: bool = True
    can_receive_sos: bool = True
    priority_order: int = Field(default=1, ge=1, le=10)


class EmergencyContactUpdate(BaseModel):
    contact_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    contact_phone: Optional[str] = Field(default=None, max_length=32)
    relationship_label: Optional[str] = Field(default=None, min_length=2, max_length=64)
    can_view_live_location: Optional[bool] = None
    can_receive_sos: Optional[bool] = None
    priority_order: Optional[int] = Field(default=None, ge=1, le=10)


class EmergencyContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    contact_user_id: Optional[uuid.UUID]
    contact_name: str
    contact_email: EmailStr
    contact_phone: Optional[str]
    relationship_label: str
    invitation_status: str
    can_view_live_location: bool
    can_receive_sos: bool
    priority_order: int
    invited_at: datetime
    responded_at: Optional[datetime]
    revoked_at: Optional[datetime]


class TrustedRelationshipResponse(BaseModel):
    contact_id: uuid.UUID
    owner_id: uuid.UUID
    owner_name: str
    owner_email: EmailStr
    relationship_label: str
    invitation_status: str
    can_view_live_location: bool
    can_receive_sos: bool
    invited_at: datetime
