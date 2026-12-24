import asyncio

from alembic import context
from sqlalchemy.engine import Connection

from backend import models as _models
from backend.core.config import get_settings
from backend.db.base import Base
from backend.db.session import create_database_engine

settings = get_settings()
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    settings.ensure_credentials_configured()
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    settings.ensure_credentials_configured()
    connectable = create_database_engine(settings.database_url)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
