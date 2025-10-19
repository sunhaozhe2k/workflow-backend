"""Database configuration and session management for the workflow service."""
from __future__ import annotations

import os
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://user:pass@localhost:5432/workflow",
)


def _create_engine() -> AsyncEngine:
    """Create the async SQLAlchemy engine.

    Using an async engine keeps the FastAPI application responsive while
    performing database operations.
    """

    return create_async_engine(DATABASE_URL, echo=False, future=True)


engine: AsyncEngine = _create_engine()
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency that provides a database session."""

    async with SessionLocal() as session:
        yield session
