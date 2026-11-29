"""Telephony port: outbound calls into the IVR, and inbound webhook verification.

Real providers: Exotel (India, missed-call numbers, Kannada-friendly) and Twilio.
Both are implemented against their documented REST APIs; they are exercised in
contract tests with recorded/mocked HTTP only, because no live keys exist here.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
from dataclasses import dataclass, field
from typing import Protocol
from urllib.parse import urlencode

import httpx

from adapters.http import request


class TelephonyPort(Protocol):
    def place_call(self, to: str, flow: str, idempotency_key: str) -> str: ...
    def verify_inbound(self, url: str, params: dict, headers: dict) -> bool: ...


@dataclass
class MockTelephony:
    calls: list[dict] = field(default_factory=list)
    fail_next: int = 0  # chaos hook: number of upcoming calls that fail with a transient error
    _by_key: dict[str, str] = field(default_factory=dict)

    def place_call(self, to: str, flow: str, idempotency_key: str) -> str:
        if idempotency_key in self._by_key:
            return self._by_key[idempotency_key]
        if self.fail_next > 0:
            self.fail_next -= 1
            from common.resilience import RetryableError

            raise RetryableError("mock telephony: network unreachable")
        ref = f"mockcall-{len(self.calls) + 1}"
        self.calls.append({"to": to, "flow": flow, "ref": ref})
        self._by_key[idempotency_key] = ref
        return ref

    def verify_inbound(self, url: str, params: dict, headers: dict) -> bool:
        return headers.get("x-mock-signature") == "ok"


class ExotelTelephony:
    """Exotel Connect API: call the maker, connect her to our IVR app (ExoML flow)."""

    def __init__(self, sid: str, api_key: str, token: str, caller_id: str, flow_url: str, passthru_secret: str,
                 subdomain: str = "api.exotel.com", client: httpx.Client | None = None):
        self.sid, self.key, self.token, self.caller_id, self.flow_url = sid, api_key, token, caller_id, flow_url
        self.passthru_secret = passthru_secret
        self.base = f"https://{subdomain}/v1/Accounts/{sid}"
        self.client = client

    def place_call(self, to: str, flow: str, idempotency_key: str) -> str:
        r = request("exotel", "POST", f"{self.base}/Calls/connect.json", client=self.client,
                    auth=(self.key, self.token),
                    data={"From": to, "CallerId": self.caller_id, "Url": f"{self.flow_url}?flow={flow}",
                          "CustomField": idempotency_key, "TimeLimit": "600", "TimeOut": "40"})
        return r.json()["Call"]["Sid"]

    def verify_inbound(self, url: str, params: dict, headers: dict) -> bool:
        # Exotel passthru applets do not sign requests: we require a separate per-deployment
        # secret in the passthru URL (never the API token) and HTTPS (docs/THREAT_MODEL.md).
        return bool(self.passthru_secret) and hmac.compare_digest(str(params.get("token", "")), self.passthru_secret)


class TwilioTelephony:
    def __init__(self, account_sid: str, auth_token: str, from_number: str, twiml_url: str,
                 client: httpx.Client | None = None):
        self.sid, self.token, self.from_number, self.twiml_url = account_sid, auth_token, from_number, twiml_url
        self.client = client

    def place_call(self, to: str, flow: str, idempotency_key: str) -> str:
        r = request("twilio", "POST", f"https://api.twilio.com/2010-04-01/Accounts/{self.sid}/Calls.json",
                    client=self.client, auth=(self.sid, self.token),
                    data={"To": to, "From": self.from_number, "Url": f"{self.twiml_url}?flow={flow}",
                          "Method": "POST"},
                    headers={"I-Twilio-Idempotency-Token": idempotency_key})
        return r.json()["sid"]

    def verify_inbound(self, url: str, params: dict, headers: dict) -> bool:
        """X-Twilio-Signature: base64(HMAC-SHA1(token, url + sorted(k+v)))."""
        payload = url + "".join(f"{k}{params[k]}" for k in sorted(params))
        expected = base64.b64encode(hmac.new(self.token.encode(), payload.encode(), hashlib.sha1).digest()).decode()
        return hmac.compare_digest(expected, headers.get("x-twilio-signature", ""))


def twiml_say_gather(text: str, lang: str, action: str, num_digits: int = 1, audio_url: str | None = None) -> str:
    """Minimal TwiML for one IVR turn. Exotel's ExoML gather is equivalent."""
    voice = "<Play>{}</Play>".format(audio_url) if audio_url else f'<Say language="{lang}">{_x(text)}</Say>'
    return (f'<?xml version="1.0" encoding="UTF-8"?><Response><Gather input="dtmf speech" numDigits="{num_digits}" '
            f'timeout="8" action="{_x(action)}" method="POST">{voice}</Gather><Redirect method="POST">'
            f"{_x(action)}?{urlencode({'timeout': 1})}</Redirect></Response>")


def _x(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
