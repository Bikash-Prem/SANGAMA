"""Hosted demo server (SANGAMA_ENV=demo): the real API on an in-memory database, real sign-in flow.

    SANGAMA_ENV=demo SANGAMA_SMS=twilio ... python scripts/serve_demo.py [--port 8000]

* Data lives only in this process's RAM. Every start reseeds the craft catalog and synthetic
  makers with signed mandates (no phone numbers, so no code is ever texted to a stranger).
* Sign-in is by one-time code: texted (Twilio or MSG91), or for phones listed in SANGAMA_DEMO_LOGINS
  (``+91XXXXXXXXXX:123456,...``) a code you set in the environment, with SANGAMA_SMS=mock and no paid
  SMS. Phones that are no maker's sign up as buyers.
* Staff accounts come from SANGAMA_BOOTSTRAP_STAFF on every start, e.g.
  ``admin:+919800000001,coordinator:+919800000002@channapatna``.
* Settings.validate() refuses dev sign-in headers, the dev clock, mock SMS without demo sign-ins and any database other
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
        env.setdefault("SANGAMA_CORS_ORIGINS", url)


def bootstrap_staff(svc, spec: str) -> int:
    """Create staff from ``role:login[@cluster]`` items. Existing logins are left alone."""
    from services.errors import Conflict

    made = 0
    for item in (x.strip() for x in spec.split(",") if x.strip()):
        role, _, rest = item.partition(":")
        login, _, cluster = rest.partition("@")
        if role not in ("admin", "coordinator"):
            raise ValueError(f"bootstrap staff role must be admin or coordinator: {item!r}")
        try:
            svc.create_staff_user(None, role, login, cluster=cluster or None, org="bootstrap")
            made += 1
        except Conflict:
            pass
    return made


def build(makers: int = 6):
    from adapters.registry import build_adapters
    from api.app import create_app
    from common import crypto
    from common.config import load_settings
    from db.session import make_sessionmaker
    from services import Sangama
    from services.demo_scenario import seed_world

    os.environ.setdefault("SANGAMA_ENV", "demo")
    os.environ.setdefault("DATABASE_URL", "sqlite://")
    derive_keys(os.environ)
    origin_from_platform(os.environ)
    cfg = load_settings()  # validate(): demo rules (no dev auth, real SMS, in-memory DB only)

    crypto.configure(cfg.field_key, cfg.pii_pepper)
    ad = build_adapters(cfg)
    svc = Sangama(make_sessionmaker("sqlite://"), cfg.signing_key, ad.payments, sms=ad.sms,
                  jwt_secret=cfg.jwt_secret, access_ttl_s=cfg.access_token_ttl_s,
                  refresh_ttl_s=cfg.refresh_token_ttl_s)
    svc.adapters = ad
    svc.demo_logins = dict(cfg.demo_logins)  # explicit demo phones only; validate() refused them outside demo
    if cfg.sms_provider == "mock":
        ad.sms.delivers_email = False  # nobody can read a mock mailbox on a hosted demo: phone sign-in only
    seed_world(svc, makers, phones=False)
    made = bootstrap_staff(svc, os.environ.get("SANGAMA_BOOTSTRAP_STAFF", ""))
    print(f"SANGAMA demo: in-memory data reseeded ({makers} synthetic makers), {made} staff accounts, "
          f"SMS via {cfg.sms_provider}, {len(cfg.demo_logins)} demo sign-ins")
    return create_app(svc, cfg)


def main() -> None:  # pragma: no cover - process entrypoint
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("API_PORT", "8000")))
    ap.add_argument("--host", default="127.0.0.1")  # behind nginx in the same container
    ap.add_argument("--makers", type=int, default=6)
    a = ap.parse_args()
    # One process on purpose: the in-memory database lives in it.
    uvicorn.run(build(a.makers), host=a.host, port=a.port, log_level="warning", proxy_headers=True,
                forwarded_allow_ips="127.0.0.1", timeout_graceful_shutdown=10, server_header=False)


if __name__ == "__main__":  # pragma: no cover
    main()
