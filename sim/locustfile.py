"""Load test: realistic, read-heavy mix of buyers, coordinators and makers. SYNTHETIC.

    python scripts/dev_server.py --port 8000 --makers 40 --rate-limit 100000000
    locust -f sim/locustfile.py --host http://127.0.0.1:8000 --headless -u 100 -r 20 -t 60s --csv reports/load_100

Uses dev header auth (the dev server only), so the numbers measure the API, not OTP.
"""

from __future__ import annotations

import random
import uuid
from datetime import date, timedelta

from locust import HttpUser, between, task

DESIGN = "channapatna-rattle-v1"
DEADLINE = (date.today() + timedelta(days=30)).isoformat()


def H(role: str, actor: str, mutate: bool = False) -> dict:
    h = {"X-Role": role, "X-Actor-Id": actor}
    if mutate:
        h["Idempotency-Key"] = uuid.uuid4().hex
    return h


class Buyer(HttpUser):
    weight = 6
    wait_time = between(1, 4)

    def on_start(self):
        self.me = f"buyer{random.randint(1, 200)}"
        r = self.client.post("/v1/orders", json={"design_class": DESIGN, "qty": random.choice([60, 120, 300]),
                                                 "deadline": DEADLINE}, headers=H("buyer", self.me, True),
                             name="POST /v1/orders")
        self.order = r.json().get("order_id") if r.ok else None

    @task(5)
    def view_order(self):
        if self.order:
            self.client.get(f"/v1/orders/{self.order}", headers=H("buyer", self.me), name="GET /v1/orders/{id}")

    @task(2)
    def list_orders(self):
        self.client.get("/v1/orders?limit=20", headers=H("buyer", self.me), name="GET /v1/orders")

    @task(1)
    def catalog(self):
        self.client.get("/v1/catalog", headers=H("buyer", self.me), name="GET /v1/catalog")


class Coordinator(HttpUser):
    weight = 2
    wait_time = between(2, 6)

    @task(4)
    def board(self):
        self.client.get("/v1/board?limit=50", headers=H("coordinator", "coord1"), name="GET /v1/board")

    @task(1)
    def quote(self):
        # Proposes a price through the guard on a recent sourcing order (often refused: capacity is finite).
        r = self.client.get("/v1/board?state=SOURCING&limit=5", headers=H("coordinator", "coord1"),
                            name="GET /v1/board?state")
        items = r.json().get("items", []) if r.ok else []
        if items:
            o = random.choice(items)
            self.client.post(f"/v1/orders/{o['order_id']}/quote", json={"price_paise": o["qty"] * 23_000},
                             headers=H("coordinator", "coord1", True), name="POST /v1/orders/{id}/quote (guard)")


class Maker(HttpUser):
    weight = 2
    wait_time = between(3, 8)

    def on_start(self):
        self.me = f"maker{random.randint(1, 40)}"

    @task(3)
    def pending(self):
        self.client.get(f"/v1/makers/{self.me}/pending", headers=H("maker", self.me), name="GET /v1/makers/{id}/pending")

    @task(1)
    def signals(self):
        self.client.get(f"/v1/signals/{DESIGN}", headers=H("maker", self.me), name="GET /v1/signals/{design}")
