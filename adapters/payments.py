"""Payments port. SANGAMA never holds funds.

A licensed payment aggregator collects from the buyer into its own regulated
escrow/nodal account and pays makers out on instruction. We only send
instructions, each with an idempotency key, so a retry on a weak network can
never collect or pay twice.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class PaymentResult:
    ref: str
    status: str  # "CREATED" | "AUTHORISED" | "PAID" | "FAILED"
    amount_paise: int
    idempotency_key: str


class PaymentPort(Protocol):
    def create_collect(self, order_id: str, amount_paise: int, idempotency_key: str) -> PaymentResult: ...
    def payout(self, maker_id: str, amount_paise: int, idempotency_key: str) -> PaymentResult: ...
