from __future__ import annotations

import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.risk_assessment import RiskAssessment
from app.models.user import User
from app.realtime.ws_manager import ws_manager
from app.schemas.gps import (
    GpsBatchRequest,
    GpsBatchResult,
    GpsEventCreate,
    GpsEventResponse,
    GpsIngestResult,
    RiskAssessmentResponse,
)
from app.schemas.session import (
    SafetySessionCreate,
    SafetySessionResponse,
    SessionTransitionRequest,
    SessionTransitionResponse,
)
from app.services.gps_service import (
    ingest_gps_batch,
    ingest_gps_event,
    list_gps_events_for_viewer,
)
from app.services.hybrid_risk_aggregator import run_hybrid_risk_assessment
from app.services.ml_inference_service import ml_inference_service
from app.services.session_service import (
    create_safety_session,
    get_session_for_viewer,
    get_session_transitions,
    list_shared_sessions_for_contact,
    list_user_sessions,
    serialize_session_with_disclosure,
    transition_session,
)
from ml.schemas import STAGE_TO_CODE

router = APIRouter(prefix="/sessions", tags=["Safety Sessions, GPS & Risk"])


@router.post("", response_model=SafetySessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: SafetySessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SafetySessionResponse:
    session = create_safety_session(db, current_user.id, payload)
    return serialize_session_with_disclosure(session, "EXACT")


@router.get("", response_model=List[SafetySessionResponse])
def list_my_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SafetySessionResponse]:
    return [
        serialize_session_with_disclosure(s, "EXACT")
        for s in list_user_sessions(db, current_user.id)
    ]


@router.get("/shared-with-me", response_model=List[SafetySessionResponse])
def list_shared_with_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SafetySessionResponse]:
    items = list_shared_sessions_for_contact(db, current_user.id)
    return [serialize_session_with_disclosure(s, disc) for s, disc in items]


@router.get("/{session_id}", response_model=SafetySessionResponse)
def get_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SafetySessionResponse:
    session, disclosure = get_session_for_viewer(db, session_id, current_user.id)
    return serialize_session_with_disclosure(session, disclosure)


@router.post("/{session_id}/transition", response_model=SafetySessionResponse)
async def transition(
    session_id: uuid.UUID,
    payload: SessionTransitionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SafetySessionResponse:
    session = transition_session(db, session_id, current_user.id, payload)

    # Re-evaluate risk on missed check-in or overdue stage confirmation so hybrid score updates immediately
    if payload.action in {"MARK_MISSED_CHECKIN", "CONFIRM_STAGE", "CHECKIN", "ADVANCE_STAGE"}:
        features = {
            "route_deviation_m": 0.0,
            "stop_duration_s": 0.0,
            "missed_checkins_count": float(session.missed_checkins_count),
            "duration_deviation_ratio": 1.0,
            "speed_mps": 0.0,
            "speed_delta_mps": 0.0,
            "heading_change_deg": 0.0,
            "gps_accuracy_m": 15.0,
            "gps_available": 1.0,
            "signal_loss_duration_s": 0.0,
            "journey_stage_code": float(STAGE_TO_CODE.get(session.journey_stage, 0.0)),
            "confirmation_pending": 1.0 if session.confirmation_status in {"PENDING", "OVERDUE"} else 0.0,
            "confirmation_overdue": 1.0 if session.confirmation_status == "OVERDUE" else 0.0,
        }
        assessment = run_hybrid_risk_assessment(db, session, features, gps_event=None)
        db.commit()
        db.refresh(session)
        await ws_manager.broadcast_session_event(
            db,
            session,
            "risk.updated",
            RiskAssessmentResponse.model_validate(assessment).model_dump(mode="json"),
        )

    await ws_manager.broadcast_session_event(
        db,
        session,
        "session.state_changed",
        {
            "journey_stage": session.journey_stage,
            "lifecycle_status": session.lifecycle_status,
            "confirmation_status": session.confirmation_status,
            "missed_checkins_count": session.missed_checkins_count,
        },
    )
    return serialize_session_with_disclosure(session, "EXACT")


@router.get("/{session_id}/transitions", response_model=List[SessionTransitionResponse])
def list_transitions(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SessionTransitionResponse]:
    rows = get_session_transitions(db, session_id, current_user.id)
    return [SessionTransitionResponse.model_validate(r) for r in rows]


@router.post("/{session_id}/gps", response_model=GpsIngestResult)
async def submit_gps(
    session_id: uuid.UUID,
    payload: GpsEventCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GpsIngestResult:
    result = ingest_gps_event(db, session_id, current_user.id, payload)
    session, _ = get_session_for_viewer(db, session_id, current_user.id, record_log=False)

    if not result.idempotent_duplicate:
        await ws_manager.broadcast_session_event(
            db,
            session,
            "gps.updated",
            {"gps_event": result.gps_event.model_dump(mode="json")},
        )
        if result.risk_assessment is not None:
            await ws_manager.broadcast_session_event(
                db,
                session,
                "risk.updated",
                result.risk_assessment.model_dump(mode="json"),
            )
    return result


@router.post("/{session_id}/gps/batch", response_model=GpsBatchResult)
async def submit_gps_batch(
    session_id: uuid.UUID,
    payload: GpsBatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GpsBatchResult:
    batch_res = ingest_gps_batch(db, session_id, current_user.id, payload)
    session, _ = get_session_for_viewer(db, session_id, current_user.id, record_log=False)
    if batch_res.results:
        latest = batch_res.results[-1]
        await ws_manager.broadcast_session_event(
            db,
            session,
            "gps.updated",
            {"gps_event": latest.gps_event.model_dump(mode="json")},
        )
        if latest.risk_assessment is not None:
            await ws_manager.broadcast_session_event(
                db,
                session,
                "risk.updated",
                latest.risk_assessment.model_dump(mode="json"),
            )
    return batch_res


@router.get("/{session_id}/gps", response_model=List[GpsEventResponse])
def get_gps_events(
    session_id: uuid.UUID,
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[GpsEventResponse]:
    events, _ = list_gps_events_for_viewer(db, session_id, current_user.id, limit=limit)
    return events


@router.get("/{session_id}/risk", response_model=List[RiskAssessmentResponse])
def get_session_risk_history(
    session_id: uuid.UUID,
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[RiskAssessmentResponse]:
    session, _ = get_session_for_viewer(db, session_id, current_user.id, record_log=False)
    rows = list(
        db.scalars(
            select(RiskAssessment)
            .where(RiskAssessment.session_id == session.id)
            .order_by(RiskAssessment.created_at.desc())
            .limit(limit)
        ).all()
    )
    rows.reverse()
    return [RiskAssessmentResponse.model_validate(r) for r in rows]


@router.get("/risk/model-info", response_model=Dict[str, Any])
def get_ml_model_info(
    _: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return ml_inference_service.get_model_info()
