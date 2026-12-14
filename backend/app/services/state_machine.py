from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import StateTransitionError
from app.models.safety_session import SafetySession, SessionStateTransition

STAGE_SEQUENCE = ["TRAVEL", "ARRIVAL", "MEETUP", "RETURN", "COMPLETED"]
NEXT_STAGE = {
    "TRAVEL": "ARRIVAL",
    "ARRIVAL": "MEETUP",
    "MEETUP": "RETURN",
    "RETURN": "COMPLETED",
}
TERMINAL_LIFECYCLE = {"COMPLETED", "CANCELLED"}


def apply_session_action(
    db: Session,
    session: SafetySession,
    action: str,
    actor_user_id: Optional[uuid.UUID],
    target_stage: Optional[str] = None,
    reason: Optional[str] = None,
    trigger_source: str = "USER",
) -> SessionStateTransition:
    now = datetime.now(timezone.utc)
    from_stage = session.journey_stage
    from_status = session.lifecycle_status

    if from_status in TERMINAL_LIFECYCLE:
        raise StateTransitionError(
            f"Session is already in terminal status '{from_status}' and cannot transition"
        )

    transition_type = "LIFECYCLE"

    if action == "START":
        if from_status != "CREATED":
            raise StateTransitionError(
                f"Cannot START session from lifecycle status '{from_status}'"
            )
        session.lifecycle_status = "ACTIVE"
        session.journey_stage = "TRAVEL"
        session.confirmation_status = "PENDING"
        session.started_at = now
        session.next_checkin_due_at = now + timedelta(
            minutes=session.checkin_interval_minutes
        )

    elif action == "PAUSE":
        if from_status not in {"ACTIVE", "WARNING"}:
            raise StateTransitionError(
                f"Cannot PAUSE session from lifecycle status '{from_status}'"
            )
        session.lifecycle_status = "PAUSED"
        session.paused_at = now

    elif action == "RESUME":
        if from_status not in {"PAUSED", "WARNING"}:
            raise StateTransitionError(
                f"Cannot RESUME session from lifecycle status '{from_status}'"
            )
        session.lifecycle_status = "ACTIVE"
        session.paused_at = None
        session.next_checkin_due_at = now + timedelta(
            minutes=session.checkin_interval_minutes
        )

    elif action == "ADVANCE_STAGE":
        if from_status not in {"ACTIVE", "WARNING"}:
            raise StateTransitionError(
                f"Cannot advance journey stage while lifecycle status is '{from_status}'"
            )
        expected_next = NEXT_STAGE.get(from_stage)
        if not expected_next:
            raise StateTransitionError(f"Journey stage '{from_stage}' has no next stage")
        if target_stage and target_stage != expected_next:
            raise StateTransitionError(
                f"Invalid stage transition {from_stage} -> {target_stage}; expected {expected_next}"
            )
        transition_type = "JOURNEY_STAGE"
        session.journey_stage = expected_next
        if expected_next == "COMPLETED":
            session.lifecycle_status = "COMPLETED"
            session.confirmation_status = "CONFIRMED"
            session.last_confirmed_at = now
            session.completed_at = now
        else:
            session.confirmation_status = "PENDING"
            session.next_checkin_due_at = now + timedelta(
                minutes=session.checkin_interval_minutes
            )

    elif action in {"CONFIRM_STAGE", "CHECKIN"}:
        if from_status not in {"ACTIVE", "WARNING"}:
            raise StateTransitionError(
                f"Cannot confirm check-in while lifecycle status is '{from_status}'"
            )
        transition_type = "STAGE_CONFIRMATION"
        session.confirmation_status = "CONFIRMED"
        session.last_confirmed_at = now
        session.next_checkin_due_at = now + timedelta(
            minutes=session.checkin_interval_minutes
        )
        if from_status == "WARNING":
            session.lifecycle_status = "ACTIVE"

    elif action == "MARK_MISSED_CHECKIN":
        if from_status not in {"ACTIVE", "WARNING"}:
            raise StateTransitionError(
                f"Cannot mark missed check-in while lifecycle status is '{from_status}'"
            )
        session.missed_checkins_count += 1
        session.confirmation_status = "OVERDUE"
        session.lifecycle_status = "WARNING"

    elif action == "COMPLETE":
        if from_status not in {"ACTIVE", "WARNING", "PAUSED"}:
            raise StateTransitionError(
                f"Cannot COMPLETE session from lifecycle status '{from_status}'"
            )
        if from_stage not in {"RETURN", "COMPLETED"}:
            raise StateTransitionError(
                f"Cannot complete journey from stage '{from_stage}'; must reach RETURN first"
            )
        transition_type = "JOURNEY_STAGE"
        session.journey_stage = "COMPLETED"
        session.lifecycle_status = "COMPLETED"
        session.confirmation_status = "CONFIRMED"
        session.last_confirmed_at = now
        session.completed_at = now

    elif action == "CANCEL":
        if from_status not in {"CREATED", "ACTIVE", "PAUSED"}:
            raise StateTransitionError(
                f"Cannot CANCEL session from lifecycle status '{from_status}'"
            )
        session.lifecycle_status = "CANCELLED"
        session.completed_at = now

    else:
        raise StateTransitionError(f"Unknown session action '{action}'")

    transition = SessionStateTransition(
        session_id=session.id,
        from_stage=from_stage,
        to_stage=session.journey_stage,
        from_lifecycle_status=from_status,
        to_lifecycle_status=session.lifecycle_status,
        transition_type=transition_type,
        trigger_source=trigger_source,
        reason=reason,
        actor_user_id=actor_user_id,
    )
    db.add(transition)
    db.flush()
    return transition


