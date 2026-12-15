"""Per-environment configuration from environment variables (12-factor).

Secrets come from the environment, injected by the platform's secret manager
(GCP Secret Manager in production). Nothing secret is ever committed.
"""

from __future__ import annotations

import base64
import json
import os
import re
import secrets
from dataclasses import dataclass, field
from functools import lru_cache


class ConfigError(RuntimeError):
    pass


def _bool(name: str, default: bool = False) -> bool:
    v = os.environ.get(name)
    return default if v is None else v.strip().lower() in ("1", "true", "yes", "on")


def _int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


@dataclass(frozen=True)
class Settings:
    env: str = "dev"  # dev | test | staging | prod
    database_url: str = ""              # REQUIRED, from .env / secret manager; no default DB is ever created
    redis_url: str | None = None
    signing_key: bytes = b""            # HMAC key for mandates
    field_key: bytes = b""              # 32-byte AES key for field-level encryption
    pii_pepper: bytes = b""             # HMAC pepper for phone/email lookup hashes
    jwt_secret: bytes = b""
    webhook_secrets: dict[str, bytes] = field(default_factory=dict)
    access_token_ttl_s: int = 900
    refresh_token_ttl_s: int = 30 * 24 * 3600
    cors_origins: tuple[str, ...] = ()
    dev_header_auth: bool = False       # X-Role/X-Actor-Id; refused in prod
    dev_clock: bool = False
    rate_limit_per_min: int = 120
    request_timeout_s: float = 10.0
    quote_ttl_s: int = 72 * 3600        # ASSUMED: held capacity lapses after 72 h
    advance_bps: int = 2500  # ASSUMED: the simulated advance is 25% of the quoted price
    review_edit_days: int = 7  # ASSUMED: how long a buyer can change their review
    order_mandate_ttl_s: int = 48 * 3600  # ASSUMED: an unsigned order mandate expires after 48 h
    otel_endpoint: str | None = None
    llm_provider: str = "mock"          # mock | anthropic
    telephony_provider: str = "mock"    # mock | exotel | twilio
    whatsapp_provider: str = "mock"     # mock | meta
    speech_provider: str = "mock"       # mock | bhashini
    payments_provider: str = "sandbox"  # sandbox | razorpay
    storage_provider: str = "local"     # local | gcs
    sms_provider: str = "mock"          # mock | twilio | msg91 (one-time sign-in codes)
    mail_provider: str = ""             # "" | smtp (email sign-in codes through SMTP_* settings)
    buyer_phone_signup: bool = False    # an unknown phone signs up as a buyer (makers are still matched first)
    # Hosted DEMO only (SANGAMA_DEMO_LOGINS="+91...:123456,..."): fixed one-time codes for these phones, so a demo
    # needs no paid SMS. Codes come from the environment, never from source; refused outside env=demo.
    demo_logins: tuple[tuple[str, str], ...] = ()
    # "Sign in with Google" for BUYERS: the OAuth web client id (public, not a secret). Empty = off.
    google_client_id: str = ""
    storage_dir: str = "./var/storage"
    public_base_url: str = "http://localhost:8000"
    # Cluster coordinator helplines shown to makers ("Call coordinator"): staff numbers, not personal
    # data. {cluster_id: {"name": ..., "phone": "+91..."}} from SANGAMA_CLUSTER_HELPLINES (JSON).
    cluster_helplines: dict[str, dict[str, str]] = field(default_factory=dict)
    pilot_cluster: str = "channapatna"  # the cluster the public landing card aggregates

    @property
    def is_prod(self) -> bool:
        return self.env in ("prod", "staging")

    @property
    def is_hosted(self) -> bool:
        """Reachable by the public: prod, staging and the hosted demo. Developer surfaces are off."""
        return self.env in ("prod", "staging", "demo")

    @property
    def synthetic_data(self) -> bool:
        """Dev, test and the hosted demo run on synthetic data (same rule as GET /v1/meta)."""
        return self.env in ("dev", "test", "demo")

    def validate(self) -> Settings:
        if self.is_prod:
            missing = [n for n in ("signing_key", "field_key", "pii_pepper", "jwt_secret") if not getattr(self, n)]
            if missing:
                raise ConfigError(f"missing secrets in {self.env}: {missing}")
            if self.dev_header_auth or self.dev_clock:
                raise ConfigError("dev header auth / dev clock are forbidden outside dev and test")
            if self.database_url.startswith("sqlite"):
                raise ConfigError("SQLite is not allowed in staging/prod")
            if not self.database_url:
                raise ConfigError("DATABASE_URL is required")
            if "*" in self.cors_origins:
                raise ConfigError("wildcard CORS is not allowed in staging/prod")
        if self.env == "demo":
            # Hosted demo: PostgreSQL (kept across restarts) or in-memory data reseeded at start;
            # real sign-in and real secrets either way.
            missing = [n for n in ("signing_key", "field_key", "pii_pepper", "jwt_secret") if not getattr(self, n)]
            if missing:
                raise ConfigError(f"missing secrets in demo: {missing}")
            if self.dev_header_auth or self.dev_clock:
                raise ConfigError("dev header auth / dev clock are forbidden outside dev and test")
            if self.database_url != "sqlite://" and not self.database_url.startswith(("postgres://", "postgresql")):
                raise ConfigError("the demo runs on PostgreSQL or the in-memory database (DATABASE_URL=sqlite://)")
            if self.sms_provider == "mock" and not self.demo_logins and self.mail_provider != "smtp":
                raise ConfigError("the demo needs a real SMS provider (SANGAMA_SMS), email codes (SANGAMA_MAIL=smtp) "
                                  "or explicit demo sign-ins (SANGAMA_DEMO_LOGINS): with none, nobody could "
                                  "receive a sign-in code")
            if "*" in self.cors_origins:
                raise ConfigError("wildcard CORS is not allowed in demo")
        if self.demo_logins:
            if self.env != "demo":
                raise ConfigError("SANGAMA_DEMO_LOGINS is only allowed with SANGAMA_ENV=demo")
            for login, code in self.demo_logins:
                if not _DEMO_CODE.fullmatch(code) or len(set(code)) == 1 or code in _WEAK_CODES:
                    raise ConfigError(f"demo sign-in code for {login[:6]}... must be 6 digits and not trivial")
        if self.field_key and len(self.field_key) != 32:
            raise ConfigError("SANGAMA_FIELD_KEY must decode to 32 bytes")
        return self


