"""Order mandates: the guard for a share, signing, immutability, versions, expiry, withdrawal and roles.
Synthetic data, fake clock."""

from __future__ import annotations

import re
from datetime import date

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from api.auth import Actor, Forbidden, Role
from api.service import Conflict, Invalid, NotFound
from core import order_mandate as rules
from db.models import EventRecord, NotificationRecord, OrderMandate
from tests.helpers import ADMIN, BUYER, COORD, DEADLINE, PRICE_300, World, maker


@pytest.fixture
def w():
    return World()


def code_of(read_back: dict) -> str:
    return re.search(r"((?:\d ){3}\d)\.$", read_back["text"]).group(1).replace(" ", "")


def accepted(w: World, makers: int = 5, qty: int = 300) -> tuple[str, dict[str, str]]:
    """An order quoted and accepted by the buyer. Returns (order_id, {maker_id: mandate_id})."""
    w.makers(makers)
    oid = w.order(qty=qty)
    assert w.svc.quote(COORD, oid, PRICE_300, idem_key=w.key())["ok"]
    w.svc.accept_quote(BUYER, oid, idem_key=w.key())
    return oid, mandates_of(w, oid)


def mandates_of(w: World, oid: str, status: str = "SENT") -> dict[str, str]:
    rows = w.svc.order_mandates_of_order(COORD, oid)["items"]
    return {r["maker_id"]: r["id"] for r in rows if r["status"] == status}


def sign(w: World, mid: str, om_id: str, lang: str = "kn") -> dict:
    rb = w.svc.read_back(maker(mid), om_id, lang)
    return w.svc.sign_order_mandate(maker(mid), om_id, code_of(rb), idem_key=w.key())


def row(w: World, om_id: str) -> OrderMandate:
    with w.svc.sm() as s:
        return s.get(OrderMandate, om_id)


# ---------------------------------------------------------------- the guard for a share (pure code)
def line(**kw):
    base = dict(line_id="l1", capacity_id="c1", qty=60, unit_pay_paise=25_000, floor_paise=20_000, capacity_qty=80,
                other_reserved=0, ready_by=date(2026, 12, 15), capacity_valid=True)
    base.update(kw)
    return rules.LineCtx(**base)


def check(lines=None, **kw):
    args = dict(today=date(2026, 12, 1), deadline=date(2026, 12, 31), order_qty=60, plan_qty=60,
                line_ids_of_plan=["l1"], lines=lines if lines is not None else [line()])
    args.update(kw)
    return rules.check_share(**args)


def codes(c) -> set[str]:
    return {r.code for r in c.reasons}


def test_guard_approves_a_share_within_capacity_price_and_dates():
    assert check().ok


def test_guard_refuses_a_share_above_signed_capacity_in_plain_words():
    c = check([line(qty=120, capacity_qty=80)], order_qty=120, plan_qty=120)
    assert codes(c) == {"OVER_CAPACITY"}
    assert c.reasons[0].en == "Your signed capacity is 80, this share is 120."
    assert "80" not in c.reasons[0].public_en  # staff are told it is over capacity, not by how much


def test_guard_counts_capacity_already_reserved_by_other_orders():
    assert codes(check([line(qty=60, capacity_qty=80, other_reserved=30)])) == {"OVER_CAPACITY"}


def test_guard_refuses_a_price_below_her_minimum_and_hides_numbers_from_staff():
    c = check([line(unit_pay_paise=19_999)])
    assert codes(c) == {"BELOW_MINIMUM"}
    assert "200" in c.reasons[0].en
    assert not any(ch.isdigit() for ch in c.reasons[0].public_en)


def test_guard_refuses_a_delivery_date_in_the_past_or_before_she_can_be_ready():
    assert "DATE_PAST" in codes(check(deadline=date(2026, 12, 1)))
    assert codes(check([line(ready_by=date(2027, 1, 5))])) == {"READY_AFTER_DELIVERY"}


def test_guard_refuses_shares_that_do_not_add_up_to_the_order():
    assert codes(check(order_qty=300, plan_qty=240)) == {"PLAN_INCOMPLETE"}


def test_guard_refuses_double_counting_and_an_invalid_capacity():
    assert "DOUBLE_COUNT" in codes(check(line_ids_of_plan=["l1", "l1"]))
    assert "CAPACITY_INVALID" in codes(check([line(capacity_valid=False, capacity_why="expired")]))
    two = [line(line_id="a", capacity_id="c1", qty=50), line(line_id="b", capacity_id="c1", qty=50)]
    assert "OVER_CAPACITY" in codes(check(two, order_qty=100, plan_qty=100, line_ids_of_plan=["a", "b"]))


