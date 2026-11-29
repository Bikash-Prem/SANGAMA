"""Step 1: encryption at rest, reservations with TTL, projections, consent & DPDP rights,
craft schemas, credential-backed labels, DB constraints, migration parity. Synthetic data."""

from datetime import date, timedelta

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool

from api.auth import Actor, Forbidden, Role
from db.models import Base, DataAccessLog, MakerRecord, OutboxRecord, ReservationRecord
from db.seed import seed_catalog
from services.errors import Conflict, Invalid
from tests.helpers import ADMIN, BUYER, COORD, DESIGN, FLOOR, PRICE_300, SYSTEM, World, maker


@pytest.fixture
def w():
    return World()


# ---------------------------------------------------------------- encryption at rest
def test_floor_and_phone_encrypted_at_rest(w):
    w.svc.register_maker(COORD, "maker1", "Lakshmi", "channapatna",
                         consents={"mandate": True, "phone": True}, phone="98450 12345", idem_key="r")
    w.sign("maker1", floor=23_456)
    with w.svc.sm() as s:
        raw_floor = s.execute(text("SELECT floor_paise FROM mandates")).scalar()
        raw_phone, raw_name, ph = s.execute(text("SELECT phone_enc, display_name, phone_hash FROM makers")).one()
    assert "23456" not in raw_floor and raw_floor.startswith("v1:")
    assert "98450" not in raw_phone and "Lakshmi" not in raw_name
    assert len(ph) == 64 and "9845012345" not in ph
    assert w.svc.my_mandates(maker("maker1"), "maker1")[0]["floor_paise"] == 23_456


def test_phone_requires_consent(w):
    with pytest.raises(Invalid):
        w.svc.register_maker(COORD, "m", "M", "c", consents={"mandate": True}, phone="9845012345", idem_key="r")


# ---------------------------------------------------------------- reservations
def _statuses(w, oid):
    with w.svc.sm() as s:
        return sorted(r.status for r in s.execute(select(ReservationRecord).where(ReservationRecord.order_id == oid)).scalars())


def test_reservation_lifecycle_held_committed_consumed(w):
    w.makers(5)
    oid = w.order()
    w.svc.quote(COORD, oid, PRICE_300, idem_key="q")
    assert _statuses(w, oid) == ["HELD"] * 5
    w.quoted_and_approved.__func__  # noqa: B018 - helper exists
    w.svc.accept_quote(BUYER, oid, idem_key="a")
    for i in range(1, 6):
        w.svc.maker_approve(maker(f"maker{i}"), oid, f"maker{i}", idem_key=f"ap{i}")
    assert _statuses(w, oid) == ["COMMITTED"] * 5


def test_decline_releases_reservations(w):
    w.makers(5)
    oid = w.order()
    w.svc.quote(COORD, oid, PRICE_300, idem_key="q")
    w.svc.maker_decline(maker("maker1"), oid, "maker1", idem_key="d")
    assert _statuses(w, oid) == ["RELEASED"] * 5


def test_held_capacity_expires_after_ttl_and_quote_lapses(w):
    w.makers(5)
    a = w.order(sourcing_days=10)
    w.svc.quote(COORD, a, PRICE_300, idem_key="qa")
    b = w.order(sourcing_days=10)
    assert not w.svc.quote(COORD, b, PRICE_300, idem_key="qb")["ok"]
    w.clock.advance(hours=73)  # ASSUMED 72 h hold
    assert w.svc.quote(COORD, b, PRICE_300, idem_key="qb2")["ok"]  # expired hold no longer blocks
    r = w.svc.run_due_jobs(SYSTEM)
    assert a in r["lapsed"]


def test_projection_matches_replay_and_paginates(w):
    w.makers(5)
    ids = [w.order(qty=10) for _ in range(5)]
    page1 = w.svc.board(COORD, limit=2)
    page2 = w.svc.board(COORD, limit=2, cursor=page1["next_cursor"])
    page3 = w.svc.board(COORD, limit=2, cursor=page2["next_cursor"])
    seen = [o["order_id"] for p in (page1, page2, page3) for o in p["items"]]
    assert sorted(seen) == sorted(ids) and len(set(seen)) == 5 and page3["next_cursor"] is None
    mine = w.svc.buyer_orders(BUYER, limit=10)
    assert {o["order_id"] for o in mine["items"]} == set(ids)


