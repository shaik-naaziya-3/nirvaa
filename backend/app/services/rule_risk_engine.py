from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class RuleEngineResult:
    rule_score: float
    gps_reliability: float
    triggered_rules: List[Dict[str, Any]]
    gps_note: str


def compute_gps_reliability(gps_available: bool, gps_accuracy_m: float, signal_loss_duration_s: float) -> tuple[float, str]:
    if not gps_available:
        penalty = min(0.10, signal_loss_duration_s / 3000.0)
        rel = round(max(0.05, 0.20 - penalty), 3)
        return rel, "GPS signal unavailable; assessment confidence reduced without inflating danger score."
    if gps_accuracy_m > 150.0:
        return 0.35, f"Low GPS precision (±{gps_accuracy_m:.0f}m); confidence reduced."
    if gps_accuracy_m > 50.0:
        return 0.65, f"Moderate GPS precision (±{gps_accuracy_m:.0f}m)."
    rel = round(max(0.75, min(0.99, 1.0 - gps_accuracy_m / 200.0)), 3)
    return rel, f"High GPS reliability (±{gps_accuracy_m:.0f}m)."


def evaluate_rules(features: Dict[str, float], journey_stage: str) -> RuleEngineResult:
    gps_available = bool(features.get("gps_available", 1.0) >= 0.5)
    gps_accuracy_m = float(features.get("gps_accuracy_m", 15.0))
    signal_loss_s = float(features.get("signal_loss_duration_s", 0.0))

    gps_reliability, gps_note = compute_gps_reliability(
        gps_available=gps_available,
        gps_accuracy_m=gps_accuracy_m,
        signal_loss_duration_s=signal_loss_s,
    )

    triggered: List[Dict[str, Any]] = []
    score = 0.0

    # Spatial/kinematic rules only trigger when GPS is actually available & minimally usable
    if gps_available and gps_accuracy_m <= 250.0:
        dev = float(features.get("route_deviation_m", 0.0))
        if dev >= 450.0:
            score += 38.0
            triggered.append({
                "rule_id": "ROUTE_DEVIATION_HIGH",
                "name": "Severe Route Deviation",
                "weight": 38.0,
                "observed_value": round(dev, 1),
                "description": f"Current position is {dev:.0f}m off the planned route corridor.",
            })
        elif dev >= 180.0:
            score += 20.0
            triggered.append({
                "rule_id": "ROUTE_DEVIATION_MODERATE",
                "name": "Moderate Route Deviation",
                "weight": 20.0,
                "observed_value": round(dev, 1),
                "description": f"Current position is {dev:.0f}m off the planned route corridor.",
            })

        stop_s = float(features.get("stop_duration_s", 0.0))
        if journey_stage in {"TRAVEL", "RETURN"}:
            if stop_s >= 360.0:
                score += 32.0
                triggered.append({
                    "rule_id": "UNEXPECTED_LONG_STOP_HIGH",
                    "name": "Prolonged Unexpected Stop",
                    "weight": 32.0,
                    "observed_value": round(stop_s, 1),
                    "description": f"Stationary for {stop_s / 60:.1f} min during {journey_stage} stage.",
                })
            elif stop_s >= 150.0:
                score += 16.0
                triggered.append({
                    "rule_id": "UNEXPECTED_STOP_MODERATE",
                    "name": "Unexpected Stop",
                    "weight": 16.0,
                    "observed_value": round(stop_s, 1),
                    "description": f"Stationary for {stop_s / 60:.1f} min during {journey_stage} stage.",
                })

        heading_deg = float(features.get("heading_change_deg", 0.0))
        speed_delta = float(features.get("speed_delta_mps", 0.0))
        if heading_deg >= 75.0 and speed_delta >= 4.0:
            score += 12.0
            triggered.append({
                "rule_id": "ERRATIC_MANEUVER",
                "name": "Abrupt Turn & Speed Change",
                "weight": 12.0,
                "observed_value": round(heading_deg, 1),
                "description": f"Sharp heading change ({heading_deg:.0f}°) with speed delta {speed_delta:.1f} m/s.",
            })

    # Non-GPS behavioral/check-in rules (remain active even during GPS loss)
    missed = int(features.get("missed_checkins_count", 0))
    if missed >= 2:
        score += 30.0
        triggered.append({
            "rule_id": "MISSED_CHECKIN_MULTIPLE",
            "name": "Multiple Missed Check-ins",
            "weight": 30.0,
            "observed_value": missed,
            "description": f"{missed} consecutive scheduled safety check-ins were missed.",
        })
    elif missed == 1:
        score += 18.0
        triggered.append({
            "rule_id": "MISSED_CHECKIN_SINGLE",
            "name": "Missed Safety Check-in",
            "weight": 18.0,
            "observed_value": missed,
            "description": "Scheduled safety check-in was missed.",
        })

    if features.get("confirmation_overdue", 0.0) >= 0.5:
        score += 14.0
        triggered.append({
            "rule_id": "CONFIRMATION_OVERDUE",
            "name": "Stage Confirmation Overdue",
            "weight": 14.0,
            "observed_value": 1,
            "description": f"Safety confirmation for stage {journey_stage} is overdue.",
        })

    dur_ratio = float(features.get("duration_deviation_ratio", 0.0))
    if dur_ratio >= 1.5:
        score += 12.0
        triggered.append({
            "rule_id": "DURATION_OVERRUN",
            "name": "Journey Duration Overrun",
            "weight": 12.0,
            "observed_value": round(dur_ratio, 2),
            "description": f"Elapsed journey time is {dur_ratio:.2f}x expected duration.",
        })

    return RuleEngineResult(
        rule_score=round(min(100.0, max(0.0, score)), 2),
        gps_reliability=gps_reliability,
        triggered_rules=triggered,
        gps_note=gps_note,
    )
