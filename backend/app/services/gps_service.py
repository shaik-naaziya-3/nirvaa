from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError, StateTransitionError
from app.models.gps_event import GpsEvent
from app.models.risk_assessment import RiskAssessment
from app.models.safety_session import SafetySession
from app.schemas.gps import (
    GpsBatchRequest,
    GpsBatchResult,
    GpsEventCreate,
    GpsEventResponse,
    GpsIngestResult,
    RiskAssessmentResponse,
)
from app.services.hybrid_risk_aggregator import run_hybrid_risk_assessment
from app.services.privacy_access_service import redact_coordinates
from app.services.session_service import get_session_for_viewer
from ml.schemas import STAGE_TO_CODE


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def distance_to_route_m(lat: float, lng: float, route: List[List[float]]) -> float:
    if not route:
        return 0.0
    if len(route) == 1:
        return haversine_m(lat, lng, route[0][0], route[0][1])

    # Project onto each segment in local equirectangular tangent plane
    cos_lat = math.cos(math.radians(lat))
    m_per_deg_lat = 111320.0
    m_per_deg_lng = 111320.0 * max(0.1, cos_lat)
    px = lng * m_per_deg_lng
    py = lat * m_per_deg_lat

    best = float("inf")
    for i in range(len(route) - 1):
        ax = route[i][1] * m_per_deg_lng
        ay = route[i][0] * m_per_deg_lat
        bx = route[i + 1][1] * m_per_deg_lng
        by = route[i + 1][0] * m_per_deg_lat
        vx, vy = bx - ax, by - ay
        denom = vx * vx + vy * vy
        t = 0.0 if denom == 0.0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / denom))
        cx, cy = ax + t * vx, ay + t * vy
        dist = math.hypot(px - cx, py - cy)
        if dist < best:
            best = dist
    return round(best, 2)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def ingest_gps_event(
    db: Session,
    session_id: uuid.UUID,
    passenger_id: uuid.UUID,
    payload: GpsEventCreate,
) -> GpsIngestResult:
    session = db.get(SafetySession, session_id)
    if not session:
        raise NotFoundError("Safety session not found")
    if session.passenger_id != passenger_id:
        raise AuthorizationError("Only the passenger can submit GPS events for this session")
    if session.lifecycle_status in {"COMPLETED", "CANCELLED"}:
        raise StateTransitionError(
            f"Cannot ingest GPS events when session is '{session.lifecycle_status}'"
        )

    # Idempotency check (for offline retries / duplicate requests)
    existing = db.scalar(
        select(GpsEvent).where(
            GpsEvent.session_id == session.id,
            GpsEvent.client_event_id == payload.client_event_id,
        )
    )
    if existing:
        latest_risk = db.scalar(
            select(RiskAssessment).where(RiskAssessment.gps_event_id == existing.id)
        )
        return GpsIngestResult(
            gps_event=GpsEventResponse.model_validate(existing),
            risk_assessment=RiskAssessmentResponse.model_validate(latest_risk)
            if latest_risk
            else None,
            idempotent_duplicate=True,
            session_lifecycle_status=session.lifecycle_status,
            session_journey_stage=session.journey_stage,
        )

    prev_event = db.scalar(
        select(GpsEvent)
        .where(GpsEvent.session_id == session.id)
        .order_by(GpsEvent.recorded_at.desc())
    )

    recorded_utc = _as_utc(payload.recorded_at)
    dt_seconds = 0.0
    if prev_event is not None:
        dt_seconds = max(0.0, (recorded_utc - _as_utc(prev_event.recorded_at)).total_seconds())

    route_dev = 0.0
    stop_dur = 0.0
    signal_loss_dur = 0.0
    speed_delta = 0.0
    heading_delta = 0.0

    if payload.gps_available and payload.latitude is not None and payload.longitude is not None:
        route_pts = session.planned_route or [
            [session.origin_lat, session.origin_lng],
            [session.destination_lat, session.destination_lng],
        ]
        route_dev = distance_to_route_m(payload.latitude, payload.longitude, route_pts)
        if payload.speed_mps < 0.8:
            prev_stop = prev_event.stop_duration_s if prev_event else 0.0
            stop_dur = prev_stop + (dt_seconds if dt_seconds > 0 else 10.0)
        else:
            stop_dur = 0.0
    else:
        prev_loss = prev_event.signal_loss_duration_s if prev_event else 0.0
        signal_loss_dur = prev_loss + (dt_seconds if dt_seconds > 0 else 15.0)
        route_dev = prev_event.route_deviation_m if prev_event else 0.0
        stop_dur = prev_event.stop_duration_s if prev_event else 0.0

    if prev_event is not None:
        speed_delta = abs(payload.speed_mps - prev_event.speed_mps)
        raw_hd = abs(payload.heading_deg - prev_event.heading_deg)
        heading_delta = min(raw_hd, 360.0 - raw_hd)

    event = GpsEvent(
        session_id=session.id,
        client_event_id=payload.client_event_id,
        latitude=payload.latitude if payload.gps_available else None,
        longitude=payload.longitude if payload.gps_available else None,
        accuracy_m=payload.accuracy_m,
        speed_mps=payload.speed_mps,
        heading_deg=payload.heading_deg,
        gps_available=payload.gps_available,
        connectivity_status=payload.connectivity_status,
        is_simulated=payload.is_simulated,
        source=payload.source,
        route_deviation_m=route_dev,
        stop_duration_s=round(stop_dur, 2),
        signal_loss_duration_s=round(signal_loss_dur, 2),
        recorded_at=recorded_utc,
    )
    db.add(event)
    db.flush()

    elapsed_min = 0.0
    if session.started_at:
        elapsed_min = max(0.0, (recorded_utc - _as_utc(session.started_at)).total_seconds() / 60.0)
    duration_ratio = elapsed_min / max(float(session.expected_duration_minutes), 1.0)

    features: Dict[str, float] = {
        "route_deviation_m": float(route_dev),
        "stop_duration_s": float(stop_dur),
        "missed_checkins_count": float(session.missed_checkins_count),
        "duration_deviation_ratio": round(float(duration_ratio), 3),
        "speed_mps": float(payload.speed_mps),
        "speed_delta_mps": round(float(speed_delta), 3),
        "heading_change_deg": round(float(heading_delta), 2),
        "gps_accuracy_m": float(payload.accuracy_m if payload.accuracy_m is not None else 999.0),
        "gps_available": 1.0 if payload.gps_available else 0.0,
        "signal_loss_duration_s": round(float(signal_loss_dur), 2),
        "journey_stage_code": float(STAGE_TO_CODE.get(session.journey_stage, 0.0)),
        "confirmation_pending": 1.0 if session.confirmation_status in {"PENDING", "OVERDUE"} else 0.0,
        "confirmation_overdue": 1.0 if session.confirmation_status == "OVERDUE" else 0.0,
    }

    assessment = run_hybrid_risk_assessment(
        db=db, session=session, features=features, gps_event=event
    )
    db.commit()
    db.refresh(event)
    db.refresh(assessment)
    db.refresh(session)

    return GpsIngestResult(
        gps_event=GpsEventResponse.model_validate(event),
        risk_assessment=RiskAssessmentResponse.model_validate(assessment),
        idempotent_duplicate=False,
        session_lifecycle_status=session.lifecycle_status,
        session_journey_stage=session.journey_stage,
    )


