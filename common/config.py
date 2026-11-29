"""Per-environment configuration from environment variables (12-factor).

Secrets come from the environment, injected by the platform's secret manager
(GCP Secret Manager in production). Nothing secret is ever committed.
"""

from __future__ import annotations

import base64
import os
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
    otel_endpoint: str | None = None
    llm_provider: str = "mock"          # mock | anthropic
    telephony_provider: str = "mock"    # mock | exotel | twilio
    whatsapp_provider: str = "mock"     # mock | meta
    speech_provider: str = "mock"       # mock | bhashini
    payments_provider: str = "sandbox"  # sandbox | razorpay
    storage_provider: str = "local"     # local | gcs
    storage_dir: str = "./var/storage"
    public_base_url: str = "http://localhost:8000"

    @property
    def is_prod(self) -> bool:
        return self.env in ("prod", "staging")

    def validate(self) -> "Settings":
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
        if self.field_key and len(self.field_key) != 32:
            raise ConfigError("SANGAMA_FIELD_KEY must decode to 32 bytes")
        return self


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
        cors_origins=tuple(o for o in os.environ.get("SANGAMA_CORS_ORIGINS", "http://localhost:5173,http://localhost:5174").split(",") if o),
        dev_header_auth=_bool("SANGAMA_DEV_HEADER_AUTH", default=False),
        dev_clock=_bool("SANGAMA_DEV_CLOCK"),
        rate_limit_per_min=_int("SANGAMA_RATE_LIMIT_PER_MIN", 120),
        quote_ttl_s=_int("SANGAMA_QUOTE_TTL_S", 72 * 3600),
        otel_endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
        llm_provider=os.environ.get("SANGAMA_LLM", "mock"),
        telephony_provider=os.environ.get("SANGAMA_TELEPHONY", "mock"),
        whatsapp_provider=os.environ.get("SANGAMA_WHATSAPP", "mock"),
        speech_provider=os.environ.get("SANGAMA_SPEECH", "mock"),
        payments_provider=os.environ.get("SANGAMA_PAYMENTS", "sandbox"),
        storage_provider=os.environ.get("SANGAMA_STORAGE", "local"),
        storage_dir=os.environ.get("SANGAMA_STORAGE_DIR", "./var/storage"),
        public_base_url=os.environ.get("SANGAMA_PUBLIC_URL", "http://localhost:8000"),
    )
    return s.validate()


@lru_cache(maxsize=1)
def settings() -> Settings:
    return load_settings()
