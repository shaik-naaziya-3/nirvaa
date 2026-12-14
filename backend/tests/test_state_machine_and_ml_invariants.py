from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.services.ml_inference_service import ml_inference_service
from tests.conftest import auth_headers, register_and_login


def test_state_machine_exact_transitions(client: TestClient) -> None:
    user = register_and_login(client, "sm@example.com", "State Tester")
    tok = user["access_token"]

    sess = client.post(
        "/api/v1/sessions",
        headers=auth_headers(tok),
        json={
            "title": "State Machine Test",
            "origin_label": "Origin A",
            "destination_label": "Destination B",
            "origin_lat": 12.97,
            "origin_lng": 77.64,
            "destination_lat": 12.93,
            "destination_lng": 77.62,
            "planned_route": [[12.97, 77.64], [12.93, 77.62]],
            "expected_duration_minutes": 25,
            "checkin_interval_minutes": 10,
            "is_simulation_session": True,
        },
    ).json()
    sid = sess["id"]
    assert sess["journey_stage"] == "TRAVEL"
    assert sess["lifecycle_status"] == "CREATED"

    # Cannot advance stage before START
    bad_adv = client.post(
        f"/api/v1/sessions/{sid}/transition",
        headers=auth_headers(tok),
        json={"action": "ADVANCE_STAGE"},
    )
    assert bad_adv.status_code == 409

    # Start -> TRAVEL + ACTIVE
    r = client.post(
        f"/api/v1/sessions/{sid}/transition",
        headers=auth_headers(tok),
        json={"action": "START"},
    )
    assert r.status_code == 200
    assert r.json()["journey_stage"] == "TRAVEL"
    assert r.json()["lifecycle_status"] == "ACTIVE"

    # Cannot skip TRAVEL -> MEETUP
    skip = client.post(
        f"/api/v1/sessions/{sid}/transition",
        headers=auth_headers(tok),
        json={"action": "ADVANCE_STAGE", "target_stage": "MEETUP"},
    )
    assert skip.status_code == 409

    # Valid sequence: TRAVEL -> ARRIVAL -> MEETUP -> RETURN -> COMPLETED
    for expected_stage in ["ARRIVAL", "MEETUP", "RETURN", "COMPLETED"]:
        adv = client.post(
            f"/api/v1/sessions/{sid}/transition",
            headers=auth_headers(tok),
            json={"action": "ADVANCE_STAGE"},
        )
        assert adv.status_code == 200
        assert adv.json()["journey_stage"] == expected_stage

    assert adv.json()["lifecycle_status"] == "COMPLETED"


def test_missing_gps_reduces_confidence_without_inflating_danger(client: TestClient) -> None:
    user = register_and_login(client, "gpsloss@example.com", "GPS Tester")
    tok = user["access_token"]
    sess = client.post(
        "/api/v1/sessions",
        headers=auth_headers(tok),
        json={
            "title": "GPS Signal Loss Test",
            "origin_label": "Origin A",
            "destination_label": "Destination B",
            "origin_lat": 12.97,
            "origin_lng": 77.64,
            "destination_lat": 12.93,
            "destination_lng": 77.62,
            "planned_route": [[12.97, 77.64], [12.93, 77.62]],
            "expected_duration_minutes": 30,
            "checkin_interval_minutes": 10,
            "is_simulation_session": True,
        },
    ).json()
    sid = sess["id"]
    client.post(f"/api/v1/sessions/{sid}/transition", headers=auth_headers(tok), json={"action": "START"})

    # Baseline reliable GPS
    good = client.post(
        f"/api/v1/sessions/{sid}/gps",
        headers=auth_headers(tok),
        json={
            "client_event_id": "good-1",
            "latitude": 12.97,
            "longitude": 77.64,
            "accuracy_m": 8.0,
            "speed_mps": 9.0,
            "heading_deg": 45.0,
            "gps_available": True,
            "connectivity_status": "ONLINE",
            "is_simulated": True,
            "source": "SIMULATOR",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        },
    ).json()

    # Missing GPS signal
    lost = client.post(
        f"/api/v1/sessions/{sid}/gps",
        headers=auth_headers(tok),
        json={
            "client_event_id": "lost-1",
            "latitude": None,
            "longitude": None,
            "accuracy_m": 999.0,
            "speed_mps": 0.0,
            "heading_deg": 0.0,
            "gps_available": False,
            "connectivity_status": "ONLINE",
            "is_simulated": True,
            "source": "SIMULATOR",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        },
    ).json()

    assert lost["risk_assessment"]["gps_reliability"] < good["risk_assessment"]["gps_reliability"]
    assert lost["risk_assessment"]["model_confidence"] < good["risk_assessment"]["model_confidence"]
    assert lost["risk_assessment"]["risk_score"] <= 25.0
    assert lost["risk_assessment"]["risk_category"] == "LOW"
    assert lost["session_lifecycle_status"] == "ACTIVE"


def test_sos_independent_when_ml_model_unavailable(client: TestClient) -> None:
    user = register_and_login(client, "sos_indep@example.com", "SOS Tester")
    tok = user["access_token"]
    sess = client.post(
        "/api/v1/sessions",
        headers=auth_headers(tok),
        json={
            "title": "ML Unavailable Test",
            "origin_label": "Origin A",
            "destination_label": "Destination B",
            "origin_lat": 12.97,
            "origin_lng": 77.64,
            "destination_lat": 12.93,
            "destination_lng": 77.62,
            "planned_route": [[12.97, 77.64], [12.93, 77.62]],
            "expected_duration_minutes": 30,
            "checkin_interval_minutes": 10,
            "is_simulation_session": True,
        },
    ).json()
    sid = sess["id"]
    client.post(f"/api/v1/sessions/{sid}/transition", headers=auth_headers(tok), json={"action": "START"})

    # Simulate ML model outage
    orig_model = ml_inference_service._model
    orig_loaded = ml_inference_service._loaded
    try:
        ml_inference_service._model = None
        ml_inference_service._loaded = True

        # GPS ingestion still falls back gracefully to rule engine
        gps_res = client.post(
            f"/api/v1/sessions/{sid}/gps",
            headers=auth_headers(tok),
            json={
                "client_event_id": "ml-down-gps",
                "latitude": 12.97,
                "longitude": 77.64,
                "accuracy_m": 10.0,
                "speed_mps": 9.0,
                "heading_deg": 45.0,
                "gps_available": True,
                "connectivity_status": "ONLINE",
                "is_simulated": True,
                "source": "SIMULATOR",
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        assert gps_res.status_code == 200
        assert gps_res.json()["risk_assessment"]["ml_prediction"] == "UNAVAILABLE"

        # Manual SOS succeeds completely independently of ML!
        sos_res = client.post(
            "/api/v1/emergencies/sos",
            headers=auth_headers(tok),
            json={
                "session_id": sid,
                "trigger_type": "MANUAL_SOS",
                "is_discreet": False,
                "notes": "Triggered while ML model is unavailable",
            },
        )
        assert sos_res.status_code == 201
        assert sos_res.json()["ml_independent"] is True
        assert sos_res.json()["status"] == "ACTIVE"
    finally:
        ml_inference_service._model = orig_model
        ml_inference_service._loaded = orig_loaded
