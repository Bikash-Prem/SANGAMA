"""Phase 2 test harness: an in-memory service with a fake clock. Synthetic data only."""

from __future__ import annotations

from datetime import date, datetime, timezone

from adapters.payments_sandbox import SandboxPayments
from api.auth import Actor, Role
from api.service import FakeClock, Sangama
from db.session import make_sessionmaker

KEY = b"test-only-signing-key"
T0 = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
DESIGN = "channapatna-rattle-v1"
DEADLINE = date(2026, 12, 31)
FLOOR = 20_000  # Rs 200 per piece (synthetic)
PRICE_300 = 300 * FLOOR * 11 // 10 + 300_00  # floors + 10% fee + Rs 300 headroom

COORD = Actor(Role.COORDINATOR, "coord1")
BUYER = Actor(Role.BUYER, "buyer1")
SYSTEM = Actor(Role.SYSTEM, "ivr")
ADMIN = Actor(Role.ADMIN, "admin1")


def maker(mid: str) -> Actor:
    return Actor(Role.MAKER, mid)


class World:
    def __init__(self) -> None:
        self.clock = FakeClock(T0)
        self.payments = SandboxPayments()
        self.svc = Sangama(make_sessionmaker("sqlite://"), KEY, self.payments, self.clock)
        self._n = 0

    def key(self) -> str:
        self._n += 1
        return f"k{self._n}"

    def add_maker(self, mid: str, consent: bool = True) -> None:
        self.svc.register_maker(COORD, mid, mid.title(), "channapatna", consents={"mandate": consent},
                                idem_key=self.key())

    def sign(self, mid: str, qty: int = 60, floor: int = FLOOR, ready_by: date = date(2026, 12, 20),
             valid_days: int = 30, design: str = DESIGN) -> str:
        d = self.svc.draft_mandate(maker(mid), mid, design, qty, ready_by, floor, valid_days, idem_key=self.key())
        r = self.svc.confirm_mandate(maker(mid), d["draft_id"], "1", f"call-{mid}-{self._n}", idem_key=self.key())
        return r["mandate_id"]

    def makers(self, n: int, start: int = 1, **kw) -> list[str]:
        ids = []
        for i in range(start, start + n):
            mid = f"maker{i}"
            self.add_maker(mid)
            self.sign(mid, **kw)
            ids.append(mid)
        return ids

    def order(self, qty: int = 300, deadline: date = DEADLINE, sourcing_days: int = 7) -> str:
        return self.svc.request_order(BUYER, DESIGN, qty, deadline, sourcing_days, idem_key=self.key())["order_id"]

    def quoted_and_approved(self, order_id: str, price: int = PRICE_300) -> dict:
        q = self.svc.quote(COORD, order_id, price, idem_key=self.key())
        assert q["ok"], q
        self.svc.accept_quote(BUYER, order_id, idem_key=self.key())
        for mid in sorted({l["maker_id"] for l in self.board(order_id)["lines"] if not l["approved"]}):
            self.svc.maker_approve(maker(mid), order_id, mid, idem_key=self.key())
        return self.board(order_id)

    def board(self, order_id: str) -> dict:
        return self.svc.order_detail(COORD, order_id)

    def finish(self, order_id: str, mids: list[str] | None = None) -> None:
        b = self.board(order_id)
        qty = {}
        for l in b["lines"]:
            qty[l["maker_id"]] = qty.get(l["maker_id"], 0) + l["qty"]
        for mid in mids or qty:
            q = qty[mid]
            self.svc.checkin(maker(mid), order_id, mid, {"turning": q, "lacquering": q, "finishing": q},
                             idem_key=self.key())

    def event_types(self, order_id: str) -> list[str]:
        return [e["type"] for e in self.board(order_id)["events"]]


def test_settings(**over):
    """Settings for API tests: dev header auth on, deterministic webhook secrets, in-memory DB."""
    import secrets as _s

    from common.config import Settings

    base = dict(env="test", database_url="sqlite://", signing_key=KEY, field_key=_s.token_bytes(32),
                pii_pepper=b"pepper", jwt_secret=b"j" * 32, dev_header_auth=True,
                webhook_secrets={"telephony": b"wh-tel", "whatsapp": b"wh-wa", "payments": b"wh-pay"},
                cors_origins=("http://localhost:5173",), rate_limit_per_min=6000)
    base.update(over)
    return Settings(**base)


test_settings.__test__ = False  # not a pytest test


def client(world, **over):
    from fastapi.testclient import TestClient

    from api.app import create_app

    return TestClient(create_app(world.svc, test_settings(**over)))
