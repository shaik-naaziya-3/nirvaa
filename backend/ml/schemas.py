from __future__ import annotations

from typing import Dict, List

FEATURE_NAMES: List[str] = [
    "route_deviation_m",
    "stop_duration_s",
    "missed_checkins_count",
    "duration_deviation_ratio",
    "speed_mps",
    "speed_delta_mps",
    "heading_change_deg",
    "gps_accuracy_m",
    "gps_available",
    "signal_loss_duration_s",
    "journey_stage_code",
    "confirmation_pending",
    "confirmation_overdue",
]

CLASS_LABELS: Dict[int, str] = {
    0: "SAFE",
    1: "MODERATE_RISK",
    2: "HIGH_RISK",
}

STAGE_TO_CODE: Dict[str, float] = {
    "TRAVEL": 0.0,
    "ARRIVAL": 1.0,
    "MEETUP": 2.0,
    "RETURN": 3.0,
    "COMPLETED": 4.0,
}
