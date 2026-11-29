import re
from datetime import date, timedelta

from core.guard import Decision, GuardConfig, Offer, guard
from tests.conftest import DEADLINE, DESIGN, FLOOR, KEY, NOW, make_mandate

FULL_PRICE = 300 * FLOOR * 11 // 10  # sum of floors + 10% fee, exactly


def offer(qty=300, deadline=DEADLINE, price=FULL_PRICE, design=DESIGN):
    return Offer(order_id="o1", design_class=design, qty=qty, deadline=deadline, price_paise=price)


def test_240_of_300_cannot_be_confirmed(four_makers, reliability):
    ok, reason, plan = guard(offer(), four_makers, KEY, NOW, reliability)
    assert not ok
    assert plan is None
    assert "only 240 of 300" in reason


def test_partial_cover_reports_firm_quantity(four_makers, reliability):
    result = guard(offer(), four_makers, KEY, NOW, reliability)
    assert result.decision is Decision.SHORT
    assert result.covered_qty == 240


def test_300_of_300_can_be_confirmed(four_makers, reliability):
    mandates = four_makers + [make_mandate("m5", "maker5")]
    ok, reason, plan = guard(offer(), mandates, KEY, NOW, reliability)
    assert ok, reason
    assert plan.covered_qty == 300
    assert len(plan.makers) == 5


def test_forged_mandate_does_not_count(four_makers, reliability):
    mandates = four_makers + [make_mandate("m5", "maker5", key=b"forger")]
    result = guard(offer(), mandates, KEY, NOW, reliability)
    assert not result.ok and "only 240 of 300" in result.reason
    assert "m5" in result.rejected_mandates


def test_inflated_mandate_does_not_count(four_makers, reliability):
    from dataclasses import replace
    inflated = replace(make_mandate("m5", "maker5", qty=60), qty=600)
    result = guard(offer(), four_makers + [inflated], KEY, NOW, reliability)
    assert not result.ok and "only 240 of 300" in result.reason


def test_expired_mandate_ignored(four_makers, reliability):
    expired = make_mandate("m5", "maker5", expires_in=timedelta(minutes=30))
    later = NOW + timedelta(hours=1)
    result = guard(offer(), four_makers + [expired], KEY, later, reliability)
    assert not result.ok and "only 240 of 300" in result.reason
    assert result.rejected_mandates["m5"] == "expired"


def test_price_below_floors_plus_fee_refused(four_makers, reliability):
    mandates = four_makers + [make_mandate("m5", "maker5")]
    assert guard(offer(price=FULL_PRICE), mandates, KEY, NOW, reliability).ok
    result = guard(offer(price=FULL_PRICE - 1), mandates, KEY, NOW, reliability)
    assert not result.ok
    assert result.decision is Decision.PRICE_TOO_LOW


def test_price_refusal_does_not_leak_floors(four_makers, reliability):
    mandates = four_makers + [make_mandate("m5", "maker5")]
    result = guard(offer(price=1000), mandates, KEY, NOW, reliability)
    for secret in (str(FLOOR), str(300 * FLOOR), str(FULL_PRICE), "200", "6600"):
        assert secret not in result.reason
    assert not re.search(r"maker\d|\bm\d", result.reason)


def test_price_bound_can_pick_cheaper_makers(reliability):
    # Six makers can cover; one is expensive. A price that only fits without her must still pass.
    mandates = [make_mandate(f"m{i}", f"maker{i}") for i in range(1, 6)]
    mandates.append(make_mandate("m6", "maker6", floor=FLOOR * 3))
    result = guard(offer(), mandates, KEY, NOW, {**reliability, "maker6": 0.99})
    assert result.ok
    assert "maker6" not in result.plan.makers


def test_earlier_date_refused(four_makers, reliability):
    mandates = four_makers + [make_mandate("m5", "maker5")]  # all ready 2026-12-15
    result = guard(offer(deadline=date(2026, 12, 10)), mandates, KEY, NOW, reliability)
    assert not result.ok
    assert result.decision is Decision.DATE_TOO_EARLY
    assert result.earliest_full_date == date(2026, 12, 15)
    assert "earlier than signed windows" in result.reason


def test_late_mandate_not_counted_for_early_date(four_makers, reliability):
    late = make_mandate("m5", "maker5", ready_by=date(2026, 12, 25))
    result = guard(offer(), four_makers + [late], KEY, NOW, reliability)
    assert not result.ok
    assert result.decision is Decision.DATE_TOO_EARLY
    assert result.earliest_full_date == date(2026, 12, 25)


def test_share_cap_explained(reliability):
    big = [make_mandate("m1", "maker1", qty=300), make_mandate("m2", "maker2", qty=300)]
    result = guard(offer(), big, KEY, NOW, reliability)
    assert not result.ok
    assert "only 240 of 300" in result.reason
    assert "no maker may carry more than 120" in result.reason


def test_other_design_class_ignored(four_makers, reliability):
    other = make_mandate("m5", "maker5", design="ilkal-saree")
    result = guard(offer(), four_makers + [other], KEY, NOW, reliability)
    assert not result.ok and "only 240 of 300" in result.reason


def test_committed_capacity_not_double_sold(four_makers, reliability):
    mandates = four_makers + [make_mandate("m5", "maker5")]
    result = guard(offer(), mandates, KEY, NOW, reliability, committed={"m5": 60})
    assert not result.ok and "only 240 of 300" in result.reason


def test_invalid_offers_refused(four_makers, reliability):
    for bad in (offer(qty=0), offer(qty=-5), offer(price=0), offer(design="")):
        result = guard(bad, four_makers, KEY, NOW, reliability)
        assert not result.ok and result.decision is Decision.INVALID_OFFER


def test_guard_is_deterministic(four_makers, reliability):
    mandates = four_makers + [make_mandate("m5", "maker5"), make_mandate("m6", "maker6")]
    a = guard(offer(), mandates, KEY, NOW, reliability)
    b = guard(offer(), mandates, KEY, NOW, reliability)
    assert a.plan == b.plan


def test_fee_is_configurable(four_makers, reliability):
    mandates = four_makers + [make_mandate("m5", "maker5")]
    no_fee = GuardConfig(fee_bps=0)
    assert guard(offer(price=300 * FLOOR), mandates, KEY, NOW, reliability, no_fee).ok
    assert not guard(offer(price=300 * FLOOR - 1), mandates, KEY, NOW, reliability, no_fee).ok
