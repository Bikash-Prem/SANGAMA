"""Local demo server with SYNTHETIC data and NO database file.

    python scripts/dev_server.py [--port 8000] [--makers 4]

Runs the real API on an in-memory SQLite database (it exists only in this
process's RAM and is gone when it stops), seeded with craft schemas and synthetic
makers who have signed mandates. Dev sign-in and a movable clock are on. This is
for demos, the web apps and end-to-end tests; for anything else, point
DATABASE_URL at your own PostgreSQL and run `alembic upgrade head`.
"""

from __future__ import annotations

import argparse
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SANGAMA_NO_DEFAULT_APP", "1")


# The Android app (web/apps/web, Capacitor) loads from http://localhost or https://localhost
# depending on SANGAMA_ANDROID_SCHEME, so the dev API accepts both.
MOBILE_CORS = ("http://localhost", "https://localhost")


def build(makers: int = 4, rate_limit: int = 100_000, order_demo: bool = True):
    import uvicorn  # noqa: F401  (import check)

    from adapters.registry import build_adapters
    from api.app import create_app
    from common import crypto
    from common.config import DEV_CORS, Settings
    from db.session import make_sessionmaker
    from services import FakeClock, Sangama
    from services.demo_scenario import seed_world

    cfg = Settings(env="dev", database_url="sqlite://", signing_key=secrets.token_bytes(32),
                   field_key=secrets.token_bytes(32), pii_pepper=secrets.token_bytes(16),
                   jwt_secret=secrets.token_bytes(32), dev_header_auth=True, dev_clock=True,
                   webhook_secrets={"telephony": b"dev-webhook-telephony", "whatsapp": b"dev-webhook-whatsapp",
                                    "payments": b"dev-webhook-payments"},
                   cors_origins=tuple(DEV_CORS.split(",")) + MOBILE_CORS,
                   cluster_helplines={"channapatna": {"name": "Channapatna coordinator desk (synthetic)",
                                                      "phone": "+919000000500"}},
                   rate_limit_per_min=rate_limit, public_base_url="http://localhost:8000")
    crypto.configure(cfg.field_key, cfg.pii_pepper)
    ad = build_adapters(cfg)
    clock = FakeClock(datetime.now(timezone.utc).replace(microsecond=0))
    svc = Sangama(make_sessionmaker("sqlite://"), cfg.signing_key, ad.payments, clock, sms=ad.sms,
                  jwt_secret=cfg.jwt_secret)
    svc.adapters = ad
    seed_world(svc, makers, buyer=True)
    from services.demo_scenario import seed_order_mandate_demo, seed_sell_demo

    seed_sell_demo(svc)  # two labelled DEMO makers: one verified with a live listing, one waiting
    if order_demo:
        seed_order_mandate_demo(svc)  # DEMO: one agreement signed, one waiting, one declined; a demo review with a reply
    return create_app(svc, cfg)


def main() -> None:  # pragma: no cover - process entrypoint
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--makers", type=int, default=4)
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--no-order-demo", action="store_true", help="skip the DEMO order agreement and review seed (it promises 180 pieces)")
    ap.add_argument("--rate-limit", type=int, default=100_000, help="requests/min per IP and per user")
    a = ap.parse_args()
    print(f"SANGAMA dev server: SYNTHETIC data, in-memory DB (nothing written to disk), {a.makers} makers signed")
    uvicorn.run(build(a.makers, a.rate_limit, not a.no_order_demo), host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":  # pragma: no cover
    main()