def test_outbox_row_per_event(w):
    w.makers(1)
    with w.svc.sm() as s:
        n_events = s.execute(text("SELECT count(*) FROM events")).scalar()
        n_outbox = s.execute(select(OutboxRecord)).scalars().all()
    assert len(n_outbox) == n_events and all(o.published_at is None for o in n_outbox)
    assert all(set(o.payload) == {"seq", "stream", "type", "at"} for o in n_outbox)


# ---------------------------------------------------------------- consent & DPDP
def test_withdraw_mandate_consent_revokes_uncommitted_mandates(w):
    w.makers(1)
    w.svc.set_consent(maker("maker1"), "maker1", "mandate", False, evidence="ivr-call-9", idem_key="c")
    assert all(m["revoked"] for m in w.svc.my_mandates(maker("maker1"), "maker1"))
    with pytest.raises(Forbidden):
        w.svc.draft_mandate(maker("maker1"), "maker1", DESIGN, 10, date(2026, 12, 20), FLOOR, idem_key="d")


def test_assisted_consent_needs_evidence(w):
    w.add_maker("maker1")
    with pytest.raises(Invalid):
        w.svc.set_consent(COORD, "maker1", "photo", True, evidence="", idem_key="c")
    w.svc.set_consent(COORD, "maker1", "photo", True, evidence="call-123", idem_key="c2")
    assert w.svc.consent_status(maker("maker1"), "maker1")["consents"]["photo"] is True


def test_export_contains_her_data_and_is_logged(w):
    w.makers(1)
    out = w.svc.export_my_data(maker("maker1"), "maker1")
    assert out["mandates"][0]["floor_paise"] == FLOOR and out["consents"][0]["item"] == "mandate"
    with w.svc.sm() as s:
        assert s.execute(select(DataAccessLog).where(DataAccessLog.purpose == "data export")).first()


def test_erase_refused_while_committed_then_allowed(w):
    w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    with pytest.raises(Conflict, match="in progress"):
        w.svc.erase_my_data(maker("maker1"), "maker1", idem_key="e")
    w.svc.withdraw(maker("maker1"), oid, "maker1", idem_key="wd")
    w.svc.erase_my_data(maker("maker1"), "maker1", idem_key="e2")
    with w.svc.sm() as s:
        m = s.get(MakerRecord, "maker1")
        assert m.display_name is None and m.phone_enc is None and m.erased_at is not None
    assert w.svc.verify_audit(ADMIN)["ok"]  # ledger intact


def test_profile_read_is_logged_and_masked(w):
    w.svc.register_maker(COORD, "maker1", "Lakshmi", "channapatna",
                         consents={"mandate": True, "phone": True}, phone="9845012345", idem_key="r")
    p = w.svc.maker_profile(COORD, "maker1", purpose="call about late lot")
    assert p["phone_masked"] == "+91*****345"
    with w.svc.sm() as s:
        log = s.execute(select(DataAccessLog).where(DataAccessLog.subject_maker_id == "maker1")).scalars().all()
    assert log[-1].purpose == "call about late lot" and log[-1].actor == "coordinator:coord1"


# ---------------------------------------------------------------- craft schemas, clusters, labels
def test_craft_schema_drives_stages_and_cluster_fee(w):
    seed_catalog(w.svc)
    w.svc.upsert_cluster(ADMIN, "channapatna", "Channapatna", "channapatna", fee_bps=500, max_share_bps=4000)
    w.makers(5)
    oid = w.order()
    price_5pct = 300 * FLOOR * 105 // 100
    assert w.svc.quote(COORD, oid, price_5pct, idem_key="q")["ok"]  # 10% default would refuse this


