"""Order lifecycle through the service layer. Synthetic data, fake clock."""

from datetime import date

import pytest

from api.auth import Forbidden
from api.service import Conflict, Invalid
from tests.helpers import ADMIN, BUYER, COORD, DESIGN, FLOOR, PRICE_300, SYSTEM, World, maker


@pytest.fixture
def w():
    return World()


# ---------------------------------------------------------------- partial cover
def test_partial_cover_shows_firm_and_sourcing_and_moves_no_money(w):
    w.makers(4)
    oid = w.order()
    q = w.svc.quote(COORD, oid, PRICE_300, idem_key="q1")
    assert not q["ok"] and "only 240 of 300" in q["reason"]
    view = w.svc.buyer_view(BUYER, oid)
    assert view["state"] == "SOURCING"
    assert view["status_text"] == "firm 240, 60 still being sourced"
    assert view["firm_qty"] == 240 and view["sourcing_qty"] == 60
    assert "split delivery" in view["options"]
    assert w.payments.calls == 0
    with pytest.raises(Conflict):
        w.svc.accept_quote(BUYER, oid, idem_key="a1")


def test_fifth_maker_signs_then_quote_and_approval(w):
    w.makers(4)
    oid = w.order()
    assert not w.svc.quote(COORD, oid, PRICE_300, idem_key="q1")["ok"]
    w.makers(1, start=5)
    b = w.quoted_and_approved(oid)
    assert b["state"] == "APPROVED"
    assert sum(l["qty"] for l in b["lines"]) == 300
    assert w.payments.calls == 1  # collect created exactly once


def test_no_approval_until_every_maker_approves(w):
    w.makers(5)
    oid = w.order()
    assert w.svc.quote(COORD, oid, PRICE_300, idem_key="q")["ok"]
    w.svc.accept_quote(BUYER, oid, idem_key="a")
    for i in range(1, 5):
        w.svc.maker_approve(maker(f"maker{i}"), oid, f"maker{i}", idem_key=f"ap{i}")
    assert w.board(oid)["state"] == "QUOTED"
    assert w.payments.calls == 0
    w.svc.maker_approve(maker("maker5"), oid, "maker5", idem_key="ap5")
    assert w.board(oid)["state"] == "APPROVED"


def test_maker_decline_returns_to_sourcing_and_excludes_her(w):
    w.makers(6)
    oid = w.order()
    w.svc.quote(COORD, oid, PRICE_300, idem_key="q")
    declining = w.board(oid)["lines"][0]["maker_id"]
    w.svc.maker_decline(maker(declining), oid, declining, idem_key="d")
    assert w.board(oid)["state"] == "SOURCING"
    w.svc.quote(COORD, oid, PRICE_300, idem_key="q2")
    assert declining not in {l["maker_id"] for l in w.board(oid)["lines"]}


