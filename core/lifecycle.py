"""Order lifecycle state machine.

Only the transitions listed here are legal. Anything else is refused by the
service layer and the refusal itself is written to the audit log.
"""

from __future__ import annotations

from enum import Enum


class OrderState(str, Enum):
    REQUESTED = "REQUESTED"
    SOURCING = "SOURCING"
    QUOTED = "QUOTED"
    APPROVED = "APPROVED"
    IN_PRODUCTION = "IN_PRODUCTION"
    QUALITY_CHECK = "QUALITY_CHECK"
    SETTLED = "SETTLED"
    LAPSED = "LAPSED"
    RE_PLANNING = "RE_PLANNING"


S = OrderState

TRANSITIONS: dict[OrderState, frozenset[OrderState]] = {
    S.REQUESTED: frozenset({S.SOURCING, S.LAPSED}),
    # SOURCING -> SOURCING: buyer revises (smaller order, later date) or splits.
    S.SOURCING: frozenset({S.SOURCING, S.QUOTED, S.LAPSED}),
    # QUOTED -> SOURCING: a maker declines her line, or the buyer revises.
    S.QUOTED: frozenset({S.APPROVED, S.SOURCING, S.LAPSED}),
    S.APPROVED: frozenset({S.IN_PRODUCTION, S.RE_PLANNING}),
    S.IN_PRODUCTION: frozenset({S.QUALITY_CHECK, S.RE_PLANNING}),
    S.QUALITY_CHECK: frozenset({S.SETTLED, S.RE_PLANNING}),
    # Re-planning resumes where the order was; it never jumps ahead.
    S.RE_PLANNING: frozenset({S.APPROVED, S.IN_PRODUCTION}),
    S.SETTLED: frozenset(),
    S.LAPSED: frozenset(),
}

TERMINAL = frozenset({S.SETTLED, S.LAPSED})

# States whose plan lines hold signed capacity, so it cannot be sold twice.
RESERVING = frozenset({S.QUOTED, S.APPROVED, S.IN_PRODUCTION, S.QUALITY_CHECK, S.RE_PLANNING, S.SETTLED})


class IllegalTransition(Exception):
    def __init__(self, current: OrderState, target: OrderState):
        super().__init__(f"illegal transition {current.value} -> {target.value}")
        self.current = current
        self.target = target


def can_transition(current: OrderState, target: OrderState) -> bool:
    return target in TRANSITIONS[current]


def check_transition(current: OrderState, target: OrderState) -> None:
    if not can_transition(current, target):
        raise IllegalTransition(current, target)
