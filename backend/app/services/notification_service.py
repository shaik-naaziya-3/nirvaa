from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.emergency_contact import EmergencyContact
from app.models.incident_event import IncidentEvent
from app.models.notification_event import NotificationEvent
from app.models.safety_session import SafetySession
from app.models.user import User


def dispatch_emergency_notifications(
    db: Session,
    passenger: User,
    incident: IncidentEvent,
    session: Optional[SafetySession],
    ws_delivered_user_ids: Optional[set[uuid.UUID]] = None,
) -> List[NotificationEvent]:
    """
    Create notification records for accepted SOS-enabled trusted contacts.
    - WebSocket / In-App deliveries are only marked DELIVERED if an active recipient
      connection received them; otherwise they remain QUEUED/SENT for offline pickup.
    - External SMS/Email channels are explicitly marked is_simulated=True and never
      claim real carrier delivery or police dispatch.
    """
    ws_delivered = ws_delivered_user_ids or set()
    contacts = list(
        db.scalars(
            select(EmergencyContact).where(
                EmergencyContact.owner_id == passenger.id,
                EmergencyContact.invitation_status == "ACCEPTED",
                EmergencyContact.can_receive_sos.is_(True),
            )
        ).all()
    )

    now = datetime.now(timezone.utc)
    created: List[NotificationEvent] = []
    kind_label = "Discreet Distress Signal" if incident.is_discreet else "Emergency SOS Alert"

    for c in contacts:
        # 1. In-app / WebSocket notification record
        delivered_live = bool(c.contact_user_id and c.contact_user_id in ws_delivered)
        in_app = NotificationEvent(
            incident_id=incident.id,
            session_id=session.id if session else None,
            recipient_user_id=c.contact_user_id,
            recipient_label=f"{c.contact_name} ({c.contact_email})",
            channel="WEBSOCKET" if delivered_live else "IN_APP",
            is_simulated=False,
            delivery_status="DELIVERED" if delivered_live else "QUEUED",
            title=f"NIRVAA {kind_label}: {passenger.full_name}",
            message=(
                f"{passenger.full_name} triggered a {kind_label}. "
                "Open the NIRVAA Trusted Contact Dashboard to view authorized status and acknowledge."
            ),
            payload={
                "incident_id": str(incident.id),
                "session_id": str(session.id) if session else None,
                "trigger_type": incident.trigger_type,
                "is_discreet": incident.is_discreet,
                "is_simulated_location": incident.is_simulated_location,
            },
            original_timestamp=incident.triggered_at,
            sent_at=now if delivered_live else None,
            delivered_at=now if delivered_live else None,
        )
        db.add(in_app)
        created.append(in_app)

        # 2. Explicitly labeled simulated SMS notification (no fake real-world SMS claim)
        sim_sms = NotificationEvent(
            incident_id=incident.id,
            session_id=session.id if session else None,
            recipient_user_id=c.contact_user_id,
            recipient_label=f"{c.contact_name} ({c.contact_phone or c.contact_email})",
            channel="SIMULATED_SMS",
            is_simulated=True,
            delivery_status="SENT",
            title=f"[SIMULATED SMS] {kind_label}",
            message=(
                f"[SIMULATED NOTIFICATION — NO EXTERNAL CARRIER CONNECTED] "
                f"{passenger.full_name} activated {kind_label}."
            ),
            payload={
                "simulated_notice": "No external SMS gateway or emergency service API is connected.",
                "incident_id": str(incident.id),
            },
            original_timestamp=incident.triggered_at,
            sent_at=now,
            delivered_at=None,
        )
        db.add(sim_sms)
        created.append(sim_sms)

    if not contacts:
        # Still record an internal audit event noting no accepted SOS contacts exist
        audit_note = NotificationEvent(
            incident_id=incident.id,
            session_id=session.id if session else None,
            recipient_user_id=passenger.id,
            recipient_label="System Audit (No Accepted SOS Contacts)",
            channel="IN_APP",
            is_simulated=True,
            delivery_status="FAILED",
            title="No Accepted Trusted Contacts for SOS",
            message=(
                "Emergency incident recorded, but no accepted trusted contacts with SOS permission were configured."
            ),
            payload={"incident_id": str(incident.id)},
            original_timestamp=incident.triggered_at,
            failed_reason="No accepted trusted contacts configured",
        )
        db.add(audit_note)
        created.append(audit_note)

    db.flush()
    return created


def list_notifications_for_user(
    db: Session, user_id: uuid.UUID, limit: int = 50
) -> List[NotificationEvent]:
    return list(
        db.scalars(
            select(NotificationEvent)
            .where(NotificationEvent.recipient_user_id == user_id)
            .order_by(NotificationEvent.created_at.desc())
            .limit(limit)
        ).all()
    )


def mark_pending_notifications_delivered(
    db: Session, user_id: uuid.UUID
) -> int:
    pending = list(
        db.scalars(
            select(NotificationEvent).where(
                NotificationEvent.recipient_user_id == user_id,
                NotificationEvent.delivery_status == "QUEUED",
            )
        ).all()
    )
    now = datetime.now(timezone.utc)
    for n in pending:
        n.delivery_status = "DELIVERED"
        n.sent_at = n.sent_at or now
        n.delivered_at = now
    db.commit()
    return len(pending)
