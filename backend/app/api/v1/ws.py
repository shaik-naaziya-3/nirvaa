from __future__ import annotations

import uuid
from typing import Optional

import jwt
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.safety_session import SafetySession
from app.models.user import User
from app.realtime.ws_manager import ws_manager
from app.services.privacy_access_service import resolve_user_session_disclosure

router = APIRouter(tags=["WebSockets"])


async def _authenticate_ws(websocket: WebSocket, token: Optional[str], db: Session) -> Optional[User]:
    raw_token = token
    if not raw_token:
        # Support initial auth JSON message: {"type": "auth", "token": "..."}
        try:
            msg = await websocket.receive_json()
            if isinstance(msg, dict) and msg.get("type") == "auth":
                raw_token = str(msg.get("token", ""))
        except Exception:
            return None

    if not raw_token:
        return None

    try:
        claims = decode_token(raw_token, expected_type="access")
        user_id = uuid.UUID(str(claims["sub"]))
    except (jwt.PyJWTError, ValueError):
        return None

    user = db.get(User, user_id)
    if not user or not user.is_active:
        return None
    return user


@router.websocket("/ws/v1/sessions/{session_id}")
async def session_ws(
    websocket: WebSocket,
    session_id: uuid.UUID,
    token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> None:
    if token:
        user = await _authenticate_ws(websocket, token, db)
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Unauthorized")
            return
        session = db.get(SafetySession, session_id)
        if not session:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Session not found")
            return
        try:
            disclosure, _ = resolve_user_session_disclosure(db, session, user.id, record_log=False)
        except AuthorizationError:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Forbidden")
            return
        await websocket.accept()
    else:
        await websocket.accept()
        user = await _authenticate_ws(websocket, None, db)
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Unauthorized")
            return
        session = db.get(SafetySession, session_id)
        if not session:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Session not found")
            return
        try:
            disclosure, _ = resolve_user_session_disclosure(db, session, user.id, record_log=False)
        except AuthorizationError:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Forbidden")
            return

    client = await ws_manager.register(websocket, user.id, session_id=session_id)
    await websocket.send_json({
        "event": "ws.connected",
        "session_id": str(session_id),
        "disclosure_applied": disclosure,
    })

    try:
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await ws_manager.unregister(client)


@router.websocket("/ws/v1/notifications")
async def notifications_ws(
    websocket: WebSocket,
    token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> None:
    await websocket.accept()
    user = await _authenticate_ws(websocket, token, db)
    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Unauthorized")
        return

    client = await ws_manager.register(websocket, user.id, session_id=None)
    await websocket.send_json({"event": "ws.notifications_connected", "user_id": str(user.id)})
    try:
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await ws_manager.unregister(client)
