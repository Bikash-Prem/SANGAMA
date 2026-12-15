"""Hosted demo server (SANGAMA_ENV=demo): the real API on PostgreSQL or an in-memory database, real sign-in flow.

    SANGAMA_ENV=demo SANGAMA_SMS=twilio ... python scripts/serve_demo.py [--port 8000]

* DATABASE_URL=postgresql://... (Render's free PostgreSQL): the schema is migrated at start
  (alembic upgrade head) and accounts and orders survive restarts. The craft catalog and synthetic
  makers are seeded only into an empty database.
* DATABASE_URL=sqlite:// (default): data lives only in this process's RAM and every start reseeds.
  Seeded makers have no phone numbers, so no code is ever texted to a stranger.
* Sign-in is by one-time code: texted (Twilio or MSG91), or for phones listed in SANGAMA_DEMO_LOGINS
  (``+91XXXXXXXXXX:123456,...``) a code you set in the environment, with SANGAMA_SMS=mock and no paid
  SMS. Phones that are no maker's sign up as buyers.
* Staff accounts come from SANGAMA_BOOTSTRAP_STAFF on every start, e.g.
  ``admin:+919800000001,coordinator:+919800000002@channapatna``.
* Settings.validate() refuses dev sign-in headers, the dev clock, mock SMS without demo sign-ins and any database other
  than PostgreSQL or ``sqlite://`` in this mode. API docs and /metrics are off (see api/app.py).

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
        if role == "maker":
            made += link_maker_phone(svc, login, cluster)
            continue
        if role not in ("admin", "coordinator"):
            raise ValueError(f"bootstrap role must be admin, coordinator or maker: {item!r}")
        try:
            svc.create_staff_user(None, role, login, cluster=cluster or None, org="bootstrap")
            made += 1
        except Conflict:
            pass
    return made


def link_maker_phone(svc, phone: str, cluster: str) -> int:
    """Give a seeded maker (seeded without phones) this phone number, so its owner can sign in as that
    maker. A number that already has an account or a maker is left alone. Returns 1 when linked."""
    from sqlalchemy import select

    from common import crypto
    from db.models import ConsentRecord, MakerRecord, UserRecord
    from services.makers import PURPOSES

    norm = crypto.normalise_phone(phone)
    lh = crypto.lookup_hash(norm)
    with svc.tx() as s:
        if s.execute(select(MakerRecord).where(MakerRecord.phone_hash == lh)).first():
            return 0
        if s.execute(select(UserRecord).where(UserRecord.login_hash == lh)).first():
            print("SANGAMA demo: a maker number already has another account; use a number never signed in here")
            return 0
        free = select(MakerRecord).where(MakerRecord.phone_hash.is_(None), MakerRecord.erased_at.is_(None))
        if cluster:
            free = free.where(MakerRecord.cluster == cluster)
        maker = s.execute(free.order_by(MakerRecord.maker_id).limit(1)).scalar_one_or_none()
        if maker is None:
            print("SANGAMA demo: no maker without a phone to link the number to")
            return 0
        maker.phone_hash, maker.phone_enc = lh, norm
        s.add(ConsentRecord(maker_id=maker.maker_id, item="phone", purpose=PURPOSES["phone"], granted=True,
                            at=svc.clock.now(), evidence="operator linked this number at deploy"))
    return 1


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


def rename_old_designs(svc) -> int:
    """Databases seeded by older code named the two starter designs "... (synthetic)". Drop that suffix;
    nothing else about a design changes. Returns how many were renamed."""
    from sqlalchemy import select

    from db.models import DesignRecord

    old = " (synthetic)"
    with svc.tx() as s:
        rows = s.execute(select(DesignRecord).where(DesignRecord.name.endswith(old))).scalars().all()
        for d in rows:
            d.name = d.name[: -len(old)]
    if rows:
        svc.__dict__.pop("_design_names", None)
    return len(rows)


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
    cfg = load_settings()  # validate(): demo rules (no dev auth, real sign-in, PostgreSQL or in-memory DB)

    crypto.configure(cfg.field_key, cfg.pii_pepper)
    ad = build_adapters(cfg)
    if cfg.database_url != "sqlite://":
        migrate(cfg.database_url)
    svc = Sangama(make_sessionmaker(cfg.database_url), cfg.signing_key, ad.payments, sms=ad.sms,
                  jwt_secret=cfg.jwt_secret, access_ttl_s=cfg.access_token_ttl_s,
                  refresh_ttl_s=cfg.refresh_token_ttl_s)
    svc.adapters = ad
    svc.demo_logins = dict(cfg.demo_logins)  # explicit demo phones only; validate() refused them outside demo
    if cfg.sms_provider == "mock" and cfg.mail_provider == "smtp":
        # Codes go out by email (free SMTP). A mock SMS reaches nobody, so phones are refused,
        # except the explicit SANGAMA_DEMO_LOGINS phones with their fixed codes.
        ad.sms.delivers_sms = False
    elif cfg.sms_provider == "mock":
        ad.sms.delivers_email = False  # nobody can read a mock mailbox on a hosted demo: phone sign-in only
    seeded = seed_if_empty(svc, makers)
    from services.demo_scenario import seed_sell_demo, seed_order_mandate_demo

    seed_sell_demo(svc)  # DEMO makers for "Sell on SANGAMA" (once; skipped when applications exist)
    seed_order_mandate_demo(svc)  # DEMO agreements and a demo review (once; skipped when they exist)
    rename_old_designs(svc)
    svc.seed_products()  # databases created before the shop get its catalog too (no-op when present)
    made = bootstrap_staff(svc, os.environ.get("SANGAMA_BOOTSTRAP_STAFF", ""))
    where = "in-memory database" if cfg.database_url == "sqlite://" else "PostgreSQL"
    data = f"seeded {makers} synthetic makers" if seeded else "existing data kept"
    print(f"SANGAMA demo: {where}, {data}, {made} staff accounts, "
          f"SMS via {cfg.sms_provider}, {len(cfg.demo_logins)} demo sign-ins")
    return create_app(svc, cfg)


def main() -> None:  # pragma: no cover - process entrypoint
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("API_PORT", "8000")))
    ap.add_argument("--host", default="127.0.0.1")  # behind nginx in the same container
    ap.add_argument("--makers", type=int, default=6)
    a = ap.parse_args()
    # One process on purpose: with sqlite:// the in-memory database lives in it.
    uvicorn.run(build(a.makers), host=a.host, port=a.port, log_level="warning", proxy_headers=True,
                forwarded_allow_ips="127.0.0.1", timeout_graceful_shutdown=10, server_header=False)


if __name__ == "__main__":  # pragma: no cover
    main()
