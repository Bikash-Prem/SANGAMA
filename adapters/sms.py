"""SMS / OTP delivery port. Mock records messages; real providers plug in behind it."""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from adapters.http import request


class SmsPort(Protocol):
    def send(self, to: str, text: str, idempotency_key: str) -> str: ...


@dataclass
class MockSms:
    """Keeps sent messages in memory so tests and the demo can read the OTP."""

    delivers_email = True  # dev/test: the mock also stands in for the mailer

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


class NoSms:
    """No SMS provider (email-only sign-in). Phone logins are refused before anything is sent."""

    delivers_email = False
    delivers_sms = False

    def send(self, to: str, text: str, idempotency_key: str) -> str:
        from adapters.http import AdapterError

        raise AdapterError("sms: no SMS provider is configured")


_CODE = re.compile(r"\b(\d{6})\b")


class _Idempotent:
    """One provider send per idempotency key (a retried request never texts the code twice)."""

    delivers_email = False  # SMS providers reach phones only

    def __init__(self) -> None:
        self._seen: dict[str, str] = {}
        self._lock = threading.Lock()

    def send(self, to: str, text: str, idempotency_key: str) -> str:
        with self._lock:
            if idempotency_key in self._seen:
                return self._seen[idempotency_key]
        ref = self._deliver(to, text)
        with self._lock:
            self._seen[idempotency_key] = ref
            if len(self._seen) > 10_000:
                self._seen.pop(next(iter(self._seen)))
        return ref

    def _deliver(self, to: str, text: str) -> str:  # pragma: no cover - overridden
        raise NotImplementedError


class TwilioSms(_Idempotent):
    """Twilio Programmable Messaging. ``from_`` is a Twilio number or Messaging Service SID (MG...)."""

    def __init__(self, account_sid: str, auth_token: str, from_: str, client: httpx.Client | None = None) -> None:
        super().__init__()
        self.sid, self.token, self.from_, self.client = account_sid, auth_token, from_, client

    def _deliver(self, to: str, text: str) -> str:
        sender = {"MessagingServiceSid": self.from_} if self.from_.startswith("MG") else {"From": self.from_}
        r = request("twilio-sms", "POST", f"https://api.twilio.com/2010-04-01/Accounts/{self.sid}/Messages.json",
                    client=self.client, auth=(self.sid, self.token), data={"To": to, "Body": text, **sender})
        return str(r.json().get("sid", ""))


class Msg91Sms(_Idempotent):
    """MSG91 Flow API with a DLT-registered OTP template (India). The template has one variable,
    ``##otp##``; only the 6-digit code is sent, the wording lives in the approved template."""

    def __init__(self, auth_key: str, template_id: str, client: httpx.Client | None = None) -> None:
        super().__init__()
        self.key, self.template, self.client = auth_key, template_id, client

    def _deliver(self, to: str, text: str) -> str:
        m = _CODE.search(text)
        if not m:
            raise ValueError("MSG91 sends one-time codes only")
        r = request("msg91", "POST", "https://control.msg91.com/api/v5/flow", client=self.client,
                    headers={"authkey": self.key, "accept": "application/json"},
                    json={"template_id": self.template, "short_url": "0",
                          "recipients": [{"mobiles": to.lstrip("+"), "otp": m.group(1)}]})
        return str(r.json().get("message", ""))
