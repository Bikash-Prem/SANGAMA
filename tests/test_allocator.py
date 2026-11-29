import random
from datetime import date, timedelta

import pytest

from core.allocator import allocate, coverage, floor_budget_paise, share_cap
from tests.conftest import DEADLINE, DESIGN, FLOOR, make_mandate


def test_no_maker_exceeds_signed_qty_or_share_randomised():
    rng = random.Random(42)
    for trial in range(60):
        n = rng.randint(3, 12)
        mandates = []
        for i in range(n):
            maker = f"maker{rng.randint(1, n)}"  # some makers hold several mandates
            mandates.append(make_mandate(
                f"t{trial}-m{i}", maker, qty=rng.randint(5, 150),
                ready_by=DEADLINE - timedelta(days=rng.randint(-3, 10)),
            ))
        qty = rng.randint(20, 400)
        max_share = rng.choice([0.25, 0.4, 0.6, 1.0])
        rel = {m.maker_id: rng.uniform(0.5, 1.0) for m in mandates}
        result = allocate(mandates, DESIGN, qty, DEADLINE, rel, max_share=max_share)
        cap = share_cap(qty, max_share)
        eligible = [m for m in mandates if m.ready_by <= DEADLINE]
        assert (result.plan is not None) == (coverage(eligible, qty, max_share).coverable_qty >= qty)
        if result.plan is None:
            continue
        by_id = {m.mandate_id: m for m in mandates}
        assert result.plan.covered_qty == qty
        for line in result.plan.lines:
            assert line.qty <= by_id[line.mandate_id].qty
            assert by_id[line.mandate_id].ready_by <= DEADLINE
        for q in result.plan.qty_by_maker().values():
            assert q <= cap


def test_prefers_reliable_makers():
    mandates = [make_mandate(f"m{i}", f"maker{i}", qty=100) for i in range(1, 5)]
    rel = {"maker1": 0.95, "maker2": 0.95, "maker3": 0.95, "maker4": 0.40}
    plan = allocate(mandates, DESIGN, 300, DEADLINE, rel, max_share=1.0).plan
    assert "maker4" not in plan.makers


def test_prefers_fewer_makers():
    mandates = [make_mandate(f"m{i}", f"maker{i}", qty=100) for i in range(1, 7)]
    rel = {f"maker{i}": 0.9 for i in range(1, 7)}
    plan = allocate(mandates, DESIGN, 200, DEADLINE, rel, max_share=1.0).plan
    assert len(plan.makers) == 2


def test_late_mandate_filtered_even_if_passed_directly():
    mandates = [make_mandate("m1", "maker1", qty=300, ready_by=DEADLINE + timedelta(days=1))]
    result = allocate(mandates, DESIGN, 100, DEADLINE, {}, max_share=1.0)
    assert result.plan is None and result.status == "no_cover"


def test_committed_reduces_remaining():
    mandates = [make_mandate("m1", "maker1", qty=100)]
    assert allocate(mandates, DESIGN, 100, DEADLINE, {}, max_share=1.0).plan is not None
    r = allocate(mandates, DESIGN, 100, DEADLINE, {}, max_share=1.0, committed={"m1": 1})
    assert r.plan is None


def test_price_infeasible_status():
    mandates = [make_mandate("m1", "maker1", qty=100)]
    r = allocate(mandates, DESIGN, 100, DEADLINE, {}, max_share=1.0, price_paise=100 * FLOOR, fee_bps=1000)
    assert r.status == "price_infeasible"


def test_plan_carries_no_floor():
    mandates = [make_mandate(f"m{i}", f"maker{i}", floor=31_337) for i in range(1, 6)]
    plan = allocate(mandates, DESIGN, 300, DEADLINE, {}).plan
    assert "31337" not in repr(plan)


@pytest.mark.parametrize("price,fee,expected", [(11_000, 1000, 10_000), (10_999, 1000, 9_999), (5, 0, 5)])
def test_floor_budget_rounds_down(price, fee, expected):
    assert floor_budget_paise(price, fee) == expected
