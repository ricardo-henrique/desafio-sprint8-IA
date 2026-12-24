from collections.abc import AsyncGenerator

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ..core.config import get_settings


def create_database_engine(
    database_url: str,
) -> AsyncEngine:
    url = make_url(database_url)
    if url.drivername != "postgresql+asyncpg":
        raise ValueError("DATABASE_URL must use postgresql+asyncpg for Supabase")

    query = dict(url.query)
    ssl_mode = query.pop("sslmode", None)
    if ssl_mode and not query.get("ssl"):
        query["ssl"] = ssl_mode

    if query.get("ssl") not in {"require", "verify-ca", "verify-full"}:
        query["ssl"] = "require"
    url = url.set(query=query)

    return create_async_engine(
        url,
        pool_size=settings.database_pool_size,
        pool_timeout=settings.database_pool_timeout_seconds,
        pool_pre_ping=True,
    )


settings = get_settings()
engine = create_database_engine(settings.database_url)
session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with session_maker() as session:
        yield session
