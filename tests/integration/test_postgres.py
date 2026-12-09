"""PostgreSQL integration tests. Opt-in: they run only when TEST_DATABASE_URL points at a
DEDICATED, EMPTY test database that you created. They apply migrations to it and
truncate nothing outside the SANGAMA schema. Never point this at production.

    TEST_DATABASE_URL=postgresql+psycopg://user:pass@host:5432/sangama_test pytest tests/integration
"""

from __future__ import annotations

import os
import threading
from datetime import date, datetime, timezone

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from adapters.payments_sandbox import SandboxPayments
from db.session import make_engine
from services import FakeClock, Sangama
from tests.helpers import BUYER, COORD, DESIGN, FLOOR, KEY, PRICE_300, maker

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="set TEST_DATABASE_URL to a dedicated test PostgreSQL database")


@pytest.fixture(scope="module")
def engine():
    eng = make_engine(URL)
    cfg = Config("alembic.ini")
    cfg.attributes["url"] = URL
    command.upgrade(cfg, "head")
    yield eng
    eng.dispose()


@pytest.fixture
def svc(engine):
    with engine.begin() as c:
        tables = [r[0] for r in c.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename <> 'alembic_version'"))]
        c.execute(text("ALTER TABLE events DISABLE TRIGGER USER"))
        c.execute(text(f"TRUNCATE {', '.join(tables)} CASCADE"))
        c.execute(text("ALTER TABLE events ENABLE TRIGGER USER"))
    clock = FakeClock(datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc))
    return Sangama(sessionmaker(bind=engine, expire_on_commit=False), KEY, SandboxPayments(), clock)


def _five(svc):
    for i in range(1, 6):
        mid = f"maker{i}"
        svc.register_maker(COORD, mid, mid, "channapatna", consents={"mandate": True}, idem_key=f"r{i}")
        d = svc.draft_mandate(maker(mid), mid, DESIGN, 60, date(2026, 12, 20), FLOOR, idem_key=f"d{i}")
        svc.confirm_mandate(maker(mid), d["draft_id"], "1", f"call{i}", idem_key=f"c{i}")


def test_concurrent_quotes_never_double_sell(svc):
    _five(svc)
    a = svc.request_order(BUYER, DESIGN, 300, date(2026, 12, 31), idem_key="a")["order_id"]
    b = svc.request_order(BUYER, DESIGN, 300, date(2026, 12, 31), idem_key="b")["order_id"]
    results: dict[str, dict] = {}
    barrier = threading.Barrier(2)

    def go(oid):
        barrier.wait()
        results[oid] = svc.quote(COORD, oid, PRICE_300, idem_key=f"q-{oid}")

    ts = [threading.Thread(target=go, args=(o,)) for o in (a, b)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(r["ok"] for r in results.values()) == [False, True]


def test_database_refuses_event_update_and_delete(svc, engine):
    _five(svc)
    from sqlalchemy.exc import DBAPIError

    with engine.begin() as c, pytest.raises(DBAPIError, match="append-only"):
        c.execute(text("UPDATE events SET type='X' WHERE seq=1"))
    with engine.begin() as c, pytest.raises(DBAPIError, match="append-only"):
        c.execute(text("DELETE FROM events WHERE seq=1"))


def test_check_constraints_in_postgres(svc, engine):
    from sqlalchemy.exc import IntegrityError

    with engine.begin() as c, pytest.raises(IntegrityError):
        c.execute(text("INSERT INTO clusters (cluster_id, name, craft_id, fee_bps, max_share_bps) "
                       "VALUES ('x','x','nope',99999,1)"))