_DEMO_CODE = re.compile(r"\d{6}")
_WEAK_CODES = {"123456", "654321", "012345", "123123", "121212", "112233"}


def _demo_logins() -> tuple[tuple[str, str], ...]:
    """``SANGAMA_DEMO_LOGINS=+919800000001:482910,+919800000002:105937`` -> ((normalised phone, code), ...)."""
    from common.crypto import normalise_phone

    out: list[tuple[str, str]] = []
    for item in (x.strip() for x in os.environ.get("SANGAMA_DEMO_LOGINS", "").split(",") if x.strip()):
        login, sep, code = item.rpartition(":")
        if not sep or not login:
            raise ConfigError("SANGAMA_DEMO_LOGINS items look like +91XXXXXXXXXX:123456 (phone:code)")
        try:
            out.append((normalise_phone(login), code.strip()))
        except ValueError as exc:
            raise ConfigError(f"SANGAMA_DEMO_LOGINS: bad phone number ({exc})") from None
    return tuple(out)


def _secret(name: str, dev_default: bytes | None) -> bytes:
    """Secrets are either ``b64:<urlsafe base64>`` or a raw UTF-8 string."""
    raw = os.environ.get(name)
    if not raw:
        return dev_default or b""
    if raw.startswith("b64:"):
        body = raw[4:]
        try:
            return base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        except Exception as exc:
            raise ConfigError(f"{name} is not valid base64") from exc
    return raw.encode()


# Web app dev servers (Vite dev 5173/5174, preview 4173-4175) on localhost and 127.0.0.1.
DEV_CORS = ",".join(f"http://{h}:{p}" for h in ("localhost", "127.0.0.1") for p in (5173, 5174, 4173, 4174, 4175))