def test_guard_refuses_empty_and_non_positive_shares():
    assert "SHARE_EMPTY" in codes(check([]))
    assert "SHARE_EMPTY" in codes(check([line(qty=0)]))


# ---------------------------------------------------------------- issuing and signing
def test_buyer_acceptance_sends_one_mandate_to_each_maker(w):
    oid, ids = accepted(w)
    assert len(ids) == 5
    detail = w.svc.order_mandate(maker("maker1"), ids["maker1"])
    t = detail["terms"]
    assert detail["status"] == "SENT" and detail["version"] == 1
    assert t["share"]["of"] == 300 and 0 < t["share"]["qty"] <= 120
    assert t["money"]["at_or_above_minimum"] and t["money"]["test_money"]
    assert t["fee"] == {"fee_bps": 1000, "paid_by": "buyer", "taken_from_maker_price": False}
    assert t["demo"]["simulated"] is True
    assert t["time"]["deliver_by"] == DEADLINE.isoformat()
    assert t["capacity"]["this_share"] == t["share"]["qty"]
    assert "maker1" not in str(t)  # her id is not part of what is shown, only her own view


def test_read_back_is_a_fixed_template_in_kannada_and_english_with_the_code_at_the_end(w):
    oid, ids = accepted(w)
    kn = w.svc.read_back(maker("maker1"), ids["maker1"], "kn")
    en = w.svc.read_back(maker("maker1"), ids["maker1"], "en")
    assert "ಆರ್ಡರ್ ಒಪ್ಪಂದ" in kn["text"] and kn["label"] == rules.LABEL_KN
    assert "This is a demo signature, simulated." in en["text"] and en["label"] == rules.LABEL_EN
    assert code_of(kn) == code_of(en)
    t = w.svc.order_mandate(maker("maker1"), ids["maker1"])["terms"]
    assert f"{t['share']['qty']} pieces out of 300" in en["text"]
    with pytest.raises(Invalid):
        w.svc.read_back(maker("maker1"), ids["maker1"], "hi")


def test_signing_needs_the_read_back_and_the_right_code(w):
    oid, ids = accepted(w)
    m = maker("maker1")
    with pytest.raises(Conflict, match="read-back"):
        w.svc.sign_order_mandate(m, ids["maker1"], "0000", idem_key=w.key())
    rb = w.svc.read_back(m, ids["maker1"], "en")
    wrong = "0000" if code_of(rb) != "0000" else "1111"
    with pytest.raises(Conflict, match="code"):
        w.svc.sign_order_mandate(m, ids["maker1"], wrong, idem_key=w.key())
    assert row(w, ids["maker1"]).status == "SENT"


def test_signing_is_her_approval_and_the_order_advances_when_everyone_signed(w):
    oid, ids = accepted(w)
    for mid, om_id in ids.items():
        out = sign(w, mid, om_id)
        assert out["status"] == "SIGNED" and out["label"] == "Demo signature (simulated)"
    assert w.board(oid)["state"] == "APPROVED"
    assert w.payments.calls == 1
    om = w.svc.order_mandate(maker("maker1"), ids["maker1"])
    assert om["signature_label"] == "Demo signature (simulated)" and om["signed_at"]
    assert w.svc.verify_order_mandate(maker("maker1"), ids["maker1"])["ok"]


def test_the_old_approve_route_is_closed_while_a_mandate_waits_but_the_phone_path_still_works(w):
    oid, ids = accepted(w)
    with pytest.raises(Conflict, match="sign it"):
        w.svc.maker_approve(maker("maker1"), oid, "maker1", idem_key=w.key(), require_signed=True)
    w.svc.maker_approve(maker("maker1"), oid, "maker1", idem_key=w.key())  # by phone: read aloud, keypad 1
    assert row(w, ids["maker1"]).status == "SUPERSEDED"
    assert "phone" in row(w, ids["maker1"]).status_note


