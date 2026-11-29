"""WhatsApp Business port (Meta Cloud API). Templates for business-initiated messages."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from adapters.http import request


class WhatsAppPort(Protocol):
    def send_text(self, to: str, text: str, idempotency_key: str) -> str: ...
    def send_template(self, to: str, template: str, lang: str, params: list[str], idempotency_key: str) -> str: ...
    def verify_inbound(self, body: bytes, headers: dict) -> bool: ...


@dataclass
class MockWhatsApp:
    sent: list[dict] = field(default_factory=list)
    unreachable: set[str] = field(default_factory=set)  # numbers with no data connection (chaos / fallback)
    _by_key: dict[str, str] = field(default_factory=dict)

    def send_text(self, to: str, text: str, idempotency_key: str) -> str:
        if idempotency_key in self._by_key:
            return self._by_key[idempotency_key]
        if to in self.unreachable:
            raise ConnectionError("mock whatsapp: recipient unreachable")
        ref = f"wamid.mock{len(self.sent) + 1}"
        self.sent.append({"to": to, "text": text, "ref": ref})
        self._by_key[idempotency_key] = ref
        return ref

    def send_template(self, to: str, template: str, lang: str, params: list[str], idempotency_key: str) -> str:
        return self.send_text(to, f"[{template}:{lang}] " + " | ".join(params), idempotency_key)

    def verify_inbound(self, body: bytes, headers: dict) -> bool:
        return headers.get("x-mock-signature") == "ok"


class MetaWhatsApp:
    def __init__(self, token: str, phone_number_id: str, app_secret: str, api_version: str = "v20.0",
                 client: httpx.Client | None = None):
        self.token, self.phone_id, self.app_secret = token, phone_number_id, app_secret
        self.url = f"https://graph.facebook.com/{api_version}/{phone_number_id}/messages"
        self.client = client

    def _post(self, payload: dict) -> str:
        r = request("whatsapp", "POST", self.url, client=self.client, json=payload,
                    headers={"Authorization": f"Bearer {self.token}"})
        return r.json()["messages"][0]["id"]

    def send_text(self, to: str, text: str, idempotency_key: str) -> str:
        # Meta has no idempotency header; callers de-duplicate with the key before calling.
        return self._post({"messaging_product": "whatsapp", "to": to.lstrip("+"), "type": "text",
                           "text": {"body": text[:4096], "preview_url": False}})

    def send_template(self, to: str, template: str, lang: str, params: list[str], idempotency_key: str) -> str:
        return self._post({"messaging_product": "whatsapp", "to": to.lstrip("+"), "type": "template",
                           "template": {"name": template, "language": {"code": lang},
                                        "components": [{"type": "body", "parameters": [
                                            {"type": "text", "text": p} for p in params]}]}})

    def verify_inbound(self, body: bytes, headers: dict) -> bool:
        """X-Hub-Signature-256: sha256=<hex HMAC(app_secret, body)>."""
        expected = "sha256=" + hmac.new(self.app_secret.encode(), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, headers.get("x-hub-signature-256", ""))
