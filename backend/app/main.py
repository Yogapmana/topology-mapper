"""FastAPI application entrypoint.

Mounts the REST routers under /api/v1 and the WebSocket endpoint at /ws.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import devices, export, history, scan, statistics, topology
from app.config import settings
from app.websocket.manager import manager as ws_manager

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("ntm")


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("%s v%s starting", settings.app_name, settings.app_version)
    yield
    log.info("%s shutting down", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- REST routers ---
api_prefix = "/api/v1"
app.include_router(devices.router, prefix=api_prefix)
app.include_router(scan.router, prefix=api_prefix)
app.include_router(topology.router, prefix=api_prefix)
app.include_router(history.router, prefix=api_prefix)
app.include_router(statistics.router, prefix=api_prefix)
app.include_router(export.router, prefix=api_prefix)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok", "version": settings.app_version}


@app.get("/", tags=["meta"])
def root() -> dict[str, str]:
    return {"app": settings.app_name, "docs": "/docs"}


# --- WebSocket ---
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws_manager.connect(ws)
    try:
        while True:
            # We don't expect client messages; keep the loop alive and discard input.
            await ws.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(ws)
    except Exception:  # pragma: no cover
        await ws_manager.disconnect(ws)