def test_signing_fails_when_the_guard_for_mandates_refuses_on_fresh_data(w):
    oid, ids = accepted(w)
    with w.svc.sm() as s:
        from db.models import MandateRecord

        for rec in s.execute(select(MandateRecord).where(MandateRecord.maker_id == "maker1")).scalars():
            rec.revoked = True
        s.commit()
    rb = w.svc.read_back(maker("maker1"), ids["maker1"], "en")
    with pytest.raises(Conflict, match="no longer valid"):
        w.svc.sign_order_mandate(maker("maker1"), ids["maker1"], code_of(rb), idem_key=w.key())
    assert row(w, ids["maker1"]).status == "SENT"


# ---------------------------------------------------------------- terms are permanent
def test_terms_cannot_be_changed_or_deleted_even_with_raw_sql(w):
    oid, ids = accepted(w)
    sign(w, "maker1", ids["maker1"])
    for stmt in ("UPDATE order_mandates SET terms_json = '{}' WHERE id = :i",
                 "UPDATE order_mandates SET terms_hash = 'x' WHERE id = :i",
                 "UPDATE order_mandates SET signature = 'forged' WHERE id = :i",
                 "UPDATE order_mandates SET status = 'SENT' WHERE id = :i",
                 "DELETE FROM order_mandates WHERE id = :i"):
        with w.svc.sm() as s, pytest.raises(DBAPIError):
            s.execute(text(stmt), {"i": ids["maker1"]})
            s.commit()
    assert row(w, ids["maker1"]).status == "SIGNED"
    # The terms of a mandate that was only sent are fixed too.
    with w.svc.sm() as s, pytest.raises(DBAPIError):
        s.execute(text("UPDATE order_mandates SET terms_json = '{}' WHERE id = :i"), {"i": ids["maker2"]})
        s.commit()


def test_verify_detects_tampering_if_someone_bypasses_the_trigger(w):
    oid, ids = accepted(w)
    sign(w, "maker1", ids["maker1"])
    assert w.svc.verify_order_mandate(COORD, ids["maker1"])["message"] == "Terms unchanged since signing."
    with w.svc.sm() as s:
        s.execute(text("DROP TRIGGER order_mandates_terms_fixed"))  # a superuser removing the guard
        s.execute(text("UPDATE order_mandates SET terms_json = :t WHERE id = :i"),
                  {"t": '{"schema":1}', "i": ids["maker1"]})
        s.commit()
    out = w.svc.verify_order_mandate(COORD, ids["maker1"])
    assert out["ok"] is False and out["terms_unchanged"] is False and "WARNING" in out["message"]


def test_a_change_makes_a_new_version_that_must_be_signed_again_and_the_old_one_stays(w):
    oid, ids = accepted(w, makers=6)
    first = sorted(ids)[0]
    sign(w, first, ids[first])
    other = sorted(ids)[1]
    w.svc.order_mandate(maker(other), ids[other])
    # another maker declines her share: the plan is gone, so every mandate of that plan is superseded
    w.svc.decline_order_mandate(maker(other), ids[other], "BUSY", idem_key=w.key())
    old = row(w, ids[first])
    assert old.status == "SUPERSEDED" and old.signature  # still on record, still verifiable
    assert w.svc.verify_order_mandate(COORD, ids[first])["terms_unchanged"] is True
    assert row(w, ids[other]).status == "DECLINED" and row(w, ids[other]).declined_reason == "BUSY"
    assert w.board(oid)["state"] == "SOURCING"
    assert w.svc.quote(COORD, oid, PRICE_300, idem_key=w.key())["ok"]
    w.svc.accept_quote(BUYER, oid, idem_key=w.key())
    now = w.svc.order_mandates_of_order(COORD, oid)["items"]
    fresh = [r for r in now if r["status"] == "SENT"]
    assert fresh and all(r["version"] >= 2 for r in fresh if r["maker_id"] in (first, other))
    assert not any(r["status"] == "SIGNED" for r in now)  # nothing carries over; she signs again


# ---------------------------------------------------------------- expiry, decline, withdrawal, questions
def test_an_unsigned_mandate_expires_and_the_coordinator_is_told(w):
    w.svc.register_maker(COORD, "coord-user", "x", "channapatna", idem_key=w.key())
    oid, ids = accepted(w)
    w.clock.advance(hours=49)
    out = w.svc.run_due_jobs(COORD)
    assert set(out["expired_mandates"]) == set(ids.values())
    assert all(row(w, i).status == "EXPIRED" for i in ids.values())
    with w.svc.sm() as s:
        kinds = {n.kind for n in s.execute(select(NotificationRecord)).scalars()}
    assert "mandate_expired" in kinds
    rb = w.svc.read_back  # an expired mandate cannot be read back or signed
    with pytest.raises(Conflict):
        rb(maker("maker1"), ids["maker1"], "en")


