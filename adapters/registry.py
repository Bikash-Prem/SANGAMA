"""Builds the adapter set from configuration. Every port has a mock, so the whole
system runs end to end with no API keys. Real providers are selected by env vars;
if a real provider is selected but its keys are missing, startup fails loudly
rather than silently falling back."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from adapters.payments_sandbox import SandboxPayments
from adapters.sms import MockSms
from adapters.speech import MockSpeech
from adapters.storage import LocalStorage, MemoryStorage
from adapters.telephony import MockTelephony
from adapters.whatsapp import MockWhatsApp
from common.config import ConfigError


@dataclass
class Adapters:
    payments: Any
    sms: Any
    telephony: Any
    whatsapp: Any
    speech: Any
    storage: Any
    llm: Any = None


def _env(*names: str) -> list[str]:
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise ConfigError(f"provider selected but missing env vars: {missing}")
    return [os.environ[n] for n in names]


def build_adapters(cfg) -> Adapters:
    base = cfg.public_base_url.rstrip("/")
    if cfg.telephony_provider == "exotel":
        from adapters.telephony import ExotelTelephony

        sid, key, token, caller, secret = _env("EXOTEL_SID", "EXOTEL_API_KEY", "EXOTEL_TOKEN", "EXOTEL_CALLER_ID",
                                               "EXOTEL_PASSTHRU_SECRET")
        telephony: Any = ExotelTelephony(sid, key, token, caller, f"{base}/v1/voice/exotel", secret)
    elif cfg.telephony_provider == "twilio":
        from adapters.telephony import TwilioTelephony

        sid, token, num = _env("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM")
        telephony = TwilioTelephony(sid, token, num, f"{base}/v1/voice/twilio")
    else:
        telephony = MockTelephony()

    if cfg.whatsapp_provider == "meta":
        from adapters.whatsapp import MetaWhatsApp

        whatsapp: Any = MetaWhatsApp(*_env("WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_APP_SECRET"))
    else:
        whatsapp = MockWhatsApp()

    if cfg.speech_provider == "bhashini":
        from adapters.speech import BhashiniSpeech

        speech: Any = BhashiniSpeech(*_env("BHASHINI_USER_ID", "BHASHINI_API_KEY"))
    else:
        speech = MockSpeech()

    if cfg.payments_provider == "razorpay":
        from adapters.payments_razorpay import RazorpayPayments

        payments: Any = RazorpayPayments(*_env("RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET", "RAZORPAYX_ACCOUNT"),
                                         webhook_secret=os.environ.get("RAZORPAY_WEBHOOK_SECRET", ""))
    else:
        payments = SandboxPayments()

    if cfg.storage_provider == "gcs":
        from adapters.storage import GcsStorage

        storage: Any = GcsStorage(*_env("GCS_BUCKET"))
    elif cfg.storage_provider == "memory" or cfg.env == "test":
        storage = MemoryStorage()
    else:
        storage = LocalStorage(cfg.storage_dir)

    from adapters.llm import build_llm

    if cfg.sms_provider == "twilio":
        from adapters.sms import TwilioSms

        sms: Any = TwilioSms(*_env("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_SMS_FROM"))
    elif cfg.sms_provider == "msg91":
        from adapters.sms import Msg91Sms

        sms = Msg91Sms(*_env("MSG91_AUTH_KEY", "MSG91_OTP_TEMPLATE_ID"))
    elif cfg.sms_provider == "none":
        from adapters.sms import NoSms

        sms = NoSms()
    else:
        sms = MockSms()

    if cfg.mail_provider == "smtp" or os.environ.get("SANGAMA_MAIL", "").lower() == "smtp":
        from adapters.mail import OtpRouter, SmtpMailer

        host, port, user, password, from_ = _env("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM")
        sms = OtpRouter(sms=sms, mail=SmtpMailer(host, int(port), user, password, from_))

    return Adapters(payments=payments, sms=sms, telephony=telephony, whatsapp=whatsapp, speech=speech,
                    storage=storage, llm=build_llm(cfg))
