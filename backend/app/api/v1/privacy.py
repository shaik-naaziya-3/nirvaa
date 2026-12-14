from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.gps_event import GpsEvent
from app.models.risk_assessment import RiskAssessment
from app.models.user import User
from app.schemas.privacy import (
    AccessLogResponse,
    PrivacyPreferenceResponse,
    PrivacyPreferenceUpdate,
    PurgeLocationResponse,
    TemporaryAccessTokenCreatedResponse,
    TemporaryAccessTokenCreate,
    TemporaryAccessTokenResponse,
)
from app.services.privacy_access_service import (
    create_temporary_token,
    get_or_create_preferences,
    list_access_logs_for_passenger,
    list_temporary_tokens,
    purge_locations,
    redact_coordinates,
    resolve_temp_token_disclosure,
    revoke_temporary_token,
    update_preferences,
)
from app.services.session_service import serialize_session_with_disclosure

router = APIRouter(tags=["Privacy & Temporary Sharing"])


@router.get("/privacy/preferences", response_model=PrivacyPreferenceResponse)
def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PrivacyPreferenceResponse:
    return PrivacyPreferenceResponse.model_validate(
        get_or_create_preferences(db, current_user.id)
    )


@router.put("/privacy/preferences", response_model=PrivacyPreferenceResponse)
def put_preferences(
    payload: PrivacyPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PrivacyPreferenceResponse:
    return PrivacyPreferenceResponse.model_validate(
        update_preferences(db, current_user.id, payload)
    )


@router.get("/privacy/access-logs", response_model=List[AccessLogResponse])
def get_access_logs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[AccessLogResponse]:
    return [
        AccessLogResponse.model_validate(log)
        for log in list_access_logs_for_passenger(db, current_user.id)
    ]


@router.post("/privacy/purge-locations", response_model=PurgeLocationResponse)
def purge_user_locations(
    session_id: Optional[uuid.UUID] = Query(default=None),
    older_than_hours: Optional[int] = Query(default=None, ge=0, le=720),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PurgeLocationResponse:
    deleted = purge_locations(
        db, current_user.id, session_id=session_id, older_than_hours=older_than_hours
    )
    return PurgeLocationResponse(
        session_id=session_id,
        deleted_gps_events=deleted,
        message=f"Purged {deleted} stored GPS event(s).",
    )


@router.post(
    "/share-tokens",
    response_model=TemporaryAccessTokenCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_share_token(
    payload: TemporaryAccessTokenCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TemporaryAccessTokenCreatedResponse:
    return create_temporary_token(db, current_user.id, payload)


@router.get("/share-tokens", response_model=List[TemporaryAccessTokenResponse])
def list_share_tokens(
    session_id: Optional[uuid.UUID] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[TemporaryAccessTokenResponse]:
    return [
        TemporaryAccessTokenResponse.model_validate(t)
        for t in list_temporary_tokens(db, current_user.id, session_id=session_id)
    ]


@router.post("/share-tokens/{token_id}/revoke", response_model=TemporaryAccessTokenResponse)
def revoke_share_token(
    token_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TemporaryAccessTokenResponse:
    token_row = revoke_temporary_token(db, current_user.id, token_id)
    return TemporaryAccessTokenResponse.model_validate(token_row)


@router.get("/share/{raw_token}")
def view_temporary_share(
    raw_token: str,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    session, token_row, disclosure, reason = resolve_temp_token_disclosure(db, raw_token)
    session_dto = serialize_session_with_disclosure(session, disclosure)

    latest_location = None
    if disclosure in {"APPROXIMATE", "EXACT"}:
        latest_gps = db.scalar(
            select(GpsEvent)
            .where(GpsEvent.session_id == session.id, GpsEvent.gps_available.is_(True))
            .order_by(GpsEvent.recorded_at.desc())
        )
        if latest_gps:
            lat, lng = redact_coordinates(
                latest_gps.latitude, latest_gps.longitude, disclosure
            )
            latest_location = {
                "latitude": lat,
                "longitude": lng,
                "is_simulated": latest_gps.is_simulated,
                "recorded_at": latest_gps.recorded_at.isoformat(),
            }

    latest_risk = db.scalar(
        select(RiskAssessment)
        .where(RiskAssessment.session_id == session.id)
        .order_by(RiskAssessment.created_at.desc())
    )

    return {
        "session": session_dto.model_dump(mode="json"),
        "disclosure_applied": disclosure,
        "disclosure_reason": reason,
        "latest_location": latest_location,
        "risk_summary": {
            "risk_score": latest_risk.risk_score,
            "risk_category": latest_risk.risk_category,
            "created_at": latest_risk.created_at.isoformat(),
        }
        if latest_risk and disclosure != "NONE"
        else None,
        "token_expires_at": token_row.expires_at.isoformat(),
    }
