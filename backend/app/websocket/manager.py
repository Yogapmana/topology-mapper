"""WebSocket connection manager.

A single shared instance is mounted on the FastAPI app. Scan events are
broadcast to every connected dashboard client as JSON ``{"type", "data"}``.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import WebSocket

log = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        self._active: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._active.add(ws)
        log.info("WS client connected (%d total)", len(self._active))

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._active.discard(ws)
        log.info("WS client disconnected (%d total)", len(self._active))

    @property
    def client_count(self) -> int:
        return len(self._active)

    async def broadcast(self, event_type: str, data: dict[str, Any]) -> None:
        """Send a typed event to every connected client."""
        if not self._active:
            return
        message = json.dumps({"type": event_type, "data": data})
        dead: list[WebSocket] = []
        async with self._lock:
            targets = list(self._active)
        for ws in targets:
            try:
                await ws.send_text(message)
            except Exception:  # client gone
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._active.discard(ws)


# Module-level singleton used by scan_service and the WS endpoint.
manager = ConnectionManager()
