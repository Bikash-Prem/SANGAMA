"""Allocation: which maker makes how many pieces.

Mixed-integer program solved with SciPy ``milp`` (HiGHS).

Variables
    x_j  integer, pieces taken from mandate j        0 <= x_j <= remaining_j
    y_k  binary, maker k is used at all

Constraints
    sum_j x_j == Q                                   cover the whole order
    sum_{j in k} x_j <= cap_k * y_k                  per-maker share cap
    sum_{j in k} x_j >= min_lot * y_k                no token allocations
    sum_j floor_j * x_j <= floor_budget              (only if a price is given)

Objective (minimise)
    sum_j (1 - r_k(j)) * x_j  +  maker_penalty * sum_k y_k

``(1 - r) * x`` is the expected number of late pieces under a linear proxy, so
the solver prefers reliable makers. ``maker_penalty`` makes each extra maker
cost something, so it prefers fewer makers. The true all-pieces-on-time
probability is computed afterwards by Monte Carlo (reliability.p_on_time).

Only mandates that are already verified, match the design class, and are ready
on or before the deadline may be passed in; ``eligible_mandates`` does that
filtering. The allocator never sees an unverified mandate.

Private floors are used inside the solver and are NOT copied into the Plan.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from core.mandates import Mandate

# ASSUMED defaults. None of these come from field data. Tune in the pilot.
DEFAULT_MAX_SHARE = 0.40          # no maker carries more than 40% of one order
DEFAULT_MIN_LOT = 1               # smallest allocation to a maker who is used
DEFAULT_MAKER_PENALTY_FRAC = 0.02 # adding a maker must save >= 2% of Q expected-late pieces
DEFAULT_RELIABILITY = 0.5         # used only if a maker has no reliability estimate at all
DEFAULT_FEE_BPS = 1000            # coordinator fee: 10% on top of the sum of floors


@dataclass(frozen=True)
class PlanLine:
    mandate_id: str
    maker_id: str
    qty: int


@dataclass(frozen=True)
class Plan:
    """A covering allocation. Deliberately carries no prices or floors."""

    design_class: str
    deadline: date
    requested_qty: int
    lines: tuple[PlanLine, ...]

    @property
    def covered_qty(self) -> int:
        return sum(line.qty for line in self.lines)

    @property
    def makers(self) -> tuple[str, ...]:
        return tuple(sorted({line.maker_id for line in self.lines}))

    def qty_by_maker(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for line in self.lines:
            out[line.maker_id] = out.get(line.maker_id, 0) + line.qty
        return out


@dataclass(frozen=True)
class AllocationResult:
    plan: Plan | None
    status: str  # "ok" | "no_cover" | "price_infeasible" | "infeasible"
    detail: str = ""


@dataclass(frozen=True)
class Coverage:
    """How much of the order could be covered at all, ignoring price."""

    signed_qty: int        # sum of remaining signed quantity on eligible mandates
    coverable_qty: int     # after applying the per-maker share cap
    share_cap: int


def share_cap(qty: int, max_share: float) -> int:
    if not 0 < max_share <= 1:
        raise ValueError("max_share must be in (0, 1]")
    return max(1, int(np.floor(max_share * qty + 1e-9)))


def floor_budget_paise(price_paise: int, fee_bps: int) -> int:
    """Largest sum of floors that a total price can carry after the fee.

    price >= floors * (1 + fee)  <=>  floors <= price * 10000 / (10000 + fee_bps)
    Integer arithmetic, rounded down, so the guard never errs toward the buyer.
    """
    if price_paise < 0 or fee_bps < 0:
        raise ValueError("price and fee must be non-negative")
    return (price_paise * 10000) // (10000 + fee_bps)


def eligible_mandates(
    verified: Iterable[Mandate],
    design_class: str,
    deadline: date,
) -> list[Mandate]:
    """Verified mandates for this design that are ready on or before the deadline."""
    return sorted(
        (m for m in verified if m.design_class == design_class and m.ready_by <= deadline),
        key=lambda m: m.mandate_id,
    )


def _remaining(m: Mandate, committed: Mapping[str, int]) -> int:
    return max(0, m.qty - int(committed.get(m.mandate_id, 0)))


def coverage(
    mandates: Iterable[Mandate],
    qty: int,
    max_share: float = DEFAULT_MAX_SHARE,
    committed: Mapping[str, int] | None = None,
    maker_caps: Mapping[str, int] | None = None,
) -> Coverage:
    """Exact maximum coverable quantity (the constraints are separable per maker).

    ``maker_caps`` overrides the share cap for named makers (used by re-planning,
    where a maker already in the order has less headroom under the cap).
    """
    committed = committed or {}
    maker_caps = maker_caps or {}
    cap = share_cap(qty, max_share)
    per_maker: dict[str, int] = {}
    for m in mandates:
        per_maker[m.maker_id] = per_maker.get(m.maker_id, 0) + _remaining(m, committed)
    signed = sum(per_maker.values())
    coverable = min(qty, sum(min(v, max(0, maker_caps.get(k, cap))) for k, v in per_maker.items()))
    return Coverage(signed_qty=signed, coverable_qty=coverable, share_cap=cap)


def allocate(
    mandates: Iterable[Mandate],
    design_class: str,
    qty: int,
    deadline: date,
    reliability: Mapping[str, float],
    *,
    price_paise: int | None = None,
    fee_bps: int = DEFAULT_FEE_BPS,
    max_share: float = DEFAULT_MAX_SHARE,
    min_lot: int = DEFAULT_MIN_LOT,
    maker_penalty: float | None = None,
    committed: Mapping[str, int] | None = None,
    maker_caps: Mapping[str, int] | None = None,
    floor_budget: int | None = None,
) -> AllocationResult:
    """Solve the allocation MIP over already-verified mandates.

    ``mandates`` must already have passed ``mandates.verify``. This function
    re-applies the design-class and deadline filter itself, so a caller cannot
    sneak in a late mandate.

    Price bound: give ``price_paise`` (fee is taken off) or, for re-planning,
    ``floor_budget`` directly (the most the new lines' floors may sum to).
    """
    if qty <= 0:
        raise ValueError("qty must be positive")
    if price_paise is not None and floor_budget is not None:
        raise ValueError("give price_paise or floor_budget, not both")
    committed = committed or {}
    maker_caps = dict(maker_caps or {})
    pool = [m for m in eligible_mandates(mandates, design_class, deadline) if _remaining(m, committed) > 0]

    cov = coverage(pool, qty, max_share, committed, maker_caps)
    if cov.coverable_qty < qty:
        return AllocationResult(None, "no_cover", f"coverable {cov.coverable_qty} of {qty}")

    makers = sorted({m.maker_id for m in pool})
    maker_index = {k: i for i, k in enumerate(makers)}
    n_x, n_y = len(pool), len(makers)
    n = n_x + n_y
    cap = cov.share_cap
    caps = {k: max(0, maker_caps.get(k, cap)) for k in makers}
    budget = floor_budget if floor_budget is not None else (
        floor_budget_paise(price_paise, fee_bps) if price_paise is not None else None
    )
    penalty = DEFAULT_MAKER_PENALTY_FRAC * qty if maker_penalty is None else maker_penalty

    # Objective
    c = np.zeros(n)
    for j, m in enumerate(pool):
        r = float(reliability.get(m.maker_id, DEFAULT_RELIABILITY))
        r = min(1.0, max(0.0, r))
        c[j] = 1.0 - r
    c[n_x:] = penalty

    rows: list[np.ndarray] = []
    lo: list[float] = []
    hi: list[float] = []

    # Cover exactly Q.
    row = np.zeros(n)
    row[:n_x] = 1
    rows.append(row); lo.append(qty); hi.append(qty)

    # Per-maker share cap and min lot, linked to y_k.
    for k, i in maker_index.items():
        upper = np.zeros(n)
        lower = np.zeros(n)
        for j, m in enumerate(pool):
            if m.maker_id == k:
                upper[j] = 1
                lower[j] = 1
        upper[n_x + i] = -caps[k]
        lower[n_x + i] = -min(min_lot, max(caps[k], 0))
        rows.append(upper); lo.append(-np.inf); hi.append(0)
        rows.append(lower); lo.append(0); hi.append(np.inf)

    # Price: sum of floors must fit inside price minus fee.
    if budget is not None:
        row = np.zeros(n)
        for j, m in enumerate(pool):
            row[j] = m.floor_paise
        rows.append(row); lo.append(-np.inf); hi.append(budget)

    ub = np.array([_remaining(m, committed) for m in pool] + [1] * n_y, dtype=float)
    res = milp(
        c=c,
        constraints=LinearConstraint(np.vstack(rows), np.array(lo), np.array(hi)),
        integrality=np.ones(n),
        bounds=Bounds(np.zeros(n), ub),
    )
    if res.status != 0 or res.x is None:
        if budget is not None:
            # Cover is feasible without price (checked above), so price is the binding constraint.
            unpriced = allocate(
                pool, design_class, qty, deadline, reliability,
                fee_bps=fee_bps, max_share=max_share, min_lot=min_lot,
                maker_penalty=penalty, committed=committed, maker_caps=maker_caps,
            )
            if unpriced.plan is not None:
                return AllocationResult(None, "price_infeasible", "price below signed floors plus fee")
        return AllocationResult(None, "infeasible", res.message)

    x = np.rint(res.x[:n_x]).astype(int)
    lines = tuple(
        PlanLine(mandate_id=m.mandate_id, maker_id=m.maker_id, qty=int(x[j]))
        for j, m in enumerate(pool)
        if x[j] > 0
    )
    plan = Plan(design_class=design_class, deadline=deadline, requested_qty=qty, lines=lines)
    _assert_plan_invariants(plan, pool, caps, committed, budget)
    return AllocationResult(plan, "ok")


def _assert_plan_invariants(
    plan: Plan,
    pool: list[Mandate],
    caps: Mapping[str, int],
    committed: Mapping[str, int],
    budget: int | None,
) -> None:
    """Belt and braces: re-check the solver output with plain arithmetic."""
    by_id = {m.mandate_id: m for m in pool}
    if plan.covered_qty != plan.requested_qty:
        raise AssertionError("plan does not cover the order exactly")
    for line in plan.lines:
        m = by_id[line.mandate_id]
        if line.qty > _remaining(m, committed):
            raise AssertionError(f"plan exceeds signed qty on {m.mandate_id}")
        if m.ready_by > plan.deadline:
            raise AssertionError(f"plan uses late mandate {m.mandate_id}")
    for maker, q in plan.qty_by_maker().items():
        if q > caps[maker]:
            raise AssertionError(f"plan exceeds share cap for {maker}")
    if budget is not None:
        floors = sum(by_id[l.mandate_id].floor_paise * l.qty for l in plan.lines)
        if floors > budget:
            raise AssertionError("plan price below floors plus fee")