def test_the_coordinator_can_send_an_expired_mandate_again_as_a_new_version(w):
    oid, ids = accepted(w)
    w.clock.advance(hours=49)
    w.svc.run_due_jobs(COORD)
    out = w.svc.issue_order_mandate(COORD, oid, "maker1", idem_key=w.key())
    assert out["version"] == 2 and out["status"] == "SENT"
    assert row(w, ids["maker1"]).status == "EXPIRED"


def test_a_signed_mandate_is_never_replaced_by_the_coordinator(w):
    oid, ids = accepted(w)
    sign(w, "maker1", ids["maker1"])
    with pytest.raises(Conflict):
        w.svc.issue_order_mandate(COORD, oid, "maker1", idem_key=w.key())


def test_decline_needs_a_reason_from_the_list_and_returns_the_order_to_sourcing(w):
    oid, ids = accepted(w)
    with pytest.raises(Invalid):
        w.svc.decline_order_mandate(maker("maker1"), ids["maker1"], "because", idem_key=w.key())
    out = w.svc.decline_order_mandate(maker("maker1"), ids["maker1"], "PRICE", idem_key=w.key())
    assert out["status"] == "DECLINED" and out["order_state"] == "SOURCING"


def test_a_question_reaches_the_coordinator_and_changes_nothing(w):
    oid, ids = accepted(w)
    before = row(w, ids["maker1"]).terms_hash
    assert w.svc.ask_order_mandate_question(maker("maker1"), ids["maker1"], "Can the colour be darker?",
                                            idem_key=w.key())["sent"]
    assert row(w, ids["maker1"]).terms_hash == before and row(w, ids["maker1"]).status == "SENT"


def test_withdrawing_a_signed_share_marks_it_withdrawn_and_replans_the_order(w):
    oid, ids = accepted(w, makers=6)
    for mid, om_id in ids.items():
        sign(w, mid, om_id)
    assert w.board(oid)["state"] == "APPROVED"
    mid = sorted(ids)[0]
    out = w.svc.withdraw_order_mandate(maker(mid), ids[mid], idem_key=w.key())
    assert out["work_started"] is False and out["wip_owed_paise"] == 0
    assert row(w, ids[mid]).status == "WITHDRAWN"
    assert w.board(oid)["state"] in ("RE_PLANNING", "APPROVED")
    assert "WITHDRAWN" in w.event_types(oid)


# ---------------------------------------------------------------- roles and privacy
def test_a_buyer_cannot_sign_and_one_maker_cannot_touch_another_makers_mandate(w):
    oid, ids = accepted(w)
    with pytest.raises(Forbidden):
        w.svc.sign_order_mandate(BUYER, ids["maker1"], "0000", idem_key=w.key())
    with pytest.raises(Forbidden):
        w.svc.decline_order_mandate(COORD, ids["maker1"], "PRICE", idem_key=w.key())
    for call in (lambda: w.svc.order_mandate(maker("maker2"), ids["maker1"]),
                 lambda: w.svc.read_back(maker("maker2"), ids["maker1"], "en"),
                 lambda: w.svc.sign_order_mandate(maker("maker2"), ids["maker1"], "0000", idem_key=w.key()),
                 lambda: w.svc.decline_order_mandate(maker("maker2"), ids["maker1"], "PRICE", idem_key=w.key()),
                 lambda: w.svc.verify_order_mandate(maker("maker2"), ids["maker1"])):
        with pytest.raises(NotFound):
            call()
    assert row(w, ids["maker1"]).status == "SENT"


def test_only_the_coordinator_issues_and_only_staff_read_all(w):
    oid, ids = accepted(w)
    for who in (maker("maker1"), BUYER, ADMIN):
        with pytest.raises(Forbidden):
            w.svc.issue_order_mandate(who, oid, "maker1", idem_key=w.key())
    with pytest.raises(Forbidden):
        w.svc.order_mandates_of_order(maker("maker1"), oid)
    assert len(w.svc.order_mandates_of_order(ADMIN, oid)["items"]) == 5


