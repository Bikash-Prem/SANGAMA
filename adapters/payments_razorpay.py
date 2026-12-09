"""Razorpay (licensed payment aggregator) in TEST MODE only for this build.

Buyer collections go into Razorpay's regulated nodal/escrow account (Route /
Smart Collect); maker payouts go out via RazorpayX payouts over UPI/IMPS.
SANGAMA instructs; it never holds funds. Live keys are refused unless
SANGAMA_ALLOW_LIVE_PAYMENTS=1 is set explicitly (not done anywhere in this repo).
"""

from __future__ import annotations

import hashlib
import hmac
import os

import httpx

from adapters.http import request
from adapters.payments import PaymentResult


class LivePaymentsRefused(RuntimeError):
    pass


class RazorpayPayments:
    def __init__(self, key_id: str, key_secret: str, payout_account: str, webhook_secret: str = "",  # nosec B107 - empty = not configured; verify_webhook then refuses everything
                 client: httpx.Client | None = None):
        if key_id.startswith("rzp_live_") and os.environ.get("SANGAMA_ALLOW_LIVE_PAYMENTS") != "1":
            raise LivePaymentsRefused("live Razorpay keys are refused in this build; use rzp_test_ keys")
        self.auth = (key_id, key_secret)
        self.account = payout_account
        self.webhook_secret = webhook_secret
        self.client = client

    def create_collect(self, order_id: str, amount_paise: int, idempotency_key: str) -> PaymentResult:
        r = request("razorpay", "POST", "https://api.razorpay.com/v1/orders", client=self.client, auth=self.auth,
                    json={"amount": amount_paise, "currency": "INR", "receipt": order_id[:40],
                          "notes": {"sangama_order": order_id, "idem": idempotency_key}})
        j = r.json()
        return PaymentResult(ref=j["id"], status="CREATED", amount_paise=int(j["amount"]), idempotency_key=idempotency_key)

    def payout(self, maker_id: str, amount_paise: int, idempotency_key: str) -> PaymentResult:
        """Requires the maker's fund account (UPI VPA) registered out of band; maker_id maps to it."""
        r = request("razorpay", "POST", "https://api.razorpay.com/v1/payouts", client=self.client, auth=self.auth,
                    headers={"X-Payout-Idempotency": idempotency_key},
                    json={"account_number": self.account, "fund_account_id": f"fa_{maker_id}",
                          "amount": amount_paise, "currency": "INR", "mode": "UPI", "purpose": "payout",
                          "queue_if_low_balance": True, "reference_id": idempotency_key[:40]})
        j = r.json()
        return PaymentResult(ref=j["id"], status=j.get("status", "queued").upper(), amount_paise=int(j["amount"]),
                             idempotency_key=idempotency_key)

    def verify_webhook(self, body: bytes, signature: str) -> bool:
        expected = hmac.new(self.webhook_secret.encode(), body, hashlib.sha256).hexdigest()
        return bool(self.webhook_secret) and hmac.compare_digest(expected, signature)
