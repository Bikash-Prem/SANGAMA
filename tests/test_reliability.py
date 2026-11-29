from datetime import date

import pytest

from core.allocator import Plan, PlanLine
from core.reliability import History, calibration, p_on_time, reliability_means


def plan_of(*makers):
    return Plan("d", date(2026, 12, 20), 60 * len(makers),
                tuple(PlanLine(f"m-{k}", k, 60) for k in makers))


def test_good_history_beats_new_maker():
    good = {"a": History(on_time=48, late=2)}
    new = {"a": History()}
    assert p_on_time(plan_of("a"), good).p > 0.9
    assert abs(p_on_time(plan_of("a"), new).p - 0.5) < 0.02


def test_more_makers_lower_probability():
    h = {k: History(on_time=18, late=2) for k in "abcde"}
    assert p_on_time(plan_of("a", "b", "c", "d", "e"), h).p < p_on_time(plan_of("a", "b"), h).p


def test_analytic_match_independent_makers():
    # Posterior mean of Beta(19, 3) is 19/22; with independence, P(all) = (19/22)^2.
    h = {k: History(on_time=18, late=2) for k in "ab"}
    est = p_on_time(plan_of("a", "b"), h, n_sims=200_000, seed=1)
    assert est.p == pytest.approx((19 / 22) ** 2, abs=0.01)
    assert est.ci_low <= est.p <= est.ci_high


def test_seeded_is_reproducible():
    h = {"a": History(5, 1)}
    assert p_on_time(plan_of("a"), h, seed=7).p == p_on_time(plan_of("a"), h, seed=7).p


def test_common_shock_lowers_probability():
    h = {"a": History(100, 0)}
    assert p_on_time(plan_of("a"), h, common_shock=0.3).p < p_on_time(plan_of("a"), h).p - 0.2


def test_reliability_means():
    assert reliability_means({"a": History(3, 1)}) == {"a": pytest.approx(4 / 6)}


def test_calibration_perfect_and_bad():
    assert calibration([1.0, 0.0], [True, False]).brier == 0.0
    assert calibration([1.0, 0.0], [False, True]).brier == 1.0
    cal = calibration([0.9] * 10, [True] * 9 + [False])
    assert cal.bins[-1][2] == pytest.approx(0.9)
