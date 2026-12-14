from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError
from app.core.security import generate_temporary_share_token, hash_share_token
from app.models.access_log import AccessLog
from app.models.emergency_contact import EmergencyContact
from app.models.gps_event import GpsEvent
from app.models.privacy_preference import PrivacyPreference
from app.models.safety_session import SafetySession
from app.models.temporary_access_token import TemporaryAccessToken
from app.schemas.privacy import (
    PrivacyPreferenceUpdate,
    TemporaryAccessTokenCreate,
    TemporaryAccessTokenCreatedResponse,
)

DISCLOSURE_RANK = {
    "DENIED": 0,
    "NONE": 1,
    "STATUS_ONLY": 2,
    "APPROXIMATE": 3,
    "EXACT": 4,
}


def get_or_create_preferences(db: Session, user_id: uuid.UUID) -> PrivacyPreference:
    prefs = db.get(PrivacyPreference, user_id)
    if not prefs:
        prefs = PrivacyPreference(user_id=user_id)
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    return prefs


def update_preferences(
    db: Session, user_id: uuid.UUID, payload: PrivacyPreferenceUpdate
) -> PrivacyPreference:
    prefs = get_or_create_preferences(db, user_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(prefs, field, value)
    db.commit()
    db.refresh(prefs)
    return prefs


def create_temporary_token(
    db: Session, passenger_id: uuid.UUID, payload: TemporaryAccessTokenCreate
) -> TemporaryAccessTokenCreatedResponse:
    session = db.get(SafetySession, payload.session_id)
    if not session:
        raise NotFoundError("Safety session not found")
    if session.passenger_id != passenger_id:
        raise AuthorizationError("Only the session owner can create temporary sharing links")

    prefs = get_or_create_preferences(db, passenger_id)
    if not prefs.allow_temporary_links:
        raise AuthorizationError("Temporary sharing links are disabled in your privacy settings")

    raw_token = generate_temporary_share_token()
    token_hash = hash_share_token(raw_token)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=payload.expires_in_minutes)

    token_row = TemporaryAccessToken(
        session_id=session.id,
        created_by_user_id=passenger_id,
        token_hash=token_hash,
        label=payload.label.strip(),
        max_disclosure_level=payload.max_disclosure_level,
        expires_at=expires_at,
    )
    db.add(token_row)
    db.commit()
    db.refresh(token_row)

    return TemporaryAccessTokenCreatedResponse(
        id=token_row.id,
        session_id=token_row.session_id,
        label=token_row.label,
        max_disclosure_level=token_row.max_disclosure_level,
        expires_at=token_row.expires_at,
        share_token=raw_token,
        share_path=f"/share/{raw_token}",
        created_at=token_row.created_at,
    )


def list_temporary_tokens(
    db: Session, passenger_id: uuid.UUID, session_id: Optional[uuid.UUID] = None
) -> List[TemporaryAccessToken]:
    stmt = select(TemporaryAccessToken).where(
        TemporaryAccessToken.created_by_user_id == passenger_id
    )
    if session_id:
        stmt = stmt.where(TemporaryAccessToken.session_id == session_id)
    return list(db.scalars(stmt.order_by(TemporaryAccessToken.created_at.desc())).all())


def revoke_temporary_token(
    db: Session, passenger_id: uuid.UUID, token_id: uuid.UUID
) -> TemporaryAccessToken:
    token_row = db.get(TemporaryAccessToken, token_id)
    if not token_row:
        raise NotFoundError("Temporary access token not found")
    if token_row.created_by_user_id != passenger_id:
        raise AuthorizationError("Not authorized to revoke this temporary token")
    token_row.revoked_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(token_row)
    return token_row


def _disclosure_for_state(prefs: PrivacyPreference, disclosure_state: str) -> str:
    if disclosure_state == "EMERGENCY":
        return prefs.emergency_disclosure_level
    if disclosure_state == "WARNING":
        return prefs.warning_disclosure_level
    if disclosure_state == "COMPLETED":
        return prefs.completed_disclosure_level
    return prefs.normal_disclosure_level


def _cap_disclosure(policy_level: str, max_level: str) -> str:
    if max_level == "POLICY_BASED":
        return policy_level
    return policy_level if DISCLOSURE_RANK[policy_level] <= DISCLOSURE_RANK[max_level] else max_level


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def resolve_user_session_disclosure(
    db: Session,
    session: SafetySession,
    viewer_user_id: uuid.UUID,
    record_log: bool = True,
) -> Tuple[str, str]:
    """Enforce backend privacy & trusted-contact authorization for a user."""
    state = session.disclosure_state
    if viewer_user_id == session.passenger_id:
        return "EXACT", "Session owner full access"

    prefs = get_or_create_preferences(db, session.passenger_id)
    contact = db.scalar(
        select(EmergencyContact).where(
            EmergencyContact.owner_id == session.passenger_id,
            EmergencyContact.contact_user_id == viewer_user_id,
            EmergencyContact.invitation_status == "ACCEPTED",
        )
    )
    if not contact:
        if record_log:
            _log_access(
                db, session, viewer_user_id, None, "AUTHENTICATED_CONTACT", state, "DENIED",
                "Viewer is not an accepted trusted contact"
            )
        raise AuthorizationError("You are not authorized to access this safety session")

    if not prefs.share_with_trusted_contacts:
        if record_log:
            _log_access(
                db, session, viewer_user_id, None, "AUTHENTICATED_CONTACT", state, "NONE",
                "Passenger disabled sharing with trusted contacts"
            )
        return "NONE", "Passenger disabled sharing with trusted contacts"

    if not contact.can_view_live_location and state != "EMERGENCY":
        if record_log:
            _log_access(
                db, session, viewer_user_id, None, "AUTHENTICATED_CONTACT", state, "STATUS_ONLY",
                "Contact live-location permission disabled outside emergency"
            )
        return "STATUS_ONLY", "Contact live-location permission disabled outside emergency"

    if state == "EMERGENCY" and not (contact.can_receive_sos or contact.can_view_live_location):
        if record_log:
            _log_access(
                db, session, viewer_user_id, None, "AUTHENTICATED_CONTACT", state, "NONE",
                "Contact does not have SOS or location permission"
            )
        return "NONE", "Contact lacks emergency disclosure permission"

    applied = _disclosure_for_state(prefs, state)
    reason = f"Trusted contact disclosure for {state} state"
    if record_log:
        _log_access(
            db, session, viewer_user_id, None, "AUTHENTICATED_CONTACT", state, applied, reason
        )
    return applied, reason


