"""Engine and session factory. DATABASE_URL selects PostgreSQL; default is SQLite."""

from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from db.models import Base


def make_sessionmaker(url: str | None = None) -> sessionmaker:
    url = url or os.environ.get("DATABASE_URL", "sqlite:///./sangama.db")
    kwargs: dict = {"future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if url in ("sqlite://", "sqlite:///:memory:"):
            kwargs["poolclass"] = StaticPool  # one shared in-memory DB for tests
    engine = create_engine(url, **kwargs)
    # Pilot: create_all. Production: Alembic migrations (db/migrations/).
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)
