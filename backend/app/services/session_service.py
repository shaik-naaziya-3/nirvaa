from __future__ import annotations

import uuid
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.emergency_contact import EmergencyContact
from app.models.safety_session import SafetySession, SessionStateTransition
from app.schemas.session import (
    SafetySessionCreate,
    SafetySessionResponse,
    SessionTransitionRequest,
)
from app.services.privacy_access_service import (
    get_or_create_preferences,
    purge_locations,
    redact_coordinates,
    resolve_user_session_disclosure,
)
from app.services.state_machine import apply_session_action


def create_safety_session(
    db: Session, passenger_id: uuid.UUID, payload: SafetySessionCreate
) -> SafetySession:
    route = payload.planned_route
    if not route:
        # Generate linear 5-waypoint default planned route if caller didn't supply intermediate points
        steps = 5
        route = [
            [
                payload.origin_lat + (payload.destination_lat - payload.origin_lat) * (i / steps),
                payload.origin_lng + (payload.destination_lng - payload.origin_lng) * (i / steps),
            ]
            for i in range(steps + 1)
        ]

    session = SafetySession(
        passenger_id=passenger_id,
        title=payload.title.strip(),
        origin_label=payload.origin_label.strip(),
        destination_label=payload.destination_label.strip(),
        meetup_label=payload.meetup_label.strip() if payload.meetup_label else None,
        origin_lat=payload.origin_lat,
        origin_lng=payload.origin_lng,
        destination_lat=payload.destination_lat,
        destination_lng=payload.destination_lng,
        planned_route=route,
        expected_duration_minutes=payload.expected_duration_minutes,
        checkin_interval_minutes=payload.checkin_interval_minutes,
        journey_stage="TRAVEL",
        lifecycle_status="CREATED",
        confirmation_status="NONE",
        is_simulation_session=payload.is_simulation_session,
    )
    db.add(session)
    db.flush()

    initial_transition = SessionStateTransition(
        session_id=session.id,
        from_stage="TRAVEL",
        to_stage="TRAVEL",
        from_lifecycle_status="CREATED",
        to_lifecycle_status="CREATED",
        transition_type="LIFECYCLE",
        trigger_source="USER",
        reason="Safety session initialized",
        actor_user_id=passenger_id,
    )
    db.add(initial_transition)
    db.commit()
    db.refresh(session)
    return session


def list_user_sessions(db: Session, passenger_id: uuid.UUID) -> List[SafetySession]:
    return list(
        db.scalars(
            select(SafetySession)
            .where(SafetySession.passenger_id == passenger_id)
            .order_by(SafetySession.created_at.desc())
        ).all()
    )


def list_shared_sessions_for_contact(
    db: Session, contact_user_id: uuid.UUID
) -> List[Tuple[SafetySession, str]]:
    owner_ids = list(
        db.scalars(
            select(EmergencyContact.owner_id).where(
                EmergencyContact.contact_user_id == contact_user_id,
                EmergencyContact.invitation_status == "ACCEPTED",
            )
        ).all()
    )
    if not owner_ids:
        return []

    sessions = list(
        db.scalars(
            select(SafetySession)
            .where(SafetySession.passenger_id.in_(owner_ids))
            .order_by(SafetySession.created_at.desc())
        ).all()
    )
    result: List[Tuple[SafetySession, str]] = []
    for s in sessions:
        disclosure, _ = resolve_user_session_disclosure(
            db, s, contact_user_id, record_log=False
        )
        if disclosure != "NONE":
            result.append((s, disclosure))
    return result


def get_session_for_viewer(
    db: Session, session_id: uuid.UUID, viewer_user_id: uuid.UUID, record_log: bool = True
) -> Tuple[SafetySession, str]:
    session = db.get(SafetySession, session_id)
    if not session:
        raise NotFoundError("Safety session not found")
    disclosure, _ = resolve_user_session_disclosure(
        db, session, viewer_user_id, record_log=record_log
    )
    if disclosure == "NONE":
        raise AuthorizationError("Location and session sharing is disabled by the passenger")
    if record_log:
        db.commit()
    return session, disclosure


def serialize_session_with_disclosure(
    session: SafetySession, disclosure: str
) -> SafetySessionResponse:
    o_lat, o_lng = redact_coordinates(session.origin_lat, session.origin_lng, disclosure)
    d_lat, d_lng = redact_coordinates(
        session.destination_lat, session.destination_lng, disclosure
    )
    route = session.planned_route if disclosure == "EXACT" else []
    return SafetySessionResponse(
        id=session.id,
        passenger_id=session.passenger_id,
        title=session.title,
        origin_label=session.origin_label,
        destination_label=session.destination_label,
        meetup_label=session.meetup_label,
        origin_lat=o_lat,
        origin_lng=o_lng,
        destination_lat=d_lat,
        destination_lng=d_lng,
        planned_route=route,
        expected_duration_minutes=session.expected_duration_minutes,
        checkin_interval_minutes=session.checkin_interval_minutes,
        journey_stage=session.journey_stage,
        lifecycle_status=session.lifecycle_status,
        disclosure_state=session.disclosure_state,
        confirmation_status=session.confirmation_status,
        last_confirmed_at=session.last_confirmed_at,
        next_checkin_due_at=session.next_checkin_due_at,
        missed_checkins_count=session.missed_checkins_count,
        is_simulation_session=session.is_simulation_session,
        started_at=session.started_at,
        paused_at=session.paused_at,
        completed_at=session.completed_at,
        created_at=session.created_at,
        updated_at=session.updated_at,
        disclosure_applied=disclosure,
    )


def transition_session(
    db: Session,
    session_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    payload: SessionTransitionRequest,
) -> SafetySession:
    session = db.get(SafetySession, session_id)
    if not session:
        raise NotFoundError("Safety session not found")
    if session.passenger_id != actor_user_id:
        raise AuthorizationError("Only the passenger can manage session transitions")

    apply_session_action(
        db=db,
        session=session,
        action=payload.action,
        actor_user_id=actor_user_id,
        target_stage=payload.target_stage,
        reason=payload.reason,
        trigger_source="USER",
    )
    db.commit()
    db.refresh(session)

    if session.lifecycle_status == "COMPLETED":
        prefs = get_or_create_preferences(db, actor_user_id)
        if prefs.auto_purge_location_on_complete:
            purge_locations(db, actor_user_id, session_id=session.id)

    return session


def get_session_transitions(
    db: Session, session_id: uuid.UUID, viewer_user_id: uuid.UUID
) -> List[SessionStateTransition]:
    session, _ = get_session_for_viewer(db, session_id, viewer_user_id, record_log=False)
    return list(
        db.scalars(
            select(SessionStateTransition)
            .where(SessionStateTransition.session_id == session.id)
            .order_by(SessionStateTransition.created_at.asc())
        ).all()
    )
