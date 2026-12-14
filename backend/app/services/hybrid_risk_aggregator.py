from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.gps_event import GpsEvent
from app.models.risk_assessment import RiskAssessment
from app.models.safety_session import SafetySession
from app.services.ml_inference_service import ml_inference_service
from app.services.privacy_access_service import get_or_create_preferences
from app.services.rule_risk_engine import evaluate_rules
from app.services.state_machine import set_warning_from_risk


def classify_risk_category(score: float) -> str:
    if score >= 80.0:
        return "CRITICAL"
    if score >= 55.0:
        return "HIGH"
    if score >= 30.0:
        return "MODERATE"
    return "LOW"


def recommended_action_for_category(category: str, gps_reliability: float) -> str:
    if category == "CRITICAL":
        return (
            "Elevated multi-factor anomaly detected. Prompt passenger check-in recommended; "
            "if unsafe, use Manual SOS or Discreet Distress immediately."
        )
    if category == "HIGH":
        return (
            "Significant route/stop or check-in anomaly detected. Request safety confirmation "
            "from passenger and keep trusted contacts informed."
        )
    if category == "MODERATE":
        return "Minor deviation or overdue check-in observed. Monitor session and verify check-in."
    if gps_reliability < 0.4:
        return "GPS signal is weak or unavailable; continue passive check-in monitoring without assuming danger."
    return "Journey appears within expected parameters. Continue periodic check-ins."


def run_hybrid_risk_assessment(
    db: Session,
    session: SafetySession,
    features: Dict[str, float],
    gps_event: Optional[GpsEvent] = None,
) -> RiskAssessment:
    prefs = get_or_create_preferences(db, session.passenger_id)

    rule_res = evaluate_rules(features, session.journey_stage)
    ml_res = ml_inference_service.predict(
        features=features,
        gps_reliability=rule_res.gps_reliability,
        allow_ml=prefs.allow_ml_risk_assessment,
    )

    if ml_res.available and ml_res.ml_risk_score is not None:
        # Reduce ML weight when GPS reliability is poor
        ml_weight = 0.45 if rule_res.gps_reliability >= 0.5 else 0.25
        rule_weight = 1.0 - ml_weight
        hybrid_score = rule_weight * rule_res.rule_score + ml_weight * ml_res.ml_risk_score
    else:
        hybrid_score = rule_res.rule_score

    # Safety invariant: missing/unreliable GPS alone (no non-GPS anomaly) must NOT inflate danger
    gps_available = bool(features.get("gps_available", 1.0) >= 0.5)
    missed = int(features.get("missed_checkins_count", 0))
    overdue = bool(features.get("confirmation_overdue", 0.0) >= 0.5)
    if not gps_available and missed == 0 and not overdue:
        hybrid_score = min(hybrid_score, 25.0)

    hybrid_score = round(min(100.0, max(0.0, hybrid_score)), 2)
    category = classify_risk_category(hybrid_score)

    explanation_parts = [rule_res.gps_note]
    if rule_res.triggered_rules:
        rule_names = ", ".join(r["name"] for r in rule_res.triggered_rules)
        explanation_parts.append(f"Triggered rules: {rule_names} (rule score {rule_res.rule_score}/100).")
    else:
        explanation_parts.append(f"No deterministic risk rules triggered (rule score {rule_res.rule_score}/100).")

    if ml_res.available and ml_res.ml_risk_score is not None:
        explanation_parts.append(
            f"Random Forest classified {ml_res.ml_prediction} (ML score {ml_res.ml_risk_score}/100, "
            f"adjusted confidence {ml_res.model_confidence:.2f})."
        )
    elif ml_res.ml_prediction == "OPTED_OUT":
        explanation_parts.append("ML risk scoring disabled by user privacy preferences; using rule engine only.")
    else:
        explanation_parts.append("ML model unavailable; fell back cleanly to deterministic rule engine.")

    recommended = recommended_action_for_category(category, rule_res.gps_reliability)

    assessment = RiskAssessment(
        session_id=session.id,
        gps_event_id=gps_event.id if gps_event else None,
        risk_score=hybrid_score,
        risk_category=category,
        rule_score=rule_res.rule_score,
        ml_risk_score=ml_res.ml_risk_score,
        ml_prediction=ml_res.ml_prediction,
        model_confidence=ml_res.model_confidence,
        gps_reliability=rule_res.gps_reliability,
        model_version=ml_res.model_version,
        triggered_rules=rule_res.triggered_rules,
        feature_vector=features,
        feature_contributions=ml_res.feature_contributions,
        explainable_assessment=" ".join(explanation_parts),
        recommended_action=recommended,
    )
    db.add(assessment)
    db.flush()

    # ML / Hybrid risk may escalate ACTIVE -> WARNING, NEVER to EMERGENCY
    if category in {"HIGH", "CRITICAL"} and session.lifecycle_status == "ACTIVE":
        set_warning_from_risk(
            db,
            session,
            reason=f"Hybrid risk reached {category} ({hybrid_score}/100)",
        )

    return assessment
