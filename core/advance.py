"""Advance payment (SIMULATED, test money): fixed rules, integer paise only.

* The advance is a share of the quoted price, paid by the buyer after a quote exists and before the makers
  have approved (when the balance is collected). It is held, then either APPLIED against the price when the
  order is delivered and settled, or REFUNDED in full when the order lapses or the buyer takes it back
  before approval. Nothing else can happen to it. The money never reaches a maker early.
* The guard and every maker's pay are untouched: pay is still fixed by the guard and the pay rule.
* No card, bank, UPI or ID detail is asked for or stored. The "payment" is a button and a reference code.
"""

from __future__ import annotations

from core.lifecycle import OrderState as S

ADVANCE_BPS = 2500  # ASSUMED: 25% of the quoted price. Set SANGAMA_ADVANCE_BPS to change it.
METHOD = "SIMULATED_TEST_MONEY"
LABEL_EN = "Test money (simulated). Nothing is charged and no card or bank details are asked."
LABEL_KN = "ಪರೀಕ್ಷಾ ಹಣ (ಅನುಕರಣೆ). ಏನೂ ಹಣ ಕಡಿತ ಆಗುವುದಿಲ್ಲ. ಕಾರ್ಡ್ ಅಥವಾ ಬ್ಯಾಂಕ್ ವಿವರ ಕೇಳುವುದಿಲ್ಲ."
KINDS = ("PAID", "APPLIED", "REFUNDED")

PAYABLE_STATES = frozenset({S.QUOTED})  # a price exists and the balance has not been collected yet
REFUNDABLE_STATES = frozenset({S.QUOTED, S.SOURCING})  # the buyer may take it back until approval


def due(price_paise: int | None, bps: int = ADVANCE_BPS) -> int | None:
    """The advance for a quoted price, rounded down to the paisa but never below 1."""
    if not price_paise or price_paise <= 0:
        return None
    return max(1, price_paise * bps // 10000)


def balance(price_paise: int | None, paid_paise: int) -> int | None:
    """What is left of the price after the advance (never negative)."""
    if price_paise is None:
        return None
    return max(0, price_paise - paid_paise)


def status(kinds: list[str]) -> str:
    """NONE | HELD | APPLIED | REFUNDED, derived from the ledger so it can never disagree with it."""
    if "REFUNDED" in kinds:
        return "REFUNDED"
    if "APPLIED" in kinds:
        return "APPLIED"
    return "HELD" if "PAID" in kinds else "NONE"


def closing_kind(state: S) -> str | None:
    """What an order's end does to a held advance."""
    if state is S.SETTLED:
        return "APPLIED"
    if state is S.LAPSED:
        return "REFUNDED"
    return None


def can_pay(state: S, st: str, price_paise: int | None) -> bool:
    return st == "NONE" and state in PAYABLE_STATES and bool(price_paise)


def can_refund(state: S, st: str) -> bool:
    return st == "HELD" and state in REFUNDABLE_STATES


def receipt(kind: str, amount_paise: int, reference: str, lang: str) -> str:
    rs = f"{amount_paise / 100:,.2f}"
    if lang == "kn":
        word = {"PAID": "ಮುಂಗಡ ಪಾವತಿ", "APPLIED": "ಮುಂಗಡ ಬೆಲೆಗೆ ಸೇರಿಸಲಾಗಿದೆ", "REFUNDED": "ಮುಂಗಡ ಹಿಂತಿರುಗಿಸಲಾಗಿದೆ"}[kind]
        return f"{word}: ₹{rs}. ಉಲ್ಲೇಖ {reference}. {LABEL_KN}"
    word = {"PAID": "Advance paid", "APPLIED": "Advance applied to the price", "REFUNDED": "Advance refunded"}[kind]
    return f"{word}: Rs {rs}. Reference {reference}. {LABEL_EN}"
