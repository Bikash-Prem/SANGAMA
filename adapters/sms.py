"""SMS / OTP delivery port. Mock records messages; real providers plug in behind it."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


class SmsPort(Protocol):
    def send(self, to: str, text: str, idempotency_key: str) -> str: ...


@dataclass
class MockSms:
    """Keeps sent messages in memory so tests and the demo can read the OTP."""

    outbox: list[tuple[str, str]] = field(default_factory=list)
    _seen: dict[str, str] = field(default_factory=dict)

    def send(self, to: str, text: str, idempotency_key: str) -> str:
        if idempotency_key in self._seen:
            return self._seen[idempotency_key]
        self.outbox.append((to, text))
        ref = f"mock-sms-{len(self.outbox)}"
        self._seen[idempotency_key] = ref
        return ref

    def last_to(self, to: str) -> str | None:
        for dest, text in reversed(self.outbox):
            if dest == to:
                return text
        return None
