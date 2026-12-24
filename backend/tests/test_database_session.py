import pytest

from backend.db.session import create_database_engine


@pytest.mark.asyncio
async def test_supabase_database_engine_requires_ssl() -> None:
    engine = create_database_engine(
        "postgresql+asyncpg://postgres:password@db.project.supabase.co:5432/postgres"
    )
    try:
        assert engine.url.query["ssl"] == "require"
        connect_args = engine.sync_engine.dialect.create_connect_args(engine.url)[1]
        assert connect_args["ssl"] == "require"
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_supabase_sslmode_is_normalized_for_asyncpg() -> None:
    engine = create_database_engine(
        "postgresql+asyncpg://postgres:password@db.project.supabase.co:5432/postgres"
        "?sslmode=verify-full"
    )
    try:
        assert engine.url.query["ssl"] == "verify-full"
        assert "sslmode" not in engine.url.query
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_supabase_pooler_requires_ssl() -> None:
    engine = create_database_engine(
        "postgresql+asyncpg://postgres:password@aws-0-region.pooler.supabase.com:5432/postgres"
    )
    try:
        assert engine.url.query["ssl"] == "require"
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_database_engine_always_requires_ssl() -> None:
    engine = create_database_engine(
        "postgresql+asyncpg://postgres:password@db.example.net:5432/postgres",
    )
    try:
        assert engine.url.query["ssl"] == "require"
    finally:
        await engine.dispose()