def set_warning_from_risk(
    db: Session,
    session: SafetySession,
    reason: str,
) -> Optional[SessionStateTransition]:
    """Escalate ACTIVE session to WARNING due to elevated risk (never to EMERGENCY)."""
    if session.lifecycle_status != "ACTIVE":
        return None
    from_status = session.lifecycle_status
    session.lifecycle_status = "WARNING"
    transition = SessionStateTransition(
        session_id=session.id,
        from_stage=session.journey_stage,
        to_stage=session.journey_stage,
        from_lifecycle_status=from_status,
        to_lifecycle_status="WARNING",
        transition_type="LIFECYCLE",
        trigger_source="HYBRID_RISK_ENGINE",
        reason=reason,
        actor_user_id=None,
    )
    db.add(transition)
    db.flush()
    return transition


def activate_emergency_path(
    db: Session,
    session: SafetySession,
    actor_user_id: Optional[uuid.UUID],
    trigger_source: str,
    reason: str,
) -> SessionStateTransition:
    """Independent EMERGENCY transition valid from any non-terminal lifecycle state."""
    from_status = session.lifecycle_status
    if from_status in TERMINAL_LIFECYCLE:
        raise StateTransitionError(
            f"Cannot activate EMERGENCY on terminal session status '{from_status}'"
        )
    session.lifecycle_status = "EMERGENCY"
    transition = SessionStateTransition(
        session_id=session.id,
        from_stage=session.journey_stage,
        to_stage=session.journey_stage,
        from_lifecycle_status=from_status,
        to_lifecycle_status="EMERGENCY",
        transition_type="EMERGENCY_PATH",
        trigger_source=trigger_source,
        reason=reason,
        actor_user_id=actor_user_id,
    )
    db.add(transition)
    db.flush()
    return transition


def resolve_emergency_path(
    db: Session,
    session: SafetySession,
    actor_user_id: Optional[uuid.UUID],
    reason: str,
) -> Optional[SessionStateTransition]:
    if session.lifecycle_status != "EMERGENCY":
        return None
    now = datetime.now(timezone.utc)
    session.lifecycle_status = "ACTIVE"
    session.next_checkin_due_at = now + timedelta(minutes=session.checkin_interval_minutes)
    transition = SessionStateTransition(
        session_id=session.id,
        from_stage=session.journey_stage,
        to_stage=session.journey_stage,
        from_lifecycle_status="EMERGENCY",
        to_lifecycle_status="ACTIVE",
        transition_type="EMERGENCY_PATH",
        trigger_source="EMERGENCY_RESOLUTION",
        reason=reason,
        actor_user_id=actor_user_id,
    )
    db.add(transition)
    db.flush()
    return transition
