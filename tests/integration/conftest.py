"""Integration test fixtures backed by a real PostgreSQL database.

These tests are skipped when no PostgreSQL is reachable so that pure-unit
runs don't require external infrastructure. In CI / docker-compose the
database is available and they will execute.
"""

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app


def _has_postgres() -> bool:
    import asyncio
    import socket

    settings = get_settings()
    url = settings.database_url
    # postgresql+asyncpg://user:pass@host:port/db
    try:
        host_port = url.split("@", 1)[1].split("/", 1)[0]
        host, _, port = host_port.partition(":")
        port_num = int(port or "5432")
    except (IndexError, ValueError):
        return False

    async def _probe() -> bool:
        try:
            fut = asyncio.open_connection(host, port_num)
            reader, writer = await asyncio.wait_for(fut, timeout=1.0)
            writer.close()
            try:
                await writer.wait_closed()
            except (BrokenPipeError, ConnectionResetError):
                pass
            return True
        except (TimeoutError, OSError, socket.gaierror):
            return False

    try:
        return asyncio.run(_probe())
    except RuntimeError:
        return False


_PG_AVAILABLE = _has_postgres()


def pytest_collection_modifyitems(config, items) -> None:  # noqa: ARG001
    """Skip integration tests when PostgreSQL is not reachable."""
    if _PG_AVAILABLE:
        return
    skip = pytest.mark.skip(reason="PostgreSQL is not reachable; integration tests skipped")
    for item in items:
        if "tests/integration/" in str(item.fspath):
            item.add_marker(skip)


@pytest_asyncio.fixture
async def _engine():
    settings = get_settings()
    engine = create_async_engine(settings.database_url, future=True, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(_engine) -> AsyncIterator[AsyncSession]:
    sessionmaker = async_sessionmaker(_engine, expire_on_commit=False, class_=AsyncSession)
    async with sessionmaker() as session:
        yield session


@pytest_asyncio.fixture
async def client(_engine) -> AsyncIterator[AsyncClient]:
    sessionmaker = async_sessionmaker(_engine, expire_on_commit=False, class_=AsyncSession)

    async def _override_get_db() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
