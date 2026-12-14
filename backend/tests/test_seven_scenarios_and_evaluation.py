from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from ml.evaluate import evaluate_saved_model
from tests.conftest import auth_headers, register_and_login


def _setup_session(client: TestClient, tok: str, title: str) -> str:
    resp = client.post(
        "/api/v1/sessions",
        headers=auth_headers(tok),
        json={
            "title": title,
            "origin_label": "Origin",
            "destination_label": "Destination",
            "meetup_label": "Meetup Cafe",
            "origin_lat": 12.9784,
            "origin_lng": 77.6408,
            "destination_lat": 12.9352,
            "destination_lng": 77.6245,
            "planned_route": [
                [12.9784, 77.6408],
                [12.9676, 77.6367],
                [12.9568, 77.6326],
                [12.9460, 77.6285],
                [12.9352, 77.6245],
            ],
            "expected_duration_minutes": 30,
            "checkin_interval_minutes": 10,
            "is_simulation_session": True,
        },
    )
    assert resp.status_code == 201
    sid = resp.json()["id"]
    assert (
        client.post(
            f"/api/v1/sessions/{sid}/transition",
            headers=auth_headers(tok),
            json={"action": "START"},
        ).status_code
        == 200
    )
    return sid


def test_seven_documented_scenarios(client: TestClient) -> None:
    passenger = register_and_login(client, "scenarios_p@example.com", "Passenger")
    guardian = register_and_login(client, "scenarios_g@example.com", "Guardian")
    p_tok = passenger["access_token"]
    g_tok = guardian["access_token"]

    inv = client.post(
        "/api/v1/contacts",
        headers=auth_headers(p_tok),
        json={
            "contact_name": "Guardian",
            "contact_email": "scenarios_g@example.com",
            "relationship_label": "Parent",
            "can_view_live_location": True,
            "can_receive_sos": True,
            "priority_order": 1,
        },
    ).json()
    client.post(f"/api/v1/contacts/{inv['id']}/accept", headers=auth_headers(g_tok))

    # Scenario 1: Normal Ride
    s1 = _setup_session(client, p_tok, "1. Normal Ride")
    r1 = client.post(
        f"/api/v1/sessions/{s1}/gps",
        headers=auth_headers(p_tok),
        json={
            "client_event_id": "sc1-1",
            "latitude": 12.9676,
            "longitude": 77.6367,
            "accuracy_m": 10.0,
            "speed_mps": 10.0,
            "heading_deg": 195.0,
            "gps_available": True,
            "connectivity_status": "ONLINE",
            "is_simulated": True,
            "source": "SIMULATOR",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        },
    ).json()
    assert r1["risk_assessment"]["risk_category"] == "LOW"
    assert r1["session_lifecycle_status"] == "ACTIVE"

    # Scenario 2: Route Deviation (with detection latency measurement)
    s2 = _setup_session(client, p_tok, "2. Route Deviation")
    t0 = time.perf_counter()
    r2 = client.post(
        f"/api/v1/sessions/{s2}/gps",
        headers=auth_headers(p_tok),
        json={
            "client_event_id": "sc2-1",
            "latitude": 12.9890,  # ~1.2km off corridor
            "longitude": 77.6590,
            "accuracy_m": 10.0,
            "speed_mps": 14.0,
            "heading_deg": 80.0,
            "gps_available": True,
            "connectivity_status": "ONLINE",
            "is_simulated": True,
            "source": "SIMULATOR",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        },
    ).json()
    detection_latency_ms = (time.perf_counter() - t0) * 1000.0
    assert detection_latency_ms < 5000.0
    assert r2["risk_assessment"]["risk_score"] >= 30.0
    assert any(
        rule["rule_id"].startswith("ROUTE_DEVIATION")
        for rule in r2["risk_assessment"]["triggered_rules"]
    )

    # Scenario 3: Unexpected Long Stop
    s3 = _setup_session(client, p_tok, "3. Unexpected Long Stop")
    t_start = datetime.now(timezone.utc) - timedelta(minutes=8)
    client.post(
        f"/api/v1/sessions/{s3}/gps",
        headers=auth_headers(p_tok),
        json={
            "client_event_id": "sc3-1",
            "latitude": 12.9676,
            "longitude": 77.6367,
            "accuracy_m": 10.0,
            "speed_mps": 0.1,
            "heading_deg": 195.0,
            "gps_available": True,
            "connectivity_status": "ONLINE",
            "is_simulated": True,
            "source": "SIMULATOR",
            "recorded_at": t_start.isoformat(),
        },
    )
    r3 = client.post(
        f"/api/v1/sessions/{s3}/gps",
        headers=auth_headers(p_tok),
        json={
            "client_event_id": "sc3-2",
            "latitude": 12.9676,
            "longitude": 77.6367,
            "accuracy_m": 10.0,
            "speed_mps": 0.1,
            "heading_deg": 195.0,
            "gps_available": True,
            "connectivity_status": "ONLINE",
            "is_simulated": True,
            "source": "SIMULATOR",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        },
    ).json()
    assert r3["gps_event"]["stop_duration_s"] >= 360.0
    assert any(
        rule["rule_id"] == "UNEXPECTED_LONG_STOP_HIGH"
        for rule in r3["risk_assessment"]["triggered_rules"]
    )

    # Scenario 4: Missed Check-in
    s4 = _setup_session(client, p_tok, "4. Missed Check-in")
    r4 = client.post(
        f"/api/v1/sessions/{s4}/transition",
        headers=auth_headers(p_tok),
        json={"action": "MARK_MISSED_CHECKIN"},
    ).json()
    assert r4["lifecycle_status"] == "WARNING"
    assert r4["missed_checkins_count"] == 1

    # Scenario 5: Discreet Distress (with alert latency check)
    s5 = _setup_session(client, p_tok, "5. Discreet Distress")
    t_alert = time.perf_counter()
    r5 = client.post(
        "/api/v1/emergencies/sos",
        headers=auth_headers(p_tok),
        json={
            "session_id": s5,
            "trigger_type": "DISCREET_DISTRESS",
            "is_discreet": True,
            "notes": "Silent tap distress",
        },
    )
    alert_latency_ms = (time.perf_counter() - t_alert) * 1000.0
    assert r5.status_code == 201
    assert r5.json()["is_discreet"] is True
    assert alert_latency_ms < 5000.0
    g_notifs = client.get("/api/v1/notifications", headers=auth_headers(g_tok)).json()
    assert len(g_notifs) >= 1
    assert any(n["delivery_status"] in {"QUEUED", "SENT", "DELIVERED"} for n in g_notifs)

    # Scenario 6: Meetup Safety (TRAVEL -> ARRIVAL -> MEETUP -> RETURN -> COMPLETED)
    s6 = _setup_session(client, p_tok, "6. Meetup Safety")
    for stage in ["ARRIVAL", "MEETUP", "RETURN", "COMPLETED"]:
        assert (
            client.post(
                f"/api/v1/sessions/{s6}/transition",
                headers=auth_headers(p_tok),
                json={"action": "ADVANCE_STAGE"},
            ).json()["journey_stage"]
            == stage
        )
        if stage != "COMPLETED":
            assert (
                client.post(
                    f"/api/v1/sessions/{s6}/transition",
                    headers=auth_headers(p_tok),
                    json={"action": "CONFIRM_STAGE"},
                ).json()["confirmation_status"]
                == "CONFIRMED"
            )

    # Scenario 7: Connectivity Failure (Offline queue, idempotency, timestamp preservation)
    s7 = _setup_session(client, p_tok, "7. Connectivity Failure")
    orig_ts = (datetime.now(timezone.utc) - timedelta(minutes=3)).isoformat()
    sync_payload = {
        "events": [
            {
                "client_event_id": "offline-gps-1",
                "session_id": s7,
                "event_type": "GPS_EVENT",
                "original_timestamp": orig_ts,
                "payload": {
                    "latitude": 12.9676,
                    "longitude": 77.6367,
                    "accuracy_m": 15.0,
                    "speed_mps": 7.0,
                    "heading_deg": 180.0,
                    "gps_available": True,
                    "is_simulated": True,
                },
            },
            {
                "client_event_id": "offline-checkin-1",
                "session_id": s7,
                "event_type": "CHECKIN",
                "original_timestamp": datetime.now(timezone.utc).isoformat(),
                "payload": {"reason": "Queued offline check-in"},
            },
        ]
    }
    first_sync = client.post("/api/v1/offline/sync", headers=auth_headers(p_tok), json=sync_payload).json()
    assert first_sync["delivered_count"] == 2
    assert first_sync["duplicate_count"] == 0

    # Retry same batch -> must be idempotent!
    second_sync = client.post("/api/v1/offline/sync", headers=auth_headers(p_tok), json=sync_payload).json()
    assert second_sync["delivered_count"] == 0
    assert second_sync["duplicate_count"] == 2


def test_ml_model_evaluation_metrics() -> None:
    model_path = Path(__file__).resolve().parents[1] / "artifacts" / "models" / "rf_risk_model.joblib"
    metrics = evaluate_saved_model(model_path)
    assert metrics["accuracy"] >= 0.85
    assert metrics["precision_macro"] >= 0.85
    assert metrics["recall_macro"] >= 0.85
    assert metrics["f1_macro"] >= 0.85
    assert len(metrics["confusion_matrix"]) == 3
