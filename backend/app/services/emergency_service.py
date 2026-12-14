from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.emergency_contact import EmergencyContact
from app.models.gps_event import GpsEvent
from app.models.incident_event import IncidentEvent
from app.models.safety_session import SafetySession
from app.models.user import User
from app.schemas.emergency import (
    EmergencyTriggerRequest,
    IncidentResolveRequest,
    IncidentResponse,
)
from app.services.notification_service import dispatch_emergency_notifications
from app.services.privacy_access_service import (
    redact_coordinates,
    resolve_user_session_disclosure,
)
from app.services.state_machine import activate_emergency_path, resolve_emergency_path


def trigger_emergency(
    db: Session,
    passenger: User,
    payload: EmergencyTriggerRequest,
    ws_delivered_user_ids: Optional[set[uuid.UUID]] = None,
) -> tuple[IncidentEvent, Optional[SafetySession], bool]:
    """
    Trigger Manual SOS or Discreet Distress.
    COMPLETELY INDEPENDENT of ML risk engine — always succeeds even if ML model is missing or errors.
    """
    if payload.client_event_id:
        existing = db.scalar(
            select(IncidentEvent).where(
                IncidentEvent.client_event_id == payload.client_event_id
            )
        )
        if existing:
            session = db.get(SafetySession, existing.session_id) if existing.session_id else None
            return existing, session, True

    session: Optional[SafetySession] = None
    if payload.session_id is not None:
        session = db.get(SafetySession, payload.session_id)
        if not session:
            raise NotFoundError("Safety session not found")
        if session.passenger_id != passenger.id:
            raise AuthorizationError("Cannot trigger emergency for another user's session")

    lat = payload.latitude
    lng = payload.longitude
    is_sim = payload.is_simulated_location
    if (lat is None or lng is None) and session is not None:
        latest_gps = db.scalar(
            select(GpsEvent)
            .where(GpsEvent.session_id == session.id, GpsEvent.gps_available.is_(True))
            .order_by(GpsEvent.recorded_at.desc())
        )
        if latest_gps:
            lat = latest_gps.latitude
            lng = latest_gps.longitude
            is_sim = latest_gps.is_simulated

    is_discreet = payload.is_discreet or payload.trigger_type == "DISCREET_DISTRESS"
    triggered_at = payload.recorded_at or datetime.now(timezone.utc)

    if session is not None and session.lifecycle_status not in {"COMPLETED", "CANCELLED"}:
        activate_emergency_path(
            db=db,
            session=session,
            actor_user_id=passenger.id,
            trigger_source=payload.trigger_type,
            reason=payload.notes or f"{payload.trigger_type} activated by passenger",
        )

    incident = IncidentEvent(
        session_id=session.id if session else None,
        passenger_id=passenger.id,
        client_event_id=payload.client_event_id,
        trigger_type=payload.trigger_type,
        is_discreet=is_discreet,
        ml_independent=True,
        status="ACTIVE",
        triggered_lat=lat,
        triggered_lng=lng,
        is_simulated_location=is_sim,
        notes=payload.notes,
        triggered_at=triggered_at,
    )
    db.add(incident)
    db.flush()

    dispatch_emergency_notifications(
        db=db,
        passenger=passenger,
        incident=incident,
        session=session,
        ws_delivered_user_ids=ws_delivered_user_ids,
    )
    db.commit()
    db.refresh(incident)
    if session:
        db.refresh(session)
    return incident, session, False


def acknowledge_incident(
    db: Session, incident_id: uuid.UUID, actor: User
) -> IncidentEvent:
    incident = db.get(IncidentEvent, incident_id)
    if not incident:
        raise NotFoundError("Incident not found")
    _assert_incident_access(db, incident, actor.id, require_sos_permission=True)
    if incident.status == "ACTIVE":
        incident.status = "ACKNOWLEDGED"
        incident.acknowledged_by_id = actor.id
        incident.acknowledged_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(incident)
    return incident


