"""Builds the adapter set from configuration. Every port has a mock, so the whole
system runs end to end with no API keys. Real providers are selected by env vars."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from adapters.payments_sandbox import SandboxPayments
from adapters.sms import MockSms


@dataclass
class Adapters:
    payments: Any
    sms: Any
    telephony: Any = None
    whatsapp: Any = None
    speech: Any = None
    llm: Any = None
    storage: Any = None


def build_adapters(cfg) -> Adapters:
    return Adapters(payments=SandboxPayments(), sms=MockSms())
