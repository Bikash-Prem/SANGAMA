"""Email delivery of one-time sign-in codes over SMTP, and the router that sends each code
down the right channel (email by SMTP, phone by the SMS provider)."""

from __future__ import annotations

import re
import smtplib
import ssl
from email.message import EmailMessage
from typing import Any

from adapters.http import AdapterError
from adapters.sms import _Idempotent

_CODE = re.compile(r"\b(\d{6})\b")


class SmtpMailer(_Idempotent):
    """STARTTLS on 587 (or implicit TLS on 465), authenticated, 10 s timeout. One send per key."""

    delivers_email = True

    def __init__(self, host: str, port: int, user: str, password: str, from_: str,
                 smtp_factory: Any = None, timeout_s: float = 10.0) -> None:
        super().__init__()
        self.host, self.port, self.user, self.password, self.from_ = host, int(port), user, password, from_
        self.timeout_s = timeout_s
        self._factory = smtp_factory

    def _deliver(self, to: str, text: str) -> str:
        m = _CODE.search(text)
        msg = EmailMessage()
        msg["From"] = self.from_
        msg["To"] = to
        msg["Subject"] = f"Your SANGAMA sign-in code: {m.group(1)}" if m else "Your SANGAMA sign-in code"
        msg.set_content(f"{text}\n\nIf you did not ask for this code, ignore this email.\n")
        ctx = ssl.create_default_context()
        try:
            if self._factory is not None:
                conn = self._factory(self.host, self.port, timeout=self.timeout_s)
            elif self.port == 465:
                conn = smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout_s, context=ctx)
            else:
                conn = smtplib.SMTP(self.host, self.port, timeout=self.timeout_s)
            with conn as c:
                if self.port != 465:
                    c.ehlo()
                    c.starttls(context=ctx)
                    c.ehlo()
                if self.user:
                    c.login(self.user, self.password)
                c.send_message(msg)
        except (smtplib.SMTPException, OSError) as e:
            # Never echo the password or the full server reply; the class name and code are enough.
            raise AdapterError(f"smtp: {e.__class__.__name__}: {getattr(e, 'smtp_code', '')}") from None
        return f"smtp:{msg['Message-ID'] or to}"


class OtpRouter:
    """Email logins go to the mailer, phone logins to the SMS provider."""

    delivers_email = True

    def __init__(self, sms: Any, mail: SmtpMailer) -> None:
        self.sms, self.mail = sms, mail
        self.delivers_sms = getattr(sms, "delivers_sms", True)

    def send(self, to: str, text: str, idempotency_key: str) -> str:
        target = self.mail if "@" in to else self.sms
        return target.send(to, text, idempotency_key)

    def last_to(self, to: str) -> str | None:  # dev tools read codes from the SMS mock
        f = getattr(self.sms, "last_to", None)
        return f(to) if f else None

    def __getattr__(self, name: str) -> Any:  # e.g. MockSms.outbox for dev routes and tests
        return getattr(self.sms, name)
