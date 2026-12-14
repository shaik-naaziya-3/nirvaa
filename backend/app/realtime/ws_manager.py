from __future__ import annotations

import asyncio
import uuid
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set

from fastapi import WebSocket
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError
from app.models.safety_session import SafetySession
from app.services.privacy_access_service import (
    redact_coordinates,
    resolve_user_session_disclosure,
)


@dataclass(eq=False)
class WsClient:
    websocket: WebSocket
    user_id: uuid.UUID
    session_id: Optional[uuid.UUID] = None


class WebSocketManager:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._session_clients: Dict[uuid.UUID, Set[WsClient]] = defaultdict(set)
        self._user_clients: Dict[uuid.UUID, Set[WsClient]] = defaultdict(set)

    async def register(
        self, websocket: WebSocket, user_id: uuid.UUID, session_id: Optional[uuid.UUID] = None
    ) -> WsClient:
        client = WsClient(websocket=websocket, user_id=user_id, session_id=session_id)
        async with self._lock:
            self._user_clients[user_id].add(client)
            if session_id is not None:
                self._session_clients[session_id].add(client)
        return client

    async def unregister(self, client: WsClient) -> None:
        async with self._lock:
            self._user_clients[client.user_id].discard(client)
            if not self._user_clients[client.user_id]:
                self._user_clients.pop(client.user_id, None)
            if client.session_id is not None:
                self._session_clients[client.session_id].discard(client)
                if not self._session_clients[client.session_id]:
                    self._session_clients.pop(client.session_id, None)

    async def connected_user_ids(self) -> Set[uuid.UUID]:
        async with self._lock:
            return set(self._user_clients.keys())

    async def broadcast_session_event(
        self,
        db: Session,
        session: SafetySession,
        event_type: str,
        payload: Dict[str, Any],
    ) -> Set[uuid.UUID]:
        """
        Privacy-filtered WebSocket broadcast.
        Each connected subscriber receives only the disclosure level authorized for them.
        """
        async with self._lock:
            targets = list(self._session_clients.get(session.id, set()))

        delivered_users: Set[uuid.UUID] = set()
        stale: List[WsClient] = []

        for client in targets:
            try:
                disclosure, _ = resolve_user_session_disclosure(
                    db, session, client.user_id, record_log=False
                )
            except AuthorizationError:
                continue

            if disclosure == "NONE":
                continue

            filtered_payload = self._filter_payload(payload, disclosure)
            message = {
                "event": event_type,
                "session_id": str(session.id),
                "disclosure_applied": disclosure,
                "disclosure_state": session.disclosure_state,
                "data": filtered_payload,
            }
            try:
                await client.websocket.send_json(message)
                delivered_users.add(client.user_id)
            except Exception:
                stale.append(client)

        for c in stale:
            await self.unregister(c)

        return delivered_users

    async def send_to_user(
        self, user_id: uuid.UUID, event_type: str, payload: Dict[str, Any]
    ) -> bool:
        async with self._lock:
            targets = list(self._user_clients.get(user_id, set()))
        if not targets:
            return False

        sent = False
        stale: List[WsClient] = []
        for client in targets:
            try:
                await client.websocket.send_json({"event": event_type, "data": payload})
                sent = True
            except Exception:
                stale.append(client)

        for c in stale:
            await self.unregister(c)
        return sent

    @staticmethod
    def _filter_payload(payload: Dict[str, Any], disclosure: str) -> Dict[str, Any]:
        filtered = dict(payload)
        if "latitude" in filtered or "longitude" in filtered:
            lat, lng = redact_coordinates(
                filtered.get("latitude"), filtered.get("longitude"), disclosure
            )
            filtered["latitude"] = lat
            filtered["longitude"] = lng
        if "triggered_lat" in filtered or "triggered_lng" in filtered:
            lat, lng = redact_coordinates(
                filtered.get("triggered_lat"), filtered.get("triggered_lng"), disclosure
            )
            filtered["triggered_lat"] = lat
            filtered["triggered_lng"] = lng
        if "gps_event" in filtered and isinstance(filtered["gps_event"], dict):
            ge = dict(filtered["gps_event"])
            lat, lng = redact_coordinates(ge.get("latitude"), ge.get("longitude"), disclosure)
            ge["latitude"] = lat
            ge["longitude"] = lng
            ge["disclosure_applied"] = disclosure
            filtered["gps_event"] = ge
        return filtered


ws_manager = WebSocketManager()
