from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError
from app.models.emergency_contact import EmergencyContact
from app.models.user import User
from app.schemas.contact import (
    EmergencyContactCreate,
    EmergencyContactUpdate,
    TrustedRelationshipResponse,
)


def list_owner_contacts(db: Session, owner_id: uuid.UUID) -> List[EmergencyContact]:
    return list(
        db.scalars(
            select(EmergencyContact)
            .where(EmergencyContact.owner_id == owner_id)
            .order_by(EmergencyContact.priority_order, EmergencyContact.invited_at)
        ).all()
    )


def create_contact_invitation(
    db: Session, owner: User, payload: EmergencyContactCreate
) -> EmergencyContact:
    email_norm = payload.contact_email.lower().strip()
    if email_norm == owner.email.lower():
        raise ConflictError("You cannot add yourself as a trusted contact")

    existing = db.scalar(
        select(EmergencyContact).where(
            EmergencyContact.owner_id == owner.id,
            EmergencyContact.contact_email == email_norm,
            EmergencyContact.invitation_status != "REVOKED",
        )
    )
    if existing:
        raise ConflictError("This contact already has an active or pending invitation")

    target_user = db.scalar(select(User).where(User.email == email_norm))
    contact = EmergencyContact(
        owner_id=owner.id,
        contact_user_id=target_user.id if target_user else None,
        contact_name=payload.contact_name.strip(),
        contact_email=email_norm,
        contact_phone=payload.contact_phone.strip() if payload.contact_phone else None,
        relationship_label=payload.relationship_label.strip(),
        invitation_status="PENDING",
        can_view_live_location=payload.can_view_live_location,
        can_receive_sos=payload.can_receive_sos,
        priority_order=payload.priority_order,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


def update_owner_contact(
    db: Session, owner_id: uuid.UUID, contact_id: uuid.UUID, payload: EmergencyContactUpdate
) -> EmergencyContact:
    contact = db.get(EmergencyContact, contact_id)
    if not contact:
        raise NotFoundError("Emergency contact not found")
    if contact.owner_id != owner_id:
        raise AuthorizationError("Only the contact owner can modify this contact")

    if payload.contact_name is not None:
        contact.contact_name = payload.contact_name.strip()
    if payload.contact_phone is not None:
        contact.contact_phone = payload.contact_phone.strip() or None
    if payload.relationship_label is not None:
        contact.relationship_label = payload.relationship_label.strip()
    if payload.can_view_live_location is not None:
        contact.can_view_live_location = payload.can_view_live_location
    if payload.can_receive_sos is not None:
        contact.can_receive_sos = payload.can_receive_sos
    if payload.priority_order is not None:
        contact.priority_order = payload.priority_order

    db.commit()
    db.refresh(contact)
    return contact


def revoke_contact(db: Session, owner_id: uuid.UUID, contact_id: uuid.UUID) -> EmergencyContact:
    contact = db.get(EmergencyContact, contact_id)
    if not contact:
        raise NotFoundError("Emergency contact not found")
    if contact.owner_id != owner_id and contact.contact_user_id != owner_id:
        raise AuthorizationError("Not authorized to revoke this relationship")

    contact.invitation_status = "REVOKED"
    contact.revoked_at = datetime.now(timezone.utc)
    contact.can_view_live_location = False
    db.commit()
    db.refresh(contact)
    return contact


def list_invitations_for_user(
    db: Session, user: User
) -> List[TrustedRelationshipResponse]:
    email_norm = user.email.lower().strip()
    contacts = db.scalars(
        select(EmergencyContact).where(
            (EmergencyContact.contact_user_id == user.id)
            | (EmergencyContact.contact_email == email_norm)
        )
    ).all()

    results: List[TrustedRelationshipResponse] = []
    for c in contacts:
        if c.contact_user_id is None:
            c.contact_user_id = user.id
        owner = db.get(User, c.owner_id)
        if not owner:
            continue
        results.append(
            TrustedRelationshipResponse(
                contact_id=c.id,
                owner_id=owner.id,
                owner_name=owner.full_name,
                owner_email=owner.email,
                relationship_label=c.relationship_label,
                invitation_status=c.invitation_status,
                can_view_live_location=c.can_view_live_location,
                can_receive_sos=c.can_receive_sos,
                invited_at=c.invited_at,
            )
        )
    db.commit()
    return results


def accept_invitation(db: Session, user: User, contact_id: uuid.UUID) -> EmergencyContact:
    contact = db.get(EmergencyContact, contact_id)
    if not contact:
        raise NotFoundError("Invitation not found")
    email_norm = user.email.lower().strip()
    if contact.contact_user_id != user.id and contact.contact_email != email_norm:
        raise AuthorizationError("This invitation is not addressed to your account")
    if contact.invitation_status == "REVOKED":
        raise ConflictError("This invitation has been revoked")

    contact.contact_user_id = user.id
    contact.invitation_status = "ACCEPTED"
    contact.responded_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(contact)
    return contact
