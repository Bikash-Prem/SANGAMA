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
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SANGAMA_NO_DEFAULT_APP", "1")


def build(makers: int = 4, rate_limit: int = 100_000):
    import uvicorn  # noqa: F401  (import check)

    from adapters.registry import build_adapters
    from api.app import create_app
    from api.auth import Actor, Role
    from common import crypto
    from common.config import Settings
    from db.seed import seed_catalog
    from db.session import make_sessionmaker
    from services import FakeClock, Sangama

    cfg = Settings(env="dev", database_url="sqlite://", signing_key=secrets.token_bytes(32),
                   field_key=secrets.token_bytes(32), pii_pepper=secrets.token_bytes(16),
                   jwt_secret=secrets.token_bytes(32), dev_header_auth=True, dev_clock=True,
                   webhook_secrets={"telephony": b"dev-webhook-telephony", "whatsapp": b"dev-webhook-whatsapp",
                                    "payments": b"dev-webhook-payments"},
                   cors_origins=("http://localhost:5173", "http://localhost:5174", "http://localhost:4173",
                                 "http://localhost:4174"),
                   rate_limit_per_min=rate_limit, public_base_url="http://localhost:8000")
    crypto.configure(cfg.field_key, cfg.pii_pepper)
    ad = build_adapters(cfg)
    clock = FakeClock(datetime.now(timezone.utc).replace(microsecond=0))
    svc = Sangama(make_sessionmaker("sqlite://"), cfg.signing_key, ad.payments, clock, sms=ad.sms,
                  jwt_secret=cfg.jwt_secret)
    svc.adapters = ad
    seed_catalog(svc)
    coord = Actor(Role.COORDINATOR, "coord1", "channapatna")
    ready = clock.now().date() + timedelta(days=20)
    for i in range(1, makers + 1):
        mid = f"maker{i}"
        svc.register_maker(coord, mid, f"Synthetic maker {i}", "channapatna", language="kn",
                           consents={"mandate": True, "phone": True, "photo": True, "story_public": True,
                                     "voice_public": True},
                           phone=f"+9190000000{i:02d}", evidence="synthetic seed", idem_key=f"seed-{mid}")
        maker = Actor(Role.MAKER, mid)
        d = svc.draft_mandate(maker, mid, "channapatna-rattle-v1", 60, ready, 20_000, 30, idem_key=f"seed-d-{mid}")
        svc.confirm_mandate(maker, d["draft_id"], "1", f"seed-call-{mid}", idem_key=f"seed-c-{mid}")
    return create_app(svc, cfg)


def main() -> None:  # pragma: no cover - process entrypoint
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--makers", type=int, default=4)
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--rate-limit", type=int, default=100_000, help="requests/min per IP and per user")
    a = ap.parse_args()
    print(f"SANGAMA dev server: SYNTHETIC data, in-memory DB (nothing written to disk), {a.makers} makers signed")
    uvicorn.run(build(a.makers, a.rate_limit), host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":  # pragma: no cover
    main()