def ingest_gps_batch(
    db: Session,
    session_id: uuid.UUID,
    passenger_id: uuid.UUID,
    payload: GpsBatchRequest,
) -> GpsBatchResult:
    ordered = sorted(payload.events, key=lambda e: _as_utc(e.recorded_at))
    results: List[GpsIngestResult] = []
    dup_count = 0
    for item in ordered:
        res = ingest_gps_event(db, session_id, passenger_id, item)
        if res.idempotent_duplicate:
            dup_count += 1
        results.append(res)
    return GpsBatchResult(
        processed_count=len(results) - dup_count,
        duplicate_count=dup_count,
        results=results,
    )


def list_gps_events_for_viewer(
    db: Session,
    session_id: uuid.UUID,
    viewer_user_id: uuid.UUID,
    limit: int = 100,
) -> Tuple[List[GpsEventResponse], str]:
    session, disclosure = get_session_for_viewer(db, session_id, viewer_user_id, record_log=True)
    if disclosure in {"NONE", "STATUS_ONLY"}:
        return [], disclosure

    events = list(
        db.scalars(
            select(GpsEvent)
            .where(GpsEvent.session_id == session.id)
            .order_by(GpsEvent.recorded_at.desc())
            .limit(limit)
        ).all()
    )
    events.reverse()

    out: List[GpsEventResponse] = []
    for ev in events:
        lat, lng = redact_coordinates(ev.latitude, ev.longitude, disclosure)
        dto = GpsEventResponse.model_validate(ev)
        dto.latitude = lat
        dto.longitude = lng
        dto.disclosure_applied = disclosure
        out.append(dto)
    return out, disclosure