def resolve_incident(
    db: Session,
    incident_id: uuid.UUID,
    actor: User,
    payload: IncidentResolveRequest,
) -> IncidentEvent:
    incident = db.get(IncidentEvent, incident_id)
    if not incident:
        raise NotFoundError("Incident not found")
    if incident.passenger_id != actor.id:
        # Allow accepted SOS contact only if passenger isn't resolving; or restrict resolution to passenger & trusted SOS contacts
        _assert_incident_access(db, incident, actor.id, require_sos_permission=True)

    incident.status = payload.status
    incident.resolved_by_id = actor.id
    incident.resolved_at = datetime.now(timezone.utc)
    incident.resolution_notes = payload.resolution_notes

    if incident.session_id:
        session = db.get(SafetySession, incident.session_id)
        if session and session.lifecycle_status == "EMERGENCY":
            # Only exit EMERGENCY if no other ACTIVE/ACKNOWLEDGED incidents remain for this session
            other_open = db.scalar(
                select(IncidentEvent).where(
                    IncidentEvent.session_id == session.id,
                    IncidentEvent.id != incident.id,
                    IncidentEvent.status.in_(["ACTIVE", "ACKNOWLEDGED"]),
                )
            )
            if not other_open:
                resolve_emergency_path(
                    db=db,
                    session=session,
                    actor_user_id=actor.id,
                    reason=payload.resolution_notes or f"Incident marked {payload.status}",
                )

    db.commit()
    db.refresh(incident)
    return incident


def list_incidents_for_user(db: Session, viewer: User) -> List[IncidentResponse]:
    # Incidents owned by viewer + incidents of passengers who accepted viewer as SOS trusted contact
    owner_ids = list(
        db.scalars(
            select(EmergencyContact.owner_id).where(
                EmergencyContact.contact_user_id == viewer.id,
                EmergencyContact.invitation_status == "ACCEPTED",
                EmergencyContact.can_receive_sos.is_(True),
            )
        ).all()
    )
    allowed_passengers = {viewer.id, *owner_ids}

    incidents = list(
        db.scalars(
            select(IncidentEvent)
            .where(IncidentEvent.passenger_id.in_(allowed_passengers))
            .order_by(IncidentEvent.triggered_at.desc())
        ).all()
    )

    out: List[IncidentResponse] = []
    for inc in incidents:
        out.append(serialize_incident_for_viewer(db, inc, viewer.id))
    return out


def serialize_incident_for_viewer(
    db: Session, incident: IncidentEvent, viewer_id: uuid.UUID
) -> IncidentResponse:
    disclosure = "EXACT"
    if viewer_id != incident.passenger_id:
        if incident.session_id:
            session = db.get(SafetySession, incident.session_id)
            if session:
                try:
                    disclosure, _ = resolve_user_session_disclosure(
                        db, session, viewer_id, record_log=False
                    )
                except AuthorizationError:
                    disclosure = "NONE"
        else:
            # Standalone SOS without session: active/acknowledged shares exact; resolved hides
            disclosure = "EXACT" if incident.status in {"ACTIVE", "ACKNOWLEDGED"} else "STATUS_ONLY"

    lat, lng = redact_coordinates(incident.triggered_lat, incident.triggered_lng, disclosure)
    dto = IncidentResponse.model_validate(incident)
    dto.triggered_lat = lat
    dto.triggered_lng = lng
    dto.disclosure_applied = disclosure
    return dto


def _assert_incident_access(
    db: Session,
    incident: IncidentEvent,
    actor_id: uuid.UUID,
    require_sos_permission: bool = False,
) -> None:
    if actor_id == incident.passenger_id:
        return
    stmt = select(EmergencyContact).where(
        EmergencyContact.owner_id == incident.passenger_id,
        EmergencyContact.contact_user_id == actor_id,
        EmergencyContact.invitation_status == "ACCEPTED",
    )
    if require_sos_permission:
        stmt = stmt.where(EmergencyContact.can_receive_sos.is_(True))
    contact = db.scalar(stmt)
    if not contact:
        raise AuthorizationError("Not authorized to access or act on this emergency incident")
