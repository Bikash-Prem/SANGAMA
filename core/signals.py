"""Market signals shown to makers.

Privacy by design and competition law shape this module:
  * k-anonymity: nothing is shown unless at least K distinct makers contribute.
  * Prices come from SETTLED orders only. Quotes, asks and floors never feed in.
  * Only the middle half (25th to 75th percentile) is shown, rounded outward.
  * Publication is delayed, so one fresh settlement cannot be singled out.
  * There is NO collective price floor or recommended price. This is a
    descriptive range of past settlements, not advice on what to charge.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

import numpy as np

K_ANON = 5                       # minimum distinct makers (spec)
PRICE_ROUND_PAISE = 1000         # ASSUMED: round to Rs 10
PUBLICATION_DELAY = timedelta(days=7)  # ASSUMED


@dataclass(frozen=True)
class SettledLine:
    """One maker's share of one order, as recorded by the ledger."""

    order_id: str
    maker_id: str
    design_class: str
    unit_price_paise: int
    settled_at: datetime
    status: str  # only "SETTLED" counts


@dataclass(frozen=True)
class PriceRange:
    low_paise: int
    high_paise: int
    n_makers: int  # reported as ">= K" in UIs, never exact if small
    label: str = "middle half of settled prices, rounded; past settlements, not a recommended price"


def price_range(
    lines: Iterable[SettledLine],
    design_class: str,
    now: datetime,
    k: int = K_ANON,
    delay: timedelta = PUBLICATION_DELAY,
    round_to: int = PRICE_ROUND_PAISE,
) -> PriceRange | None:
    """Middle half of settled unit prices, or None if fewer than k makers."""
    cutoff = now - delay
    rows = [
        l for l in lines
        if l.status == "SETTLED" and l.design_class == design_class and l.settled_at <= cutoff
    ]
    makers = {l.maker_id for l in rows}
    if len(makers) < k:
        return None
    # One value per maker (her median) so a prolific maker cannot dominate or be inferred.
    per_maker: dict[str, list[int]] = {}
    for l in rows:
        per_maker.setdefault(l.maker_id, []).append(l.unit_price_paise)
    values = np.array([np.median(v) for v in per_maker.values()], dtype=float)
    q1, q3 = np.percentile(values, [25, 75])
    low = int(np.floor(q1 / round_to) * round_to)
    high = int(np.ceil(q3 / round_to) * round_to)
    return PriceRange(low_paise=low, high_paise=high, n_makers=len(makers))


class Headroom(str, Enum):
    SUPPRESSED = "SUPPRESSED"   # fewer than k makers have signed; say nothing
    NONE = "NONE"               # signed capacity already meets open requests
    SOME = "SOME"               # open requests exceed capacity by up to 50%
    HIGH = "HIGH"               # open requests exceed capacity by more than 50%


def headroom_band(
    open_request_qty: int,
    signed_capacity_by_maker: Mapping[str, int],
    k: int = K_ANON,
) -> Headroom:
    """Coarse band of (open requests - signed capacity). Never a raw number."""
    contributors = [q for q in signed_capacity_by_maker.values() if q > 0]
    if len(contributors) < k:
        return Headroom.SUPPRESSED
    capacity = sum(contributors)
    gap = open_request_qty - capacity
    if gap <= 0:
        return Headroom.NONE
    # ASSUMED threshold: 50% of current capacity separates SOME from HIGH.
    return Headroom.SOME if gap <= 0.5 * capacity else Headroom.HIGH
