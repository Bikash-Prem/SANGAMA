"""In-memory stand-in for a payment aggregator's UPI sandbox. No real money moves."""

from __future__ import annotations

import hashlib

from adapters.payments import PaymentResult


class SandboxPayments:
    def __init__(self) -> None:
        self.by_key: dict[str, PaymentResult] = {}
        self.calls = 0  # how many distinct operations actually executed

    def _do(self, kind: str, subject: str, amount: int, key: str, status: str) -> PaymentResult:
        if amount < 0:
            raise ValueError("amount must be non-negative")
        if key in self.by_key:
            prior = self.by_key[key]
            if prior.amount_paise != amount:
                raise ValueError("idempotency key reused with a different amount")
            return prior  # same key -> same result, nothing executed twice
        self.calls += 1
        ref = f"sbx_{kind}_" + hashlib.sha256(key.encode()).hexdigest()[:12]
        result = PaymentResult(ref=ref, status=status, amount_paise=amount, idempotency_key=key)
        self.by_key[key] = result
        return result

    def create_collect(self, order_id: str, amount_paise: int, idempotency_key: str) -> PaymentResult:
        return self._do("collect", order_id, amount_paise, idempotency_key, "AUTHORISED")

    def payout(self, maker_id: str, amount_paise: int, idempotency_key: str) -> PaymentResult:
        return self._do("payout", maker_id, amount_paise, idempotency_key, "PAID")