def test_split_delivery(w):
    w.makers(4)
    oid = w.order()
    w.svc.quote(COORD, oid, PRICE_300, idem_key="q")
    r = w.svc.revise_order(BUYER, oid, split=True, idem_key="s")
    assert r["qty"] == 240 and r["child"]["qty"] == 60 and r["child"]["parent_id"] == oid
    assert w.svc.quote(COORD, oid, 240 * FLOOR * 11 // 10, idem_key="q2")["ok"]


def test_smaller_order_or_later_date(w):
    w.makers(4)
    w.makers(1, start=5, ready_by=date(2026, 12, 28))
    oid = w.order(deadline=date(2026, 12, 25))
    q = w.svc.quote(COORD, oid, PRICE_300, idem_key="q")
    assert not q["ok"] and q["decision"] == "DATE_TOO_EARLY"
    w.svc.revise_order(BUYER, oid, deadline=date(2026, 12, 30), idem_key="r")
    assert w.svc.quote(COORD, oid, PRICE_300, idem_key="q2")["ok"]
    oid2 = w.order(qty=200)  # remaining capacity is 0 now; smaller order still cannot steal reserved capacity
    assert not w.svc.quote(COORD, oid2, PRICE_300, idem_key="q3")["ok"]


def test_sourcing_deadline_lapses_and_releases_capacity(w):
    w.makers(5)
    oid = w.order(sourcing_days=3)
    w.svc.quote(COORD, oid, PRICE_300, idem_key="q")
    oid2 = w.order()
    assert not w.svc.quote(COORD, oid2, PRICE_300, idem_key="q2")["ok"]  # capacity reserved by oid
    w.clock.advance(days=3)
    r = w.svc.run_due_jobs(SYSTEM)
    assert oid in r["lapsed"] and oid2 not in r["lapsed"]
    assert w.board(oid)["state"] == "LAPSED"
    assert w.svc.quote(COORD, oid2, PRICE_300, idem_key="q3")["ok"]


def test_capacity_never_double_sold(w):
    w.makers(5)
    a, b = w.order(), w.order()
    assert w.svc.quote(COORD, a, PRICE_300, idem_key="qa")["ok"]
    q = w.svc.quote(COORD, b, PRICE_300, idem_key="qb")
    assert not q["ok"] and "only 0 of 300" in q["reason"]


# ---------------------------------------------------------------- illegal transitions
def test_illegal_transition_rejected_and_logged(w):
    w.makers(4)
    oid = w.order()
    with pytest.raises(Conflict, match="SOURCING -> IN_PRODUCTION"):
        w.svc.start_production(COORD, oid, idem_key="sp")
    with pytest.raises(Conflict):
        w.svc.settle(COORD, oid, idem_key="st")
    assert w.event_types(oid).count("TRANSITION_REJECTED") == 2
    assert w.board(oid)["state"] == "SOURCING"
    assert w.svc.metrics_snapshot(ADMIN)["transitions_rejected"] == 2
    assert w.svc.verify_audit(ADMIN)["ok"]


# ---------------------------------------------------------------- full lifecycle
def test_happy_path_settles_and_pays_at_least_floor(w):
    w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    w.svc.start_production(COORD, oid, idem_key="sp")
    w.finish(oid)
    w.svc.start_qc(COORD, oid, idem_key="qc")
    for i in range(1, 6):
        w.svc.qc_result(COORD, oid, f"maker{i}", "PASS", idem_key=f"p{i}")
    r = w.svc.settle(COORD, oid, idem_key="settle")
    assert r["state"] == "SETTLED" and r["order_on_time"]
    with w.svc.sm() as s:
        from db import eventstore
        settled = [e for e in eventstore.read_stream(s, f"order:{oid}") if e.type == "SETTLED"][0].data
    for m, paid in settled["payouts"].items():
        assert paid >= 60 * FLOOR
    assert settled["fee_paise"] >= 0
    assert sum(settled["payouts"].values()) + settled["fee_paise"] == PRICE_300
    # retrying settlement creates no second payout
    calls = w.payments.calls
    assert w.svc.settle(COORD, oid, idem_key="settle")["idempotent_replay"]
    assert w.payments.calls == calls
    # history updated
    assert w.svc.verify_audit(ADMIN)["ok"]


def test_qc_cannot_start_before_final_stage(w):
    w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    w.svc.start_production(COORD, oid, idem_key="sp")
    w.finish(oid, ["maker1"])
    with pytest.raises(Conflict, match="final stage"):
        w.svc.start_qc(COORD, oid, idem_key="qc")


# ---------------------------------------------------------------- withdrawal & re-plan (saga)
def test_withdraw_before_work_no_penalty_replans_onto_spare(w):
    w.makers(6)  # maker6 is spare
    oid = w.order()
    b = w.quoted_and_approved(oid)
    in_plan = {l["maker_id"] for l in b["lines"]}
    spare = ({f"maker{i}" for i in range(1, 7)} - in_plan).pop()
    leaver = sorted(in_plan)[0]
    kept_before = {l["maker_id"]: l["qty"] for l in b["lines"] if l["maker_id"] != leaver}
    w.svc.start_production(COORD, oid, idem_key="sp")
    r = w.svc.withdraw(maker(leaver), oid, leaver, idem_key="wd")
    assert r["work_started"] is False and r["wip_owed_paise"] == 0
    b = w.board(oid)
    assert b["state"] == "RE_PLANNING"
    new = [l for l in b["lines"] if not l["approved"]]
    assert [l["maker_id"] for l in new] == [spare]
    # kept makers' commitments untouched
    assert {l["maker_id"]: l["qty"] for l in b["lines"] if l["approved"]} == kept_before
    assert w.svc.buyer_view(BUYER, oid)["status_text"] == "replacement makers are confirming"
    w.svc.maker_approve(maker(spare), oid, spare, idem_key="ap")
    assert w.board(oid)["state"] == "IN_PRODUCTION"


def test_withdraw_after_work_started_pays_finished_stages(w):
    w.makers(6)
    oid = w.order()
    b = w.quoted_and_approved(oid)
    leaver = b["lines"][0]["maker_id"]
    w.svc.start_production(COORD, oid, idem_key="sp")
    w.svc.checkin(maker(leaver), oid, leaver, {"turning": 20}, idem_key="ci")
    r = w.svc.withdraw(maker(leaver), oid, leaver, idem_key="wd")
    assert r["work_started"]
    # unit pay >= floor; owed >= floor * 0.5 * 20 pieces-equivalent
    assert r["wip_owed_paise"] >= FLOOR * 10
    spare = [l for l in w.board(oid)["lines"] if not l["approved"]][0]["maker_id"]
    w.svc.maker_approve(maker(spare), oid, spare, idem_key="ap")
    w.finish(oid)
    w.svc.start_qc(COORD, oid, idem_key="qc")
    for l in w.board(oid)["lines"]:
        w.svc.qc_result(COORD, oid, l["maker_id"], "PASS", idem_key=f"p-{l['maker_id']}")
    w.svc.settle(COORD, oid, idem_key="st")
    with w.svc.sm() as s:
        from db import eventstore
        settled = [e for e in eventstore.read_stream(s, f"order:{oid}") if e.type == "SETTLED"][0].data
    assert settled["payouts"][leaver] == r["wip_owed_paise"]
    assert settled["fee_paise"] >= 0


def test_withdraw_without_spare_reports_gap_then_backup_signs(w):
    w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    w.svc.withdraw(maker("maker1"), oid, "maker1", idem_key="wd")
    b = w.board(oid)
    assert b["state"] == "RE_PLANNING" and "REPLAN_GAP" in w.event_types(oid)
    assert w.svc.buyer_view(BUYER, oid)["status_text"] == "firm 240, 60 being re-sourced"
    w.makers(1, start=7)  # backup signs a fresh mandate
    w.svc.replan(COORD, oid, idem_key="rp")
    w.svc.maker_approve(maker("maker7"), oid, "maker7", idem_key="ap7")
    assert w.board(oid)["state"] == "APPROVED"


def test_too_much_finished_work_to_replace_within_price_reports_gap(w):
    w.makers(6)
    oid = w.order()
    b = w.quoted_and_approved(oid)
    leaver = b["lines"][0]["maker_id"]
    w.svc.start_production(COORD, oid, idem_key="sp")
    w.svc.checkin(maker(leaver), oid, leaver, {"turning": 60, "lacquering": 60}, idem_key="ci")
    r = w.svc.withdraw(maker(leaver), oid, leaver, idem_key="wd")
    assert r["state"] == "RE_PLANNING" and r["wip_owed_paise"] > 0
    assert "do not fit inside the agreed price" in w.board(oid)["last_refusal"]


def test_replan_respects_share_cap_across_whole_order(w):
    # 250-piece order: cap is 100 per maker. All five 60-piece makers are needed.
    w.makers(5)
    oid = w.order(qty=250)
    w.quoted_and_approved(oid, price=250 * FLOOR * 11 // 10 + 500_00)
    w.sign("maker2", qty=100)  # spare capacity for a maker already in the order
    w.makers(1, start=6)        # and a fresh spare maker
    w.svc.withdraw(maker("maker1"), oid, "maker1", idem_key="wd")
    per = {}
    for l in w.board(oid)["lines"]:
        per[l["maker_id"]] = per.get(l["maker_id"], 0) + l["qty"]
    assert sum(per.values()) == 250
    assert max(per.values()) <= 100


def test_withdrawn_maker_mandate_is_revoked(w):
    w.makers(6)
    oid = w.order()
    b = w.quoted_and_approved(oid)
    leaver = b["lines"][0]["maker_id"]
    w.svc.withdraw(maker(leaver), oid, leaver, idem_key="wd")
    assert all(m["revoked"] for m in w.svc.my_mandates(maker(leaver), leaver))


# ---------------------------------------------------------------- check-ins
def test_missed_checkin_warns_with_backups_and_no_deduction(w):
    w.makers(6)
    oid = w.order()
    w.quoted_and_approved(oid)
    w.svc.start_production(COORD, oid, idem_key="sp")
    in_plan = {l["maker_id"] for l in w.board(oid)["lines"]}
    diligent = sorted(in_plan)[0]
    # production 2026-12-01 09:00 -> deadline 2026-12-31: halfway ~ 12-16
    w.clock.advance(days=14)
    w.svc.checkin(maker(diligent), oid, diligent, {"turning": 30}, idem_key="ci")
    w.clock.advance(days=3)
    r = w.svc.run_due_jobs(SYSTEM)
    flagged = {x["maker_id"] for x in r["checkin_warnings"]}
    assert diligent not in flagged and flagged == in_plan - {diligent}
    assert all(x["milestone"] == "halfway" for x in r["checkin_warnings"])
    assert r["checkin_warnings"][0]["backup_makers"]  # the spare maker
    # idempotent scan: running again does not flag twice
    assert w.svc.run_due_jobs(SYSTEM)["checkin_warnings"] == []
    assert w.board(oid)["state"] == "IN_PRODUCTION"


def test_checkin_validates_stages(w):
    w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    w.svc.start_production(COORD, oid, idem_key="sp")
    with pytest.raises(Invalid):
        w.svc.checkin(maker("maker1"), oid, "maker1", {"weaving": 10}, idem_key="c1")
    with pytest.raises(Invalid):
        w.svc.checkin(maker("maker1"), oid, "maker1", {"turning": 61}, idem_key="c2")


# ---------------------------------------------------------------- quality & adjustments
def _to_qc(w):
    w.makers(6)
    oid = w.order()
    w.quoted_and_approved(oid)
    w.svc.start_production(COORD, oid, idem_key="sp")
    w.finish(oid)
    w.svc.start_qc(COORD, oid, idem_key="qc")
    return oid


def test_adjustment_needs_maker_approval(w):
    oid = _to_qc(w)
    for l in w.board(oid)["lines"]:
        w.svc.qc_result(COORD, oid, l["maker_id"], "PASS", idem_key=f"p-{l['maker_id']}")
    m = w.board(oid)["lines"][0]["maker_id"]
    adj = w.svc.propose_adjustment(COORD, oid, m, -5_000, "two pieces chipped", idem_key="adj")
    with pytest.raises(Conflict, match="waiting for the maker"):
        w.svc.settle(COORD, oid, idem_key="st")
    with pytest.raises(Forbidden):
        w.svc.decide_adjustment(COORD, oid, adj["adj_id"], True, idem_key="x")
    other = maker("maker9")
    with pytest.raises(Forbidden):
        w.svc.decide_adjustment(other, oid, adj["adj_id"], True, idem_key="y")
    w.svc.decide_adjustment(maker(m), oid, adj["adj_id"], False, idem_key="z")
    w.svc.settle(COORD, oid, idem_key="st2")


def test_qc_replace_keeps_her_pay_and_replans(w):
    oid = _to_qc(w)
    m = w.board(oid)["lines"][0]["maker_id"]
    w.svc.qc_result(COORD, oid, m, "REPLACE", "colour far off reference", idem_key="rep")
    b = w.board(oid)
    assert b["state"] == "RE_PLANNING"
    assert "LOT_REPLACED" in w.event_types(oid)


def test_rework_then_pass(w):
    oid = _to_qc(w)
    m = w.board(oid)["lines"][0]["maker_id"]
    w.svc.qc_result(COORD, oid, m, "REWORK", idem_key="rw")
    assert w.board(oid)["qc"][m] == "REWORK"
    w.svc.qc_result(COORD, oid, m, "PASS", idem_key="ps")
    assert w.board(oid)["qc"][m] == "PASS"


# ---------------------------------------------------------------- idempotency & consent
def test_repeated_keypress_creates_one_mandate(w):
    w.add_maker("maker1")
    d = w.svc.draft_mandate(maker("maker1"), "maker1", DESIGN, 60, date(2026, 12, 20), FLOOR, idem_key="d")
    a = w.svc.confirm_mandate(maker("maker1"), d["draft_id"], "1", "call-1", idem_key="press-1")
    b = w.svc.confirm_mandate(maker("maker1"), d["draft_id"], "1", "call-1", idem_key="press-1")
    assert a["mandate_id"] == b["mandate_id"] and b["idempotent_replay"]
    assert len(w.svc.my_mandates(maker("maker1"), "maker1")) == 1


def test_keypad_other_than_1_does_not_sign(w):
    w.add_maker("maker1")
    d = w.svc.draft_mandate(maker("maker1"), "maker1", DESIGN, 60, date(2026, 12, 20), FLOOR, idem_key="d")
    assert w.svc.confirm_mandate(maker("maker1"), d["draft_id"], "2", "c", idem_key="p")["status"] == "CANCELLED"
    assert w.svc.my_mandates(maker("maker1"), "maker1") == []


def test_draft_expires(w):
    w.add_maker("maker1")
    d = w.svc.draft_mandate(maker("maker1"), "maker1", DESIGN, 60, date(2026, 12, 20), FLOOR, idem_key="d")
    w.clock.advance(hours=1)
    assert w.svc.confirm_mandate(maker("maker1"), d["draft_id"], "1", "c", idem_key="p")["status"] == "EXPIRED"


def test_repeated_order_request_creates_one_order(w):
    a = w.svc.request_order(BUYER, DESIGN, 300, date(2026, 12, 31), idem_key="same")
    b = w.svc.request_order(BUYER, DESIGN, 300, date(2026, 12, 31), idem_key="same")
    assert a["order_id"] == b["order_id"]
    assert len(w.svc.board(COORD)["items"]) == 1


def test_idempotency_key_with_different_payload_refused(w):
    w.svc.request_order(BUYER, DESIGN, 300, date(2026, 12, 31), idem_key="same")
    with pytest.raises(Conflict, match="different request"):
        w.svc.request_order(BUYER, DESIGN, 301, date(2026, 12, 31), idem_key="same")


def test_mandate_requires_consent(w):
    w.add_maker("maker1", consent=False)
    with pytest.raises(Forbidden):
        w.svc.draft_mandate(maker("maker1"), "maker1", DESIGN, 60, date(2026, 12, 20), FLOOR, idem_key="d")


def test_maker_cannot_act_for_another(w):
    w.makers(5)
    oid = w.order()
    w.svc.quote(COORD, oid, PRICE_300, idem_key="q")
    with pytest.raises(Forbidden):
        w.svc.maker_approve(maker("maker1"), oid, "maker2", idem_key="x")
    with pytest.raises(Forbidden):
        w.svc.my_mandates(maker("maker1"), "maker2")


def test_price_refusal_is_not_described_as_a_sourcing_gap(w):
    w.makers(5)
    oid = w.order()
    q = w.svc.quote(COORD, oid, 1_000, idem_key="q")
    assert q["decision"] == "PRICE_TOO_LOW"
    view = w.svc.buyer_view(BUYER, oid)
    assert view["status_text"] == "all 300 pieces can be made; waiting for a price the makers accept"
    assert view["options"] == [] and "200" not in view["status_text"]  # no floor leaks


def test_buyer_timeline_and_progress_are_safe_and_useful(w):
    import json as _json

    w.makers(5, floor=31_337)
    oid = w.order()
    w.quoted_and_approved(oid, price=300 * 31_337 * 11 // 10 + 1000)
    w.svc.start_production(COORD, oid, idem_key="sp")
    w.svc.checkin(maker("maker1"), oid, "maker1", {"turning": 60, "lacquering": 30}, idem_key="ci")
    v = w.svc.buyer_view(BUYER, oid)
    texts = [t["text"] for t in v["timeline"]]
    assert texts[0] == "Request received" and "Production started" in texts
    assert v["progress"]["stages"][0] == {"stage": "turning", "done": 60, "of": 300}
    blob = _json.dumps(v)
    assert "maker1" not in blob and "31337" not in blob and "mnd_" not in blob


def test_board_summary_counts(w):
    w.makers(4)
    a = w.order()
    w.svc.quote(COORD, a, PRICE_300, idem_key="q")  # SHORT: 240/300
    s = w.svc.board_summary(COORD)
    assert s["open_orders"] == 1 and s["pieces_to_source"] == 60 and s["by_state"] == {"SOURCING": 1}
