"""SMTP delivery of email sign-in codes, routed next to the SMS provider."""

from __future__ import annotations

import smtplib

import pytest

from adapters.http import AdapterError
from adapters.mail import OtpRouter, SmtpMailer
from adapters.sms import MockSms


class FakeSmtp:
    instances: list[FakeSmtp] = []

    def __init__(self, host, port, timeout=None):
        self.host, self.port, self.timeout = host, port, timeout
        self.tls = False
        self.login_as = None
        self.sent = []
        FakeSmtp.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def ehlo(self):
        pass

    def starttls(self, context=None):
        self.tls = True

    def login(self, user, password):
        self.login_as = (user, password)

    def send_message(self, msg):
        self.sent.append(msg)


@pytest.fixture(autouse=True)
def _reset():
    FakeSmtp.instances.clear()


def _mailer(**kw):
    return SmtpMailer("smtp.example.org", 587, "bot@example.org", "app-pass", "SANGAMA <bot@example.org>",
                      smtp_factory=FakeSmtp, **kw)


def test_smtp_sends_over_starttls_with_login_and_a_plain_subject():
    m = _mailer()
    m.send("buyer@example.org", "SANGAMA code 123456. Valid 5 minutes. Do not share it.", "otp_1")
    (conn,) = FakeSmtp.instances
    assert conn.tls and conn.login_as == ("bot@example.org", "app-pass") and conn.timeout
    (msg,) = conn.sent
    assert msg["To"] == "buyer@example.org"
    assert msg["From"] == "SANGAMA <bot@example.org>"
    assert "123456" in msg["Subject"]
    assert "123456" in msg.get_content()


def test_smtp_is_idempotent_per_key():
    m = _mailer()
    m.send("a@example.org", "SANGAMA code 111111.", "otp_same")
    m.send("a@example.org", "SANGAMA code 111111.", "otp_same")
    assert sum(len(c.sent) for c in FakeSmtp.instances) == 1


def test_smtp_failures_become_adapter_errors():
    class Refusing(FakeSmtp):
        def login(self, user, password):
            raise smtplib.SMTPAuthenticationError(535, b"bad credentials")

    m = SmtpMailer("smtp.example.org", 587, "u", "p", "f@example.org", smtp_factory=Refusing)
    with pytest.raises(AdapterError):
        m.send("a@example.org", "SANGAMA code 111111.", "otp_x")


def test_router_sends_email_by_smtp_and_phones_by_sms():
    sms = MockSms()
    r = OtpRouter(sms=sms, mail=_mailer())
    assert r.delivers_email
    r.send("+919812300001", "SANGAMA code 222222.", "otp_p")
    r.send("b@example.org", "SANGAMA code 333333.", "otp_e")
    assert sms.outbox == [("+919812300001", "SANGAMA code 222222.")]
    assert len(FakeSmtp.instances[0].sent) == 1
    assert r.last_to("+919812300001") == "SANGAMA code 222222."  # dev tools still read the SMS mock


def test_registry_wires_smtp_when_configured(monkeypatch):
    from adapters.registry import build_adapters
    from common.config import Settings

    for k, v in {"SANGAMA_MAIL": "smtp", "SMTP_HOST": "smtp.example.org", "SMTP_PORT": "587",
                 "SMTP_USER": "u", "SMTP_PASSWORD": "p", "SMTP_FROM": "f@example.org"}.items():
        monkeypatch.setenv(k, v)
    ad = build_adapters(Settings(env="test"))
    assert isinstance(ad.sms, OtpRouter)
    assert isinstance(ad.sms.mail, SmtpMailer)


def test_email_sign_in_works_end_to_end_with_smtp():
    from tests.helpers import World

    w = World()
    w.svc.sms = OtpRouter(sms=MockSms(), mail=_mailer())
    ch = w.svc.request_otp("new.buyer@example.org")
    assert ch["channel"] == "email"
    msg = FakeSmtp.instances[0].sent[0]
    code = msg["Subject"].split()[-1]
    tok = w.svc.verify_otp(ch["challenge_id"], code, "new.buyer@example.org")
    assert tok["access_token"]
