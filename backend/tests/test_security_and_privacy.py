from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketDisconnect

from app.models.temporary_access_token import TemporaryAccessToken
from tests.conftest import auth_headers, register_and_login


def _create_started_session(client: TestClient, token: str) -> dict:
    resp = client.post(
        "/api/v1/sessions",
        headers=auth_headers(token),
        json={
            "title": "Evening Ride",
            "origin_label": "Office",
            "destination_label": "Home",
            "origin_lat": 12.978412,
            "origin_lng": 77.640821,
            "destination_lat": 12.935211,
            "destination_lng": 77.624512,
            "planned_route": [
                [12.978412, 77.640821],
                [12.956811, 77.632666],
                [12.935211, 77.624512],
            ],
            "expected_duration_minutes": 30,
            "checkin_interval_minutes": 10,
            "is_simulation_session": True,
        },
    )
    assert resp.status_code == 201, resp.text
    sid = resp.json()["id"]
    start_resp = client.post(
        f"/api/v1/sessions/{sid}/transition",
        headers=auth_headers(token),
        json={"action": "START"},
    )
    assert start_resp.status_code == 200
    return start_resp.json()


def test_auth_privacy_and_disclosure_levels(
    client: TestClient, db_session: Session
) -> None:
    passenger = register_and_login(client, "passenger@example.com", "Aarohi")
    contact = register_and_login(client, "guardian@example.com", "Meera")
    stranger = register_and_login(client, "stranger@example.com", "Stranger")

    p_tok = passenger["access_token"]
    c_tok = contact["access_token"]
    s_tok = stranger["access_token"]

    # Invite & accept trusted contact
    inv = client.post(
        "/api/v1/contacts",
        headers=auth_headers(p_tok),
        json={
            "contact_name": "Meera",
            "contact_email": "guardian@example.com",
            "relationship_label": "Sister",
            "can_view_live_location": True,
            "can_receive_sos": True,
            "priority_order": 1,
        },
    )
    assert inv.status_code == 201
    contact_id = inv.json()["id"]

    # Before acceptance, guardian is denied
    session = _create_started_session(client, p_tok)
    sid = session["id"]
    assert client.get(f"/api/v1/sessions/{sid}", headers=auth_headers(c_tok)).status_code == 403

    # Accept invitation
    assert client.post(f"/api/v1/contacts/{contact_id}/accept", headers=auth_headers(c_tok)).status_code == 200

    # Stranger is always denied
    assert client.get(f"/api/v1/sessions/{sid}", headers=auth_headers(s_tok)).status_code == 403

    # Submit exact GPS point
    gps_resp = client.post(
        f"/api/v1/sessions/{sid}/gps",
        headers=auth_headers(p_tok),
        json={
            "client_event_id": "gps-priv-1",
            "latitude": 12.978412,
            "longitude": 77.640821,
            "accuracy_m": 10.0,
            "speed_mps": 8.5,
            "heading_deg": 45.0,
            "gps_available": True,
            "connectivity_status": "ONLINE",
            "is_simulated": True,
            "source": "SIMULATOR",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert gps_resp.status_code == 200

    # 1. NORMAL state: default normal_disclosure_level is STATUS_ONLY -> coordinates withheld!
    c_view_normal = client.get(f"/api/v1/sessions/{sid}/gps", headers=auth_headers(c_tok))
    assert c_view_normal.status_code == 200
    assert c_view_normal.json() == []

    # 2. WARNING state: default warning_disclosure_level is APPROXIMATE -> coarsened coordinates!
    client.post(
        f"/api/v1/sessions/{sid}/transition",
        headers=auth_headers(p_tok),
        json={"action": "MARK_MISSED_CHECKIN"},
    )
    c_view_warn = client.get(f"/api/v1/sessions/{sid}/gps", headers=auth_headers(c_tok))
    assert c_view_warn.status_code == 200
    warn_pt = c_view_warn.json()[0]
    assert warn_pt["disclosure_applied"] == "APPROXIMATE"
    assert warn_pt["latitude"] == 12.98  # Rounded to 2 decimal places
    assert warn_pt["longitude"] == 77.64

    # 3. EMERGENCY state: default emergency_disclosure_level is EXACT -> exact coordinates!
    sos = client.post(
        "/api/v1/emergencies/sos",
        headers=auth_headers(p_tok),
        json={
            "session_id": sid,
            "trigger_type": "MANUAL_SOS",
            "is_discreet": False,
        },
    )
    assert sos.status_code == 201
    c_view_emg = client.get(f"/api/v1/sessions/{sid}/gps", headers=auth_headers(c_tok))
    emg_pt = c_view_emg.json()[0]
    assert emg_pt["disclosure_applied"] == "EXACT"
    assert emg_pt["latitude"] == 12.978412

    # 4. Temporary share token: stored ONLY as hash, enforced expiry/revocation
    tok_resp = client.post(
        "/api/v1/share-tokens",
        headers=auth_headers(p_tok),
        json={
            "session_id": sid,
            "label": "Guardian Temp Link",
            "expires_in_minutes": 30,
            "max_disclosure_level": "APPROXIMATE",
        },
    )
    assert tok_resp.status_code == 201
    raw_share_token = tok_resp.json()["share_token"]
    token_id = tok_resp.json()["id"]

    # Ensure raw token is NOT in DB
    db_row = db_session.scalar(select(TemporaryAccessToken))
    assert db_row is not None
    assert db_row.token_hash != raw_share_token

    # Share view succeeds & caps disclosure at APPROXIMATE even during EMERGENCY
    share_view = client.get(f"/api/v1/share/{raw_share_token}")
    assert share_view.status_code == 200
    assert share_view.json()["disclosure_applied"] == "APPROXIMATE"
    assert share_view.json()["latest_location"]["latitude"] == 12.98

    # Revoke token -> subsequent access returns 403
    assert (
        client.post(f"/api/v1/share-tokens/{token_id}/revoke", headers=auth_headers(p_tok)).status_code
        == 200
    )
    assert client.get(f"/api/v1/share/{raw_share_token}").status_code == 403

    # Expired token test
    tok_exp = client.post(
        "/api/v1/share-tokens",
        headers=auth_headers(p_tok),
        json={
            "session_id": sid,
            "label": "Expiring Link",
            "expires_in_minutes": 10,
            "max_disclosure_level": "POLICY_BASED",
        },
    ).json()
    exp_row = db_session.get(TemporaryAccessToken, uuid.UUID(tok_exp["id"]))
    assert exp_row is not None
    exp_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()
    assert client.get(f"/api/v1/share/{tok_exp['share_token']}").status_code == 403

    # Access audit logs must contain entries
    logs = client.get("/api/v1/privacy/access-logs", headers=auth_headers(p_tok))
    assert logs.status_code == 200
    assert len(logs.json()) >= 4

    # Purge locations works
    purge = client.post(
        f"/api/v1/privacy/purge-locations?session_id={sid}",
        headers=auth_headers(p_tok),
    )
    assert purge.status_code == 200
    assert purge.json()["deleted_gps_events"] == 1


def test_websocket_auth_and_privacy_filtering(client: TestClient) -> None:
    passenger = register_and_login(client, "ws_p@example.com", "Passenger")
    stranger = register_and_login(client, "ws_s@example.com", "Stranger")
    sess = _create_started_session(client, passenger["access_token"])
    sid = sess["id"]

    # Unauthenticated WS rejected
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/ws/v1/sessions/{sid}?token=invalid"):
            pass

    # Unauthorized stranger WS rejected
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            f"/ws/v1/sessions/{sid}?token={stranger['access_token']}"
        ):
            pass

    # Authorized owner connects cleanly
    with client.websocket_connect(
        f"/ws/v1/sessions/{sid}?token={passenger['access_token']}"
    ) as ws:
        msg = ws.receive_json()
        assert msg["event"] == "ws.connected"
        assert msg["disclosure_applied"] == "EXACT"
