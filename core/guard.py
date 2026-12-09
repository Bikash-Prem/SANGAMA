"""The guard: the single door every offer must pass through.

Policy enforcement point. An LLM (or a human) may *propose* an offer. Only an
offer the guard approves may reach a buyer, the ledger or payments. The guard
is deterministic: same inputs, same answer, no model calls.

The guard trusts nothing it is handed:
  * it re-verifies every mandate signature and expiry itself;
  * it re-derives the plan itself; a proposed plan is never accepted as input;
  * it checks price against private floors without revealing them.

Refusal reasons are written so they are safe to show a buyer: they never
contain a floor, a sum of floors, or a maker's identity.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum

from core import allocator
from core.allocator import Plan
from core.mandates import Mandate, valid_mandates


class Decision(str, Enum):
    APPROVED = "APPROVED"
    SHORT = "SHORT"                    # not every piece is signed for that date
    DATE_TOO_EARLY = "DATE_TOO_EARLY"  # enough is signed, but only for a later date
    PRICE_TOO_LOW = "PRICE_TOO_LOW"
    INVALID_OFFER = "INVALID_OFFER"


@dataclass(frozen=True)
class Offer:
    """What someone proposes to tell the buyer. Total price in paise."""

    order_id: str
    design_class: str
    qty: int
    deadline: date
    price_paise: int


@dataclass(frozen=True)
class GuardConfig:
    fee_bps: int = allocator.DEFAULT_FEE_BPS
    max_share: float = allocator.DEFAULT_MAX_SHARE
    min_lot: int = allocator.DEFAULT_MIN_LOT


@dataclass(frozen=True)
class GuardResult:
    ok: bool
    reason: str
    plan: Plan | None
    decision: Decision
    covered_qty: int = 0                 # firm pieces available for this date
    earliest_full_date: date | None = None
    rejected_mandates: Mapping[str, str] = field(default_factory=dict)

    def __iter__(self) -> Iterator:
        """Unpacks as the spec's (ok, reason, plan)."""
        return iter((self.ok, self.reason, self.plan))


def guard(
    offer: Offer,
    mandates: Iterable[Mandate],
    key: bytes,
    now: datetime,
    reliability: Mapping[str, float],
    config: GuardConfig = GuardConfig(),
    committed: Mapping[str, int] | None = None,
) -> GuardResult:
    committed = committed or {}

    problem = _validate_offer(offer)
    if problem:
        return GuardResult(False, problem, None, Decision.INVALID_OFFER)

    good, rejected = valid_mandates(mandates, key, now)
    same_design = [m for m in good if m.design_class == offer.design_class]

    at_date = allocator.eligible_mandates(same_design, offer.design_class, offer.deadline)
    cov = allocator.coverage(at_date, offer.qty, config.max_share, committed)

    if cov.coverable_qty < offer.qty:
        earliest = _earliest_full_date(same_design, offer, config, committed)
        if earliest is not None and earliest > offer.deadline:
            return GuardResult(
                False,
                f"requested date {offer.deadline.isoformat()} is earlier than signed windows; "
                f"all {offer.qty} pieces are signed only for {earliest.isoformat()}",
                None, Decision.DATE_TOO_EARLY, cov.coverable_qty, earliest, rejected,
            )
        reason = f"only {cov.coverable_qty} of {offer.qty} are signed for {offer.deadline.isoformat()}"
        if cov.signed_qty >= offer.qty:
            reason += f" (no maker may carry more than {cov.share_cap} pieces of this order)"
        return GuardResult(False, reason, None, Decision.SHORT, cov.coverable_qty, earliest, rejected)

    result = allocator.allocate(
        at_date, offer.design_class, offer.qty, offer.deadline, reliability,
        price_paise=offer.price_paise, fee_bps=config.fee_bps,
        max_share=config.max_share, min_lot=config.min_lot, committed=committed,
    )
    if result.status == "price_infeasible":
        return GuardResult(
            False,
            "price is below what the signed makers accept plus the coordinator fee",
            None, Decision.PRICE_TOO_LOW, cov.coverable_qty, offer.deadline, rejected,
        )
    if result.plan is None:
        # Should be unreachable: coverage said feasible and price was not the cause.
        return GuardResult(
            False, f"no valid plan ({result.status})", None,
            Decision.SHORT, cov.coverable_qty, None, rejected,
        )
    return GuardResult(
        True, "approved", result.plan, Decision.APPROVED,
        offer.qty, offer.deadline, rejected,
    )


