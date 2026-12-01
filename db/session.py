"""Engine and session factory.

SANGAMA never creates a database. The operator provisions PostgreSQL and puts
its URL in ``DATABASE_URL`` (.env or secret manager); the schema is applied
with ``alembic upgrade head``. The app does not create or alter tables.

The only exception is the in-memory SQLite URL ``sqlite://`` used by unit
tests: it lives in process memory, writes no file, and vanishes with the test.
"""

from __future__ import annotations

import threading

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from common.config import ConfigError, settings
from db.models import Base

IN_MEMORY = ("sqlite://", "sqlite:///:memory:")


def make_engine(url: str | None = None) -> Engine:
    url = url or settings().database_url
    if not url:
        raise ConfigError("DATABASE_URL is not set. Put your PostgreSQL URL in .env, e.g. "
                          "DATABASE_URL=postgresql+psycopg://user:pass@host:5432/sangama")
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    if url.startswith("sqlite") and url not in IN_MEMORY:
        raise ConfigError("file-based SQLite is not supported; use PostgreSQL (or sqlite:// in unit tests)")
    if url in IN_MEMORY:
        engine = create_engine(url, connect_args={"check_same_thread": False}, poolclass=StaticPool)

        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _):  # enforce FOREIGN KEY constraints like PostgreSQL does
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

        return engine
    return create_engine(url, pool_pre_ping=True, pool_size=10, max_overflow=20, pool_timeout=10,
                         connect_args={"options": "-c statement_timeout=5000 -c lock_timeout=3000"})


class SerializedSession(Session):
    """In-memory SQLite shares ONE connection across threads (StaticPool), so concurrent
    sessions would interleave transactions on it (found by the load test: duplicate audit
    seq and cross-request rollbacks). SQLite allows one writer anyway, so each session holds
    a process-wide re-entrant lock from creation to close. PostgreSQL never uses this."""

    _lock = threading.RLock()

    def __init__(self, *a, **kw):
        SerializedSession._lock.acquire()
        self._holding = True
        try:
            super().__init__(*a, **kw)
        except Exception:
            self._release()
            raise

    def _release(self) -> None:
        if getattr(self, "_holding", False):
            self._holding = False
            SerializedSession._lock.release()

    def close(self) -> None:
        try:
            super().close()
        finally:
            self._release()


def make_sessionmaker(url: str | None = None) -> sessionmaker:
    engine = make_engine(url)
    if engine.dialect.name == "sqlite":  # only in-memory SQLite is accepted (see make_engine)
        Base.metadata.create_all(engine)  # throwaway in-memory schema for unit tests only
        return sessionmaker(bind=engine, expire_on_commit=False, class_=SerializedSession)
    return sessionmaker(bind=engine, expire_on_commit=False)