def _json_dict(name: str) -> dict:
    raw = os.environ.get(name)
    if not raw:
        return {}
    try:
        v = json.loads(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} is not valid JSON") from exc
    if not isinstance(v, dict):
        raise ConfigError(f"{name} must be a JSON object")
    return v


def load_settings() -> Settings:
    # .env is the operator's file (never committed). It does not override real env vars.
    try:
        from dotenv import load_dotenv

        load_dotenv(os.environ.get("SANGAMA_ENV_FILE", ".env"), override=False)
    except ImportError:  # pragma: no cover
        pass
    env = os.environ.get("SANGAMA_ENV", "dev")
    dev = env in ("dev", "test")
    # In dev/test, missing secrets get ephemeral random values (never persisted).
    def gen(n: int) -> bytes | None:
        return secrets.token_bytes(n) if dev else None

    helplines = _json_dict("SANGAMA_CLUSTER_HELPLINES")
    webhook = {}
    for src in ("telephony", "whatsapp", "payments"):
        v = os.environ.get(f"SANGAMA_WEBHOOK_SECRET_{src.upper()}")
        webhook[src] = v.encode() if v else (b"dev-webhook-" + src.encode() if dev else b"")
    s = Settings(
        env=env,
        database_url=os.environ.get("DATABASE_URL", ""),
        redis_url=os.environ.get("REDIS_URL"),
        signing_key=_secret("SANGAMA_SIGNING_KEY", gen(32)),
        field_key=_secret("SANGAMA_FIELD_KEY", gen(32)),
        pii_pepper=_secret("SANGAMA_PII_PEPPER", gen(32)),
        jwt_secret=_secret("SANGAMA_JWT_SECRET", gen(32)),
        webhook_secrets=webhook,
        access_token_ttl_s=_int("SANGAMA_ACCESS_TTL_S", 900),
        refresh_token_ttl_s=_int("SANGAMA_REFRESH_TTL_S", 30 * 24 * 3600),
        cors_origins=tuple(o for o in os.environ.get("SANGAMA_CORS_ORIGINS", DEV_CORS if dev else
                                                     "http://localhost:5173,http://localhost:5174").split(",") if o),
        dev_header_auth=_bool("SANGAMA_DEV_HEADER_AUTH", default=False),
        dev_clock=_bool("SANGAMA_DEV_CLOCK"),
        rate_limit_per_min=_int("SANGAMA_RATE_LIMIT_PER_MIN", 120),
        quote_ttl_s=_int("SANGAMA_QUOTE_TTL_S", 72 * 3600),
        order_mandate_ttl_s=_int("SANGAMA_ORDER_MANDATE_TTL_S", 48 * 3600),
        review_edit_days=_int("SANGAMA_REVIEW_EDIT_DAYS", 7),
        advance_bps=_int("SANGAMA_ADVANCE_BPS", 2500),
        otel_endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
        llm_provider=os.environ.get("SANGAMA_LLM", "mock"),
        telephony_provider=os.environ.get("SANGAMA_TELEPHONY", "mock"),
        whatsapp_provider=os.environ.get("SANGAMA_WHATSAPP", "mock"),
        speech_provider=os.environ.get("SANGAMA_SPEECH", "mock"),
        payments_provider=os.environ.get("SANGAMA_PAYMENTS", "sandbox"),
        storage_provider=os.environ.get("SANGAMA_STORAGE", "local"),
        storage_dir=os.environ.get("SANGAMA_STORAGE_DIR", "./var/storage"),
        sms_provider=os.environ.get("SANGAMA_SMS", "mock"),
        mail_provider=os.environ.get("SANGAMA_MAIL", "").strip().lower(),
        buyer_phone_signup=_bool("SANGAMA_BUYER_PHONE_SIGNUP"),
        demo_logins=_demo_logins(),
        google_client_id=os.environ.get("SANGAMA_GOOGLE_CLIENT_ID", "").strip(),
        public_base_url=os.environ.get("SANGAMA_PUBLIC_URL", "http://localhost:8000"),
        cluster_helplines=helplines,
        pilot_cluster=os.environ.get("SANGAMA_PILOT_CLUSTER", "channapatna"),
    )
    return s.validate()


@lru_cache(maxsize=1)
def settings() -> Settings:
    return load_settings()
