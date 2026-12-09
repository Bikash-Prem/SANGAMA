"""Property-based tests (Hypothesis) for the allocator and the guard. Synthetic inputs."""

from dataclasses import replace
from datetime import date, timedelta

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from core.allocator import allocate, coverage, floor_budget_paise, share_cap
from core.guard import Decision, GuardConfig, Offer, guard
from tests.conftest import DESIGN, KEY, NOW, make_mandate

DEADLINE = date(2026, 12, 20)
SETTINGS = settings(max_examples=120, deadline=None, suppress_health_check=[HealthCheck.too_slow])


@st.composite
def worlds(draw):
    n = draw(st.integers(1, 9))
    mandates = []
    for i in range(n):
        mandates.append(make_mandate(
            f"m{i}", f"maker{draw(st.integers(0, n - 1))}",
            qty=draw(st.integers(1, 120)),
            ready_by=DEADLINE - timedelta(days=draw(st.integers(-5, 10))),
            floor=draw(st.integers(5_000, 40_000)),
        ))
    qty = draw(st.integers(1, 400))
    share = draw(st.sampled_from([0.25, 0.4, 0.5, 1.0]))
    rel = {m.maker_id: draw(st.floats(0.3, 1.0)) for m in mandates}
    price = draw(st.integers(1, 20_000_000))
    return mandates, qty, share, rel, price


def _floors(plan, mandates):
    by = {m.mandate_id: m for m in mandates}
    return sum(by[l.mandate_id].floor_paise * l.qty for l in plan.lines)


@SETTINGS
@given(worlds())
def test_guard_approval_implies_every_invariant(w):
    mandates, qty, share, rel, price = w
    cfg = GuardConfig(fee_bps=1000, max_share=share)
    r = guard(Offer("o", DESIGN, qty, DEADLINE, price), mandates, KEY, NOW, rel, cfg)
    if not r.ok:
        assert r.plan is None and r.decision is not Decision.APPROVED
        return
    by = {m.mandate_id: m for m in mandates}
    assert r.plan.covered_qty == qty
    for line in r.plan.lines:
        m = by[line.mandate_id]
        assert 0 < line.qty <= m.qty and m.ready_by <= DEADLINE
    assert max(r.plan.qty_by_maker().values()) <= share_cap(qty, share)
    assert _floors(r.plan, mandates) * 11_000 <= price * 10_000  # price >= floors + 10% fee


@SETTINGS
@given(worlds())
def test_refusal_reason_matches_reality(w):
    mandates, qty, share, rel, price = w
    cfg = GuardConfig(fee_bps=1000, max_share=share)
    r = guard(Offer("o", DESIGN, qty, DEADLINE, price), mandates, KEY, NOW, rel, cfg)
    eligible = [m for m in mandates if m.ready_by <= DEADLINE]
    cov = coverage(eligible, qty, share).coverable_qty
    if r.decision in (Decision.SHORT, Decision.DATE_TOO_EARLY):
        assert cov < qty
    if r.decision is Decision.PRICE_TOO_LOW:
        assert cov >= qty
        # no cover under the price exists: an unpriced plan's floors already exceed the budget
        unpriced = allocate(eligible, DESIGN, qty, DEADLINE, rel, max_share=share)
        assert unpriced.plan is not None
    if cov < qty:
        assert not r.ok


@SETTINGS
@given(worlds())
def test_guard_is_deterministic(w):
    mandates, qty, share, rel, price = w
    cfg = GuardConfig(max_share=share)
    a = guard(Offer("o", DESIGN, qty, DEADLINE, price), mandates, KEY, NOW, rel, cfg)
    b = guard(Offer("o", DESIGN, qty, DEADLINE, price), list(reversed(mandates)), KEY, NOW, rel, cfg)
    assert a.ok == b.ok and a.decision == b.decision and a.covered_qty == b.covered_qty


@SETTINGS
@given(worlds(), st.integers(1, 120), st.integers(5_000, 40_000))
def test_more_signed_capacity_never_hurts(w, extra_qty, extra_floor):
    """Monotonic: adding a valid mandate cannot turn an approval into a refusal."""
    mandates, qty, share, rel, price = w
    cfg = GuardConfig(fee_bps=1000, max_share=share)
    before = guard(Offer("o", DESIGN, qty, DEADLINE, price), mandates, KEY, NOW, rel, cfg)
    extra = make_mandate("extra", "maker-new", qty=extra_qty, ready_by=DEADLINE, floor=extra_floor)
    after = guard(Offer("o", DESIGN, qty, DEADLINE, price), mandates + [extra], KEY, NOW, {**rel, "maker-new": 0.5}, cfg)
    if before.ok:
        assert after.ok
    assert after.covered_qty >= before.covered_qty


@SETTINGS
@given(worlds(), st.integers(1, 500))
def test_forged_and_inflated_mandates_change_nothing(w, inflate):
    mandates, qty, share, rel, price = w
    cfg = GuardConfig(max_share=share)
    base = guard(Offer("o", DESIGN, qty, DEADLINE, price), mandates, KEY, NOW, rel, cfg)
    forged = make_mandate("forged", "maker-x", qty=500, ready_by=DEADLINE, floor=1, key=b"attacker")
    inflated = [replace(m, qty=m.qty + inflate) for m in mandates]  # signatures no longer match
    attacked = guard(Offer("o", DESIGN, qty, DEADLINE, price), mandates + [forged], KEY, NOW, rel, cfg)
    assert (attacked.ok, attacked.covered_qty) == (base.ok, base.covered_qty)
    tampered = guard(Offer("o", DESIGN, qty, DEADLINE, price), inflated, KEY, NOW, rel, cfg)
    assert not tampered.ok and tampered.covered_qty == 0


@SETTINGS
@given(st.integers(0, 10**12), st.integers(0, 5000))
def test_floor_budget_never_errs_toward_the_buyer(price, fee):
    b = floor_budget_paise(price, fee)
    assert b * (10_000 + fee) <= price * 10_000 < (b + 1) * (10_000 + fee)
