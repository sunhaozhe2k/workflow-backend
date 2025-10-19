"""FastAPI application entry point."""
from __future__ import annotations

import socketio
from fastapi import FastAPI

from .database import Base, engine
from .routers import workflow

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")
fastapi_app = FastAPI(title="Workflow Backend", version="0.1.0")
fastapi_app.include_router(workflow.router)
fastapi_app.state.sio = sio


@fastapi_app.on_event("startup")
async def on_startup() -> None:
    """Create database tables automatically in demo environments."""

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@sio.event
async def connect(sid, environ):  # type: ignore[override]
    """Handle incoming socket connections."""

    await sio.emit("connected", {"sid": sid})


@sio.event
async def disconnect(sid):  # type: ignore[override]
    """Handle client disconnect events."""

    await sio.emit("disconnected", {"sid": sid})


app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)
