from __future__ import annotations

import uuid
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.offline_event_receipt import OfflineEventReceipt
from app.models.safety_session import SafetySession
from app.models.user import User
from app.schemas.emergency import EmergencyTriggerRequest
from app.schemas.gps import GpsEventCreate
from app.schemas.offline import (
    OfflineSyncItemResult,
    OfflineSyncRequest,
    OfflineSyncResponse,
)
from app.schemas.session import SessionTransitionRequest
from app.services.emergency_service import trigger_emergency
from app.services.gps_service import ingest_gps_event
from app.services.session_service import transition_session


def process_offline_sync(
    db: Session, user: User, payload: OfflineSyncRequest
) -> OfflineSyncResponse:
    """
    Process queued offline events in chronological order (original_timestamp),
    guaranteeing idempotency via client_event_id and accurate status reporting.
    """
    ordered_events = sorted(payload.events, key=lambda e: e.original_timestamp)
    results: List[OfflineSyncItemResult] = []
    delivered = 0
    duplicates = 0
    failed = 0

    for item in ordered_events:
        existing = db.scalar(
            select(OfflineEventReceipt).where(
                OfflineEventReceipt.client_event_id == item.client_event_id
            )
        )
        if existing:
            duplicates += 1
            results.append(
                OfflineSyncItemResult(
                    client_event_id=item.client_event_id,
                    event_type=item.event_type,
                    status="DUPLICATE_IGNORED",
                    detail="Event already processed previously",
                    original_timestamp=item.original_timestamp,
                )
            )
            continue

        try:
            summary = _dispatch_single_offline_item(db, user, item)
            receipt = OfflineEventReceipt(
                client_event_id=item.client_event_id,
                user_id=user.id,
                session_id=item.session_id,
                event_type=item.event_type,
                status="DELIVERED",
                original_timestamp=item.original_timestamp,
                result_summary=summary,
            )
            db.add(receipt)
            db.commit()
            delivered += 1
            results.append(
                OfflineSyncItemResult(
                    client_event_id=item.client_event_id,
                    event_type=item.event_type,
                    status="DELIVERED",
                    detail=str(summary.get("detail", "Processed")),
                    original_timestamp=item.original_timestamp,
                )
            )
        except Exception as exc:
            db.rollback()
            failed += 1
            results.append(
                OfflineSyncItemResult(
                    client_event_id=item.client_event_id,
                    event_type=item.event_type,
                    status="FAILED",
                    detail=str(exc),
                    original_timestamp=item.original_timestamp,
                )
            )

    return OfflineSyncResponse(
        delivered_count=delivered,
        duplicate_count=duplicates,
        failed_count=failed,
        results=results,
    )


def _dispatch_single_offline_item(db: Session, user: User, item) -> dict:
    if item.event_type == "GPS_EVENT":
        if not item.session_id:
            raise ValueError("session_id is required for GPS_EVENT")
        gps_payload = GpsEventCreate(
            client_event_id=item.client_event_id,
            latitude=item.payload.get("latitude"),
            longitude=item.payload.get("longitude"),
            accuracy_m=item.payload.get("accuracy_m", 15.0),
            speed_mps=item.payload.get("speed_mps", 0.0),
            heading_deg=item.payload.get("heading_deg", 0.0),
            gps_available=item.payload.get("gps_available", True),
            connectivity_status="OFFLINE_QUEUED",
            is_simulated=item.payload.get("is_simulated", True),
            source="OFFLINE_SYNC",
            recorded_at=item.original_timestamp,
        )
        res = ingest_gps_event(db, item.session_id, user.id, gps_payload)
        return {
            "detail": f"GPS event synced (risk={res.risk_assessment.risk_score if res.risk_assessment else 'n/a'})",
            "duplicate": res.idempotent_duplicate,
        }

    if item.event_type in {"STAGE_CONFIRMATION", "CHECKIN"}:
        if not item.session_id:
            raise ValueError("session_id is required for confirmation/checkin")
        action = "CONFIRM_STAGE" if item.event_type == "STAGE_CONFIRMATION" else "CHECKIN"
        transition_session(
            db,
            item.session_id,
            user.id,
            SessionTransitionRequest(
                action=action,
                reason=item.payload.get("reason", "Synced after offline connectivity loss"),
            ),
        )
        return {"detail": f"{action} synced"}

    if item.event_type == "SOS":
        if item.session_id:
            session = db.get(SafetySession, item.session_id)
            if not session:
                raise NotFoundError("Safety session not found")
            if session.passenger_id != user.id:
                raise AuthorizationError("Cannot trigger SOS for another user's session")
        sos_payload = EmergencyTriggerRequest(
            session_id=item.session_id,
            client_event_id=item.client_event_id,
            trigger_type=item.payload.get("trigger_type", "MANUAL_SOS"),
            is_discreet=bool(item.payload.get("is_discreet", False)),
            latitude=item.payload.get("latitude"),
            longitude=item.payload.get("longitude"),
            is_simulated_location=bool(item.payload.get("is_simulated_location", True)),
            notes=item.payload.get("notes", "Queued offline SOS synced on reconnect"),
            recorded_at=item.original_timestamp,
        )
        incident, _, dup = trigger_emergency(db, user, sos_payload)
        return {"detail": f"Offline SOS incident {incident.id} synced", "duplicate": dup}

    raise ValueError(f"Unsupported offline event type: {item.event_type}")
