from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import client_ip_from_request, rate_limiter
from app.db.session import get_db
from app.models.emergency_contact import EmergencyContact
from app.models.user import User
from app.realtime.ws_manager import ws_manager
from app.schemas.emergency import (
    EmergencyTriggerRequest,
    IncidentResolveRequest,
    IncidentResponse,
)
from app.schemas.notification import NotificationEventResponse
from app.services.emergency_service import (
    acknowledge_incident,
    list_incidents_for_user,
    resolve_incident,
    serialize_incident_for_viewer,
    trigger_emergency,
)
from app.services.notification_service import (
    list_notifications_for_user,
    mark_pending_notifications_delivered,
)

router = APIRouter(tags=["Emergency & Notifications"])


@router.post("/emergencies/sos", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def activate_sos(
    payload: EmergencyTriggerRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    settings = get_settings()
    rate_limiter.check(
        f"sos:{current_user.id}:{client_ip_from_request(request)}",
        settings.RATE_LIMIT_SOS_REQUESTS,
        settings.RATE_LIMIT_SOS_WINDOW_SECONDS,
    )

    connected_users = await ws_manager.connected_user_ids()
    incident, session, is_dup = trigger_emergency(
        db=db,
        passenger=current_user,
        payload=payload,
        ws_delivered_user_ids=connected_users,
    )

    if not is_dup:
        inc_dto = serialize_incident_for_viewer(db, incident, current_user.id)
        if session is not None:
            await ws_manager.broadcast_session_event(
                db,
                session,
                "emergency.triggered",
                inc_dto.model_dump(mode="json"),
            )
        # Also notify accepted SOS trusted contacts on their personal notification channel
        contacts = db.scalars(
            select(EmergencyContact).where(
                EmergencyContact.owner_id == current_user.id,
                EmergencyContact.invitation_status == "ACCEPTED",
                EmergencyContact.can_receive_sos.is_(True),
            )
        ).all()
        for c in contacts:
            if c.contact_user_id:
                contact_inc = serialize_incident_for_viewer(db, incident, c.contact_user_id)
                await ws_manager.send_to_user(
                    c.contact_user_id,
                    "emergency.triggered",
                    contact_inc.model_dump(mode="json"),
                )

    return serialize_incident_for_viewer(db, incident, current_user.id)


@router.get("/emergencies", response_model=List[IncidentResponse])
def list_incidents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[IncidentResponse]:
    return list_incidents_for_user(db, current_user)


@router.post("/emergencies/{incident_id}/acknowledge", response_model=IncidentResponse)
async def ack_incident(
    incident_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    incident = acknowledge_incident(db, incident_id, current_user)
    dto = serialize_incident_for_viewer(db, incident, current_user.id)
    await ws_manager.send_to_user(
        incident.passenger_id,
        "emergency.acknowledged",
        dto.model_dump(mode="json"),
    )
    return dto


@router.post("/emergencies/{incident_id}/resolve", response_model=IncidentResponse)
async def resolve(
    incident_id: uuid.UUID,
    payload: IncidentResolveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    incident = resolve_incident(db, incident_id, current_user, payload)
    dto = serialize_incident_for_viewer(db, incident, current_user.id)
    await ws_manager.send_to_user(
        incident.passenger_id,
        "emergency.resolved",
        dto.model_dump(mode="json"),
    )
    return dto


@router.get("/notifications", response_model=List[NotificationEventResponse])
def get_my_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[NotificationEventResponse]:
    rows = list_notifications_for_user(db, current_user.id)
    return [NotificationEventResponse.model_validate(n) for n in rows]


@router.post("/notifications/mark-delivered")
def mark_delivered(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    updated = mark_pending_notifications_delivered(db, current_user.id)
    return {"marked_delivered": updated}
