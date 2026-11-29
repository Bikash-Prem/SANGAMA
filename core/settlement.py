"""Maker pay, staged production and settlement arithmetic. Integer paise only.

Pay rule (pro-rata to floors):
    B = largest floor sum the price carries after the coordinator fee
    unit_pay_j = floor_j * B // F,  where F = sum of floors in the plan
Every maker therefore earns at least her own floor, the surplus is shared in
proportion to what each asked, and the coordinator fee is whatever remains.
Unit pay is fixed when the maker approves her line and never changes after.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from core.allocator import floor_budget_paise

# ASSUMED stage weights in basis points of a piece's value (sum 10000).
# Not field-measured. Channapatna toys are made in stages; other crafts
# (weaving, clay, metal) register their own; unknown crafts get GENERIC_STAGES.
STAGES: dict[str, tuple[tuple[str, int], ...]] = {
    "channapatna": (("turning", 5000), ("lacquering", 3500), ("finishing", 1500)),
    "ilkal": (("warping", 2000), ("weaving", 7000), ("finishing", 1000)),
}
GENERIC_STAGES: tuple[tuple[str, int], ...] = (("making", 8500), ("finishing", 1500))


def stages_for(design_class: str) -> tuple[tuple[str, int], ...]:
    craft = design_class.split("-", 1)[0].lower()
    return STAGES.get(craft, GENERIC_STAGES)


def final_stage(design_class: str) -> str:
    return stages_for(design_class)[-1][0]


@dataclass(frozen=True)
class PricedLine:
    mandate_id: str
    maker_id: str
    qty: int
    floor_paise: int


def unit_pays(lines: Sequence[PricedLine], maker_budget: int) -> dict[str, int]:
    """{mandate_id: unit pay}. Requires sum of floors <= maker_budget."""
    total_qty = sum(l.qty for l in lines)
    floors = sum(l.floor_paise * l.qty for l in lines)
    if total_qty == 0:
        return {}
    if floors > maker_budget:
        raise ValueError("floors exceed budget; the guard should have refused this")
    out = {}
    for l in lines:
        if floors == 0:
            out[l.mandate_id] = maker_budget // total_qty
        else:
            out[l.mandate_id] = l.floor_paise * maker_budget // floors
    return out


def maker_budget(price_paise: int, fee_bps: int) -> int:
    return floor_budget_paise(price_paise, fee_bps)


def stage_value(
    design_class: str,
    unit_pay: int,
    stages_done: Mapping[str, int],
    qty: int,
    stages: Sequence[tuple[str, int]] | None = None,
) -> int:
    """Pay owed for finished stages, e.g. 40 pieces turned but not lacquered.

    Rounded UP to the paisa, so rounding never goes against the maker.
    ``stages`` lets a registered craft schema supply its own weights; when it is
    omitted the built-in defaults above apply (unchanged behaviour).
    """
    total = 0
    for stage, weight_bps in (stages if stages is not None else stages_for(design_class)):
        done = min(qty, max(0, int(stages_done.get(stage, 0))))
        total += weight_bps * done * unit_pay
    return -(-total // 10000)


def work_started(stages_done: Mapping[str, int]) -> bool:
    return any(int(v) > 0 for v in stages_done.values())
