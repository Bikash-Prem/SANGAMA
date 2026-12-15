"""Advance payment (SIMULATED test money): fixed rules, the ledger, roles and the end of an order."""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from api.auth import Actor, Forbidden, Role
from api.service import Conflict, Invalid, NotFound
from core import advance as rules
from db.models import AdvanceEntry, EventRecord
from tests.helpers import ADMIN, BUYER, COORD, PRICE_300, World, maker

SYSTEM = Actor(Role.SYSTEM, "test")


@pytest.fixture
def w():
    return World()


def quoted(w: World) -> str:
    w.makers(5)
    oid = w.order()
    assert w.svc.quote(COORD, oid, PRICE_300, idem_key=w.key())["ok"]
    return oid


# ---------------------------------------------------------------- the rules (pure code)
def test_the_advance_is_a_share_of_the_price_rounded_down_and_never_zero():
    assert rules.due(1_000_000, 2500) == 250_000
    assert rules.due(1_001, 2500) == 250
    assert rules.due(3, 2500) == 1
    assert rules.due(None) is None and rules.due(0) is None
    assert rules.balance(1_000_000, 250_000) == 750_000 and rules.balance(100, 500) == 0


def test_status_comes_from_the_ledger_only():
    assert rules.status([]) == "NONE" and rules.status(["PAID"]) == "HELD"
    assert rules.status(["PAID", "APPLIED"]) == "APPLIED" and rules.status(["PAID", "REFUNDED"]) == "REFUNDED"


def test_the_label_says_test_money_and_no_details_are_asked():
    assert "Test money" in rules.LABEL_EN and "no card or bank" in rules.LABEL_EN


# ---------------------------------------------------------------- paying
def test_a_buyer_pays_the_advance_once_and_gets_a_labelled_receipt(w):
    oid = quoted(w)
    before = w.svc.order_advance(BUYER, oid)
    assert before["status"] == "NONE" and before["can_pay"] and before["due_paise"] == PRICE_300 * 25 // 100
    got = w.svc.pay_advance(BUYER, oid, idem_key=w.key())
    assert got["status"] == "HELD" and got["paid_paise"] == PRICE_300 * 25 // 100
    assert got["balance_paise"] == PRICE_300 - got["paid_paise"] and got["reference"].startswith("SIM-ADV-")
    assert "Test money" in got["entries"][0]["receipt_en"] and got["method"] == "SIMULATED_TEST_MONEY"
    with pytest.raises(Conflict):
        w.svc.pay_advance(BUYER, oid, idem_key=w.key())


def test_the_same_idempotency_key_pays_once(w):
    oid = quoted(w)
    a = w.svc.pay_advance(BUYER, oid, idem_key="k1")
    b = w.svc.pay_advance(BUYER, oid, idem_key="k1")
    assert a["reference"] == b["reference"] and len(b["entries"]) == 1


def test_no_advance_before_there_is_a_quote(w):
    w.makers(5)
    oid = w.order()
    with pytest.raises(Invalid):
        w.svc.pay_advance(BUYER, oid, idem_key=w.key())


# ---------------------------------------------------------------- roles and ownership
def test_only_the_owning_buyer_can_pay_or_take_back_and_makers_see_nothing(w):
    oid = quoted(w)
    other = Actor(Role.BUYER, "someone-else")
    with pytest.raises(NotFound):
        w.svc.pay_advance(other, oid, idem_key=w.key())
    with pytest.raises(NotFound):
        w.svc.order_advance(other, oid)
    for who in (COORD, ADMIN, maker("maker1")):
        with pytest.raises(Forbidden):
            w.svc.pay_advance(who, oid, idem_key=w.key())
    with pytest.raises(Forbidden):
        w.svc.order_advance(maker("maker1"), oid)
    assert w.svc.order_advance(COORD, oid)["status"] == "NONE" and w.svc.order_advance(ADMIN, oid)["status"] == "NONE"


# ---------------------------------------------------------------- taking it back, and the end of an order
def test_the_buyer_can_take_it_back_before_approval(w):
    oid = quoted(w)
    w.svc.pay_advance(BUYER, oid, idem_key=w.key())
    got = w.svc.refund_advance(BUYER, oid, idem_key=w.key())
    assert got["status"] == "REFUNDED" and [e["kind"] for e in got["entries"]] == ["PAID", "REFUNDED"]
    assert got["entries"][1]["amount_paise"] == got["entries"][0]["amount_paise"]  # always in full
    with pytest.raises(Conflict):
        w.svc.refund_advance(BUYER, oid, idem_key=w.key())


