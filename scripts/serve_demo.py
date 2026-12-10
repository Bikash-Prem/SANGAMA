"""Hosted demo server (SANGAMA_ENV=demo): the real API on an in-memory database, real sign-in.

    SANGAMA_ENV=demo SANGAMA_SMS=twilio ... python scripts/serve_demo.py [--port 8000]

* Data lives only in this process's RAM. Every start reseeds the craft catalog and synthetic
  makers with signed mandates (no phone numbers, so no code is ever texted to a stranger).
* Sign-in is by one-time SMS code (Twilio or MSG91). Phones that are no maker's sign up as buyers.
* Staff accounts come from SANGAMA_BOOTSTRAP_STAFF on every start, e.g.
  ``admin:+919800000001,coordinator:+919800000002@channapatna``.
* Settings.validate() refuses dev sign-in headers, the dev clock, mock SMS and any database other
  than ``sqlite://`` in this mode. API docs and /metrics are off (see api/app.py).

Secrets may be any long random string (Render's generateValue); keys that must be exactly 32 bytes
are derived from them with SHA-256.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SANGAMA_NO_DEFAULT_APP", "1")


def derive_keys(env: dict) -> None:
    """Turn operator-supplied random strings into the exact-length keys the app needs.
    Values already in ``b64:`` form are left alone."""
    import base64

    for name in ("SANGAMA_FIELD_KEY", "SANGAMA_SIGNING_KEY", "SANGAMA_JWT_SECRET"):
        raw = env.get(name, "")
        if raw and not raw.startswith("b64:"):
            env[name] = "b64:" + base64.urlsafe_b64encode(hashlib.sha256(raw.encode()).digest()).decode()


def origin_from_platform(env: dict) -> None:
    """On Render, default the public URL and the CORS allow-list to the service's own URL
    (RENDER_EXTERNAL_URL). Explicit settings always win."""
    url = env.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    if url:
        env.setdefault("SANGAMA_PUBLIC_URL", url)
        # The Android app (Capacitor, androidScheme https) sends Origin: https://localhost and keeps its
        # tokens in app storage. A web page on https://localhost gains nothing: the refresh cookie is
        # SameSite=Strict (never sent cross-site) and refresh also needs the CSRF double-submit token.
        env.setdefault("SANGAMA_CORS_ORIGINS", f"{url},https://localhost")


def bootstrap_staff(svc, spec: str) -> int:
    """Create staff from ``role:login[@cluster]`` items (login = phone or email). Existing logins are left alone."""
    from services.errors import Conflict

    made = 0
    for item in (x.strip() for x in spec.split(",") if x.strip()):
        role, _, rest = item.partition(":")
        # The cluster follows the last "@"; a tail with a dot is an email domain, not a cluster.
        login, sep, cluster = rest.rpartition("@")
        if not sep or "." in cluster:
            login, cluster = rest, ""
        if role not in ("admin", "coordinator"):
            raise ValueError(f"bootstrap staff role must be admin or coordinator: {item!r}")
        try:
            svc.create_staff_user(None, role, login, cluster=cluster or None, org="bootstrap")
            made += 1
        except Conflict:
            pass
    return made


def seed_if_empty(svc, makers: int) -> bool:
    """Seed the catalog and synthetic makers once. A persistent database keeps its data across
    restarts, so a restart must not seed again. Returns True when it seeded."""
    from sqlalchemy import func, select

    from db.models import MakerRecord
    from services.demo_scenario import seed_world

    with svc.tx() as s:
        if s.execute(select(func.count()).select_from(MakerRecord)).scalar_one():
            return False
    seed_world(svc, makers, phones=False)
    return True


def migrate(url: str) -> None:
    """Bring a PostgreSQL schema up to date (alembic upgrade head). In-memory SQLite is created
    from the models instead."""
    from alembic import command
    from alembic.config import Config

    here = Path(__file__).resolve().parents[1] / "db" / "migrations"
    cfg = Config()
    cfg.set_main_option("script_location", os.environ.get("SANGAMA_MIGRATIONS_DIR", str(here)))
    cfg.attributes["url"] = url
    command.upgrade(cfg, "head")


def build(makers: int = 6):
    from adapters.registry import build_adapters
    from api.app import create_app
    from common import crypto
    from common.config import load_settings
    from db.session import make_sessionmaker
    from services import Sangama

    os.environ.setdefault("SANGAMA_ENV", "demo")
    os.environ.setdefault("DATABASE_URL", "sqlite://")
    derive_keys(os.environ)
    origin_from_platform(os.environ)
    cfg = load_settings()  # validate(): demo rules (no dev auth, real SMS, in-memory DB only)

    crypto.configure(cfg.field_key, cfg.pii_pepper)
    ad = build_adapters(cfg)
    if cfg.database_url != "sqlite://":
        migrate(cfg.database_url)
    svc = Sangama(make_sessionmaker(cfg.database_url), cfg.signing_key, ad.payments, sms=ad.sms,
                  jwt_secret=cfg.jwt_secret, access_ttl_s=cfg.access_token_ttl_s,
                  refresh_ttl_s=cfg.refresh_token_ttl_s)
    svc.adapters = ad
    seeded = seed_if_empty(svc, makers)
    made = bootstrap_staff(svc, os.environ.get("SANGAMA_BOOTSTRAP_STAFF", ""))
    where = "in-memory database" if cfg.database_url == "sqlite://" else "PostgreSQL"
    data = f"seeded {makers} synthetic makers" if seeded else "existing data kept"
    codes = ", ".join(c for c, on in (("SMS via " + cfg.sms_provider, cfg.sms_provider != "none"),
                                      ("email via SMTP", cfg.mail_provider == "smtp")) if on)
    print(f"SANGAMA demo: {where}, {data}, {made} staff accounts, sign-in codes by {codes}")
    return create_app(svc, cfg)


def main() -> None:  # pragma: no cover - process entrypoint
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("API_PORT", "8000")))
    ap.add_argument("--host", default="127.0.0.1")  # behind nginx in the same container
    ap.add_argument("--makers", type=int, default=6)
    a = ap.parse_args()
    # One process: with the in-memory database the data lives in it (Postgres would allow more).
    uvicorn.run(build(a.makers), host=a.host, port=a.port, log_level="warning", proxy_headers=True,
                forwarded_allow_ips="127.0.0.1", timeout_graceful_shutdown=10, server_header=False)


if __name__ == "__main__":  # pragma: no cover
    main()
