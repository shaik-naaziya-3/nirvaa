from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.contact import (
    EmergencyContactCreate,
    EmergencyContactResponse,
    EmergencyContactUpdate,
    TrustedRelationshipResponse,
)
from app.services.contact_service import (
    accept_invitation,
    create_contact_invitation,
    list_invitations_for_user,
    list_owner_contacts,
    revoke_contact,
    update_owner_contact,
)

router = APIRouter(prefix="/contacts", tags=["Trusted Contacts"])


@router.get("", response_model=List[EmergencyContactResponse])
def get_my_contacts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[EmergencyContactResponse]:
    return [EmergencyContactResponse.model_validate(c) for c in list_owner_contacts(db, current_user.id)]


@router.post("", response_model=EmergencyContactResponse, status_code=status.HTTP_201_CREATED)
def invite_contact(
    payload: EmergencyContactCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmergencyContactResponse:
    contact = create_contact_invitation(db, current_user, payload)
    return EmergencyContactResponse.model_validate(contact)


@router.patch("/{contact_id}", response_model=EmergencyContactResponse)
def update_contact(
    contact_id: uuid.UUID,
    payload: EmergencyContactUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmergencyContactResponse:
    contact = update_owner_contact(db, current_user.id, contact_id, payload)
    return EmergencyContactResponse.model_validate(contact)


@router.delete("/{contact_id}", response_model=EmergencyContactResponse)
def revoke(
    contact_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmergencyContactResponse:
    contact = revoke_contact(db, current_user.id, contact_id)
    return EmergencyContactResponse.model_validate(contact)


@router.get("/invitations", response_model=List[TrustedRelationshipResponse])
def get_received_invitations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[TrustedRelationshipResponse]:
    return list_invitations_for_user(db, current_user)


@router.post("/{contact_id}/accept", response_model=EmergencyContactResponse)
def accept(
    contact_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmergencyContactResponse:
    contact = accept_invitation(db, current_user, contact_id)
    return EmergencyContactResponse.model_validate(contact)