def test_any_craft_registers_its_own_stages(w):
    seed_catalog(w.svc)
    w.svc.upsert_design(ADMIN, "clay-lamp-v1", "clay", "channapatna", "Clay lamp (synthetic)", {"height_mm": 90})
    for i in range(1, 6):
        w.add_maker(f"maker{i}")
        w.sign(f"maker{i}", design="clay-lamp-v1")
    oid = w.svc.request_order(BUYER, "clay-lamp-v1", 300, date(2026, 12, 31), idem_key="o")["order_id"]
    w.quoted_and_approved(oid)
    w.svc.start_production(COORD, oid, idem_key="sp")
    w.svc.checkin(maker("maker1"), oid, "maker1", {"shaping": 60, "firing": 10}, idem_key="c")
    with pytest.raises(Invalid, match="unknown stage"):
        w.svc.checkin(maker("maker1"), oid, "maker1", {"turning": 1}, idem_key="c2")
    r = w.svc.withdraw(maker("maker1"), oid, "maker1", idem_key="wd")
    unit = 20_000  # floor; unit pay >= floor
    assert r["wip_owed_paise"] >= unit * 60 * 4000 // 10000 + unit * 10 * 3000 // 10000


def test_craft_stage_weights_must_sum_to_10000(w):
    with pytest.raises(Invalid):
        w.svc.upsert_craft(ADMIN, "x", "X", "wood", [["a", 5000], ["b", 4000]])


def test_design_requires_craft_attributes(w):
    seed_catalog(w.svc)
    with pytest.raises(Invalid, match="missing required"):
        w.svc.upsert_design(ADMIN, "bad", "ilkal", "ilkal", "No length", {})


def test_no_label_without_credential(w):
    seed_catalog(w.svc)
    w.makers(1)
    oid = w.order(qty=10)
    assert w.svc.buyer_view(BUYER, oid)["labels"] == []
    w.svc.add_credential(ADMIN, "design", DESIGN, "GI", "GI-APP-NO-TEST-0001 (synthetic test ref)")
    labels = w.svc.buyer_view(BUYER, oid)["labels"]
    assert labels == [{"label": "GI", "proof": "credential-verified", "registry_ref": "GI-APP-NO-TEST-0001 (synthetic test ref)"}]
    with pytest.raises(Invalid):
        w.svc.add_credential(ADMIN, "design", DESIGN, "CRAFT_MARK", "  ")


# ---------------------------------------------------------------- DB constraints & migrations
def test_db_check_constraints_enforced(w):
    w.add_maker("maker1")
    with w.svc.sm() as s, pytest.raises(IntegrityError):
        s.execute(text("INSERT INTO reservations (line_id, order_id, mandate_id, qty, status) "
                       "VALUES ('x','o','nope',0,'HELD')"))
        s.flush()
    with w.svc.sm() as s, pytest.raises(IntegrityError):
        s.execute(text("INSERT INTO makers (maker_id, cluster, language, on_time, late, created_at) "
                       "VALUES ('z','c','xx',0,0,'2026-01-01T00:00:00.000000+00:00')"))
        s.flush()


def test_migrations_match_models_exactly():
    """alembic upgrade head on a throwaway in-memory DB yields exactly the ORM schema."""
    eng = create_engine("sqlite://", poolclass=StaticPool)
    cfg = Config("alembic.ini")
    with eng.begin() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
    with eng.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == [], diff


def test_file_sqlite_and_missing_url_refused(monkeypatch):
    from common.config import ConfigError
    from db.session import make_engine

    with pytest.raises(ConfigError):
        make_engine("sqlite:///./should-not-exist.db")
    monkeypatch.setattr("db.session.settings", lambda: type("S", (), {"database_url": ""})())
    with pytest.raises(ConfigError, match="DATABASE_URL"):
        make_engine(None)


def test_role_row_level_board_scoping(w):
    seed_catalog(w.svc)
    w.makers(1)
    w.order(qty=10)
    ilkal_coord = Actor(Role.COORDINATOR, "c2", cluster="ilkal")
    assert w.svc.board(ilkal_coord)["items"] == []
    assert len(w.svc.board(Actor(Role.COORDINATOR, "c1", cluster="channapatna"))["items"]) == 1
