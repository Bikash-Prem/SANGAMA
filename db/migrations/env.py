"""Alembic environment. Uses DATABASE_URL from the environment / .env (never hard-coded)."""

from __future__ import annotations

from alembic import context
from sqlalchemy import pool

from db.models import Base
from db.session import make_engine

target_metadata = Base.metadata


def run_offline() -> None:
    from common.config import settings

    context.configure(url=context.config.attributes.get("url") or settings().database_url,
                      target_metadata=target_metadata, literal_binds=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    connection = context.config.attributes.get("connection")
    if connection is not None:  # supplied by tests / programmatic callers
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True,
                          render_as_batch=connection.dialect.name == "sqlite")
        with context.begin_transaction():
            context.run_migrations()
        return
    engine = make_engine(context.config.attributes.get("url"))
    engine.pool = pool.NullPool(engine.pool._creator) if hasattr(engine.pool, "_creator") else engine.pool
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