def test_staff_see_terms_without_pay_or_minimum_and_a_buyer_sees_only_counts(w):
    oid, ids = accepted(w)
    sign(w, "maker1", ids["maker1"])
    for staff in (COORD, ADMIN):
        t = w.svc.order_mandate(staff, ids["maker1"])["terms"]
        assert "money" not in t and "capacity" not in t
        assert all("unit_pay_paise" not in l for l in t["share"]["lines"])
        assert t["share"]["qty"] > 0
    own = w.svc.order_mandate(maker("maker1"), ids["maker1"])["terms"]
    assert own["money"]["total_paise"] > 0 and own["money"]["min_paise_per_line"]
    summary = w.svc.order_mandates_of_order(BUYER, oid)
    assert summary == {"order_id": oid, "makers": 5, "signed": 1, "waiting": 4, "deliver_by": DEADLINE.isoformat()}
    with pytest.raises(NotFound):  # another buyer's order id does not exist for them
        w.svc.order_mandates_of_order(Actor(Role.BUYER, "buyer2"), oid)


def test_a_coordinator_outside_the_cluster_cannot_see_the_mandate(w):
    oid, ids = accepted(w)
    outsider = Actor(Role.COORDINATOR, "c2", cluster="somewhere-else")
    with pytest.raises(NotFound):
        w.svc.order_mandate(outsider, ids["maker1"])
    with pytest.raises(NotFound):
        w.svc.order_mandates_of_order(outsider, oid)


# ---------------------------------------------------------------- audit and persistence
def test_every_status_change_is_in_the_audit_log_without_pay_or_minimum_prices(w):
    oid, ids = accepted(w)
    sign(w, "maker1", ids["maker1"])
    w.svc.decline_order_mandate(maker("maker2"), ids["maker2"], "QTY", idem_key=w.key())
    with w.svc.sm() as s:
        events = [e for e in s.execute(select(EventRecord)).scalars() if e.stream.startswith("omandate")]
    types = {e.type for e in events}
    assert {"ORDER_MANDATE_SENT", "ORDER_MANDATE_READBACK", "ORDER_MANDATE_SIGNED", "ORDER_MANDATE_DECLINED",
            "ORDER_MANDATE_SUPERSEDED"} <= types
    blob = str([e.data for e in events]).lower()
    assert "floor" not in blob and "unit_pay" not in blob and "min_paise" not in blob
    assert w.svc.verify_audit(ADMIN)["ok"] if hasattr(w.svc, "verify_audit") else True


def test_mandates_and_signatures_survive_a_restart_of_the_service(w):
    oid, ids = accepted(w)
    sign(w, "maker1", ids["maker1"])
    from api.service import Sangama
    from tests.helpers import KEY

    again = Sangama(w.svc.sm, KEY, w.payments, w.clock)  # a new process on the same database
    out = again.order_mandate(maker("maker1"), ids["maker1"])
    assert out["status"] == "SIGNED" and again.verify_order_mandate(maker("maker1"), ids["maker1"])["ok"]


# ---------------------------------------------------------------- the PDF
def _pdf_text(data: bytes) -> str:
    import io

    from pypdf import PdfReader

    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages)


def test_pdf_has_the_demo_label_the_hash_and_the_method_and_staff_copy_has_no_money(w):
    oid, ids = accepted(w)
    sign(w, "maker1", ids["maker1"])
    own = w.svc.order_mandate_pdf(maker("maker1"), ids["maker1"])
    assert own.startswith(b"%PDF")
    text = _pdf_text(own)
    assert "Demo signature (simulated)" in text and "not a legally binding e-signature" in text.replace("\n", " ")
    assert row(w, ids["maker1"]).terms_hash in text.replace("\n", "")
    assert "read-back code" in text and "Pay for one piece" in text and "₹" in text
    staff = _pdf_text(w.svc.order_mandate_pdf(COORD, ids["maker1"]))
    assert "Demo signature (simulated)" in staff
    assert "₹" not in staff and "Pay for one piece" not in staff and "Capacity check" not in staff


def test_pdf_follows_the_same_ownership_rules_as_the_page(w):
    oid, ids = accepted(w)
    with pytest.raises(NotFound):
        w.svc.order_mandate_pdf(maker("maker2"), ids["maker1"])
    with pytest.raises(Forbidden):
        w.svc.order_mandate_pdf(BUYER, ids["maker1"])
    outsider = Actor(Role.COORDINATOR, "c2", cluster="somewhere-else")
    with pytest.raises(NotFound):
        w.svc.order_mandate_pdf(outsider, ids["maker1"])