def resolve_temp_token_disclosure(
    db: Session, raw_token: str
) -> Tuple[SafetySession, TemporaryAccessToken, str, str]:
    token_hash = hash_share_token(raw_token)
    token_row = db.scalar(
        select(TemporaryAccessToken).where(TemporaryAccessToken.token_hash == token_hash)
    )
    if not token_row:
        raise NotFoundError("Temporary safety link is invalid")

    session = db.get(SafetySession, token_row.session_id)
    if not session:
        raise NotFoundError("Linked safety session no longer exists")

    state = session.disclosure_state
    now = datetime.now(timezone.utc)
    if token_row.revoked_at is not None:
        _log_access(
            db, session, None, token_row.id, "TEMPORARY_LINK", state, "DENIED",
            "Temporary link revoked"
        )
        raise AuthorizationError("Temporary safety link has been revoked")
    if _as_utc(token_row.expires_at) <= now:
        _log_access(
            db, session, None, token_row.id, "TEMPORARY_LINK", state, "DENIED",
            "Temporary link expired"
        )
        raise AuthorizationError("Temporary safety link has expired")

    prefs = get_or_create_preferences(db, session.passenger_id)
    if not prefs.allow_temporary_links:
        _log_access(
            db, session, None, token_row.id, "TEMPORARY_LINK", state, "DENIED",
            "Temporary links disabled by passenger"
        )
        raise AuthorizationError("Temporary links are disabled by the passenger")

    policy_level = _disclosure_for_state(prefs, state)
    applied = _cap_disclosure(policy_level, token_row.max_disclosure_level)

    token_row.view_count += 1
    token_row.last_accessed_at = now
    reason = f"Temporary link disclosure ({applied}) in {state} state"
    _log_access(db, session, None, token_row.id, "TEMPORARY_LINK", state, applied, reason)
    db.commit()
    return session, token_row, applied, reason


def redact_coordinates(
    latitude: Optional[float],
    longitude: Optional[float],
    disclosure_level: str,
) -> Tuple[Optional[float], Optional[float]]:
    if latitude is None or longitude is None:
        return None, None
    if disclosure_level in {"DENIED", "NONE", "STATUS_ONLY"}:
        return None, None
    if disclosure_level == "APPROXIMATE":
        # Coarsen to ~1.1 km grid (2 decimal places)
        return round(latitude, 2), round(longitude, 2)
    return latitude, longitude


def list_access_logs_for_passenger(
    db: Session, passenger_id: uuid.UUID, limit: int = 100
) -> List[AccessLog]:
    return list(
        db.scalars(
            select(AccessLog)
            .where(AccessLog.passenger_id == passenger_id)
            .order_by(AccessLog.created_at.desc())
            .limit(limit)
        ).all()
    )


def purge_locations(
    db: Session,
    passenger_id: uuid.UUID,
    session_id: Optional[uuid.UUID] = None,
    older_than_hours: Optional[int] = None,
) -> int:
    if session_id is not None:
        session = db.get(SafetySession, session_id)
        if not session:
            raise NotFoundError("Safety session not found")
        if session.passenger_id != passenger_id:
            raise AuthorizationError("Cannot purge another user's location data")
        stmt = delete(GpsEvent).where(GpsEvent.session_id == session_id)
        res = db.execute(stmt)
        db.commit()
        return int(res.rowcount or 0)

    prefs = get_or_create_preferences(db, passenger_id)
    hours = older_than_hours if older_than_hours is not None else prefs.location_retention_hours
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    session_ids = list(
        db.scalars(select(SafetySession.id).where(SafetySession.passenger_id == passenger_id)).all()
    )
    if not session_ids:
        return 0
    res = db.execute(
        delete(GpsEvent).where(
            GpsEvent.session_id.in_(session_ids),
            GpsEvent.recorded_at < cutoff,
        )
    )
    db.commit()
    return int(res.rowcount or 0)


def _log_access(
    db: Session,
    session: SafetySession,
    viewer_user_id: Optional[uuid.UUID],
    temp_token_id: Optional[uuid.UUID],
    access_channel: str,
    disclosure_state: str,
    disclosure_applied: str,
    reason: str,
) -> None:
    log = AccessLog(
        session_id=session.id,
        passenger_id=session.passenger_id,
        viewer_user_id=viewer_user_id,
        temp_token_id=temp_token_id,
        access_channel=access_channel,
        disclosure_state=disclosure_state,
        disclosure_applied=disclosure_applied,
        decision_reason=reason,
    )
    db.add(log)
    db.flush()