def _validate_offer(offer: Offer) -> str:
    if not isinstance(offer.qty, int) or isinstance(offer.qty, bool) or offer.qty <= 0:
        return "quantity must be a positive whole number"
    if not isinstance(offer.price_paise, int) or isinstance(offer.price_paise, bool) or offer.price_paise <= 0:
        return "price must be a positive whole number of paise"
    if not offer.design_class:
        return "design class is required"
    if not isinstance(offer.deadline, date):
        return "deadline must be a date"
    return ""


def _earliest_full_date(
    mandates: list[Mandate],
    offer: Offer,
    config: GuardConfig,
    committed: Mapping[str, int],
) -> date | None:
    """Earliest ready_by date at which the whole order could be covered, or None."""
    for d in sorted({m.ready_by for m in mandates}):
        pool = [m for m in mandates if m.ready_by <= d]
        if allocator.coverage(pool, offer.qty, config.max_share, committed).coverable_qty >= offer.qty:
            return d
    return None


def guard_replan(
    design_class: str,
    order_qty: int,
    deadline: date,
    kept_by_maker: Mapping[str, int],
    gap_qty: int,
    floor_budget: int,
    mandates: Iterable[Mandate],
    key: bytes,
    now: datetime,
    reliability: Mapping[str, float],
    config: GuardConfig = GuardConfig(),
    committed: Mapping[str, int] | None = None,
) -> GuardResult:
    """The same door, for re-planning after a withdrawal or a failed lot.

    Lines already approved by their makers are kept untouched. Only ``gap_qty``
    is re-sourced, from freshly verified mandates, so that:
      * the per-maker share cap is measured against the whole order
        (a maker already in the order has only ``cap - kept`` headroom);
      * the new lines' floors fit inside ``floor_budget``: the money left for
        makers after kept lines and pay already owed for finished stages.
    """
    committed = committed or {}
    if gap_qty <= 0:
        return GuardResult(False, "nothing to re-plan", None, Decision.INVALID_OFFER)
    good, rejected = valid_mandates(mandates, key, now)
    pool = allocator.eligible_mandates(good, design_class, deadline)
    cap = allocator.share_cap(order_qty, config.max_share)
    caps = {k: cap - q for k, q in kept_by_maker.items()}
    cov = allocator.coverage(pool, gap_qty, 1.0, committed, {**{m.maker_id: cap for m in pool}, **caps})
    if cov.coverable_qty < gap_qty:
        firm = order_qty - gap_qty + cov.coverable_qty
        return GuardResult(
            False,
            f"only {firm} of {order_qty} are signed for {deadline.isoformat()}; "
            f"{gap_qty - cov.coverable_qty} still being sourced",
            None, Decision.SHORT, firm, None, rejected,
        )
    result = allocator.allocate(
        pool, design_class, gap_qty, deadline, reliability,
        max_share=1.0, min_lot=config.min_lot, committed=committed,
        maker_caps={**{m.maker_id: cap for m in pool}, **caps},
        floor_budget=max(0, floor_budget),
    )
    if result.status == "price_infeasible":
        return GuardResult(
            False, "spare signed makers do not fit inside the agreed price",
            None, Decision.PRICE_TOO_LOW, order_qty - gap_qty, None, rejected,
        )
    if result.plan is None:
        return GuardResult(False, f"no valid re-plan ({result.status})", None,
                           Decision.SHORT, order_qty - gap_qty, None, rejected)
    return GuardResult(True, "approved", result.plan, Decision.APPROVED, order_qty, deadline, rejected)