def test_after_approval_it_cannot_be_taken_back_and_the_balance_is_the_price_less_the_advance(w):
    oid = quoted(w)
    adv = w.svc.pay_advance(BUYER, oid, idem_key=w.key())["paid_paise"]
    w.svc.accept_quote(BUYER, oid, idem_key=w.key())
    for i in range(1, 6):
        w.svc.maker_approve(maker(f"maker{i}"), oid, f"maker{i}", idem_key=w.key())
    assert w.board(oid)["state"] == "APPROVED"
    with pytest.raises(Conflict):
        w.svc.refund_advance(BUYER, oid, idem_key=w.key())
    assert w.svc.order_advance(BUYER, oid)["can_refund"] is False
    assert w.svc.payments.by_key[f"collect:{oid}"].amount_paise == PRICE_300 - adv


def test_without_an_advance_the_whole_price_is_collected_as_before(w):
    w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    assert w.svc.payments.by_key[f"collect:{oid}"].amount_paise == PRICE_300


def test_a_lapsed_order_refunds_the_advance_in_full_and_a_settled_one_applies_it(w):
    oid = quoted(w)
    w.svc.pay_advance(BUYER, oid, idem_key=w.key())
    w.clock.advance(days=8)
    w.svc.run_due_jobs(SYSTEM)
    assert w.board(oid)["state"] == "LAPSED"
    assert w.svc.order_advance(BUYER, oid)["status"] == "REFUNDED"

    w2 = World()
    w2.makers(5)
    o2 = w2.order()
    assert w2.svc.quote(COORD, o2, PRICE_300, idem_key=w2.key())["ok"]
    w2.svc.pay_advance(BUYER, o2, idem_key=w2.key())
    w2.svc.accept_quote(BUYER, o2, idem_key=w2.key())
    for i in range(1, 6):
        w2.svc.maker_approve(maker(f"maker{i}"), o2, f"maker{i}", idem_key=w2.key())
    w2.svc.start_production(COORD, o2, idem_key=w2.key())
    w2.finish(o2)
    w2.svc.start_qc(COORD, o2, idem_key=w2.key())
    for i in range(1, 6):
        w2.svc.qc_result(COORD, o2, f"maker{i}", "PASS", idem_key=w2.key())
    assert w2.svc.settle(COORD, o2, idem_key=w2.key())["state"] == "SETTLED"
    got = w2.svc.order_advance(BUYER, o2)
    assert got["status"] == "APPLIED" and [e["kind"] for e in got["entries"]] == ["PAID", "APPLIED"]


# ---------------------------------------------------------------- the ledger is permanent and the audit has no personal data
def test_the_ledger_cannot_be_changed_or_deleted_even_by_hand(w):
    oid = quoted(w)
    w.svc.pay_advance(BUYER, oid, idem_key=w.key())
    for sql in ("UPDATE advance_entries SET amount_paise = 1", "DELETE FROM advance_entries"):
        with pytest.raises(DBAPIError):
            with w.svc.sm() as s:
                s.execute(text(sql))
                s.commit()


def test_the_audit_holds_amounts_and_a_made_up_reference_and_nothing_else(w):
    oid = quoted(w)
    w.svc.pay_advance(BUYER, oid, idem_key=w.key())
    with w.svc.sm() as s:
        ev = [e for e in s.query(EventRecord).filter(EventRecord.stream == f"advance:{oid}")]
    assert [e.type for e in ev] == ["ADVANCE_PAID"]
    assert set(ev[0].data) == {"order_id", "amount_paise", "reference", "method"}
    assert w.svc.verify_audit(ADMIN)["ok"]


def test_the_ledger_table_has_no_card_or_bank_column():
    cols = {c.name for c in AdvanceEntry.__table__.columns}
    assert not any(bad in " ".join(cols) for bad in ("card", "bank", "upi", "account", "ifsc", "pan", "aadhaar"))


def test_the_http_routes(w):
    from tests.helpers import client
    oid = quoted(w)
    c = client(w)
    h = {"X-Role": "buyer", "X-Actor-Id": "buyer1"}
    assert c.get(f"/v1/orders/{oid}/advance", headers=h).json()["status"] == "NONE"
    r = c.post(f"/v1/orders/{oid}/advance/pay", headers={**h, "Idempotency-Key": "a1"})
    assert r.status_code == 200 and r.json()["status"] == "HELD"
    assert c.post(f"/v1/orders/{oid}/advance/pay", headers={**h, "Idempotency-Key": "a2"}).status_code == 409
    assert c.get(f"/v1/orders/{oid}/advance", headers={"X-Role": "maker", "X-Actor-Id": "maker1"}).status_code == 403
