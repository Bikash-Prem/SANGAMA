"""HTTP layer: RBAC, idempotency header, trace IDs, and what each role can see."""

import json

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from tests.helpers import DESIGN, FLOOR, PRICE_300, World


def H(role, actor, key=None):
    h = {"X-Role": role, "X-Actor-Id": actor}
    if key:
        h["Idempotency-Key"] = key
    return h


@pytest.fixture
def env():
    w = World()
    return w, TestClient(create_app(w.svc))


def _five_makers(w):
    w.makers(5, floor=31_337)


def test_health_and_trace_id(env):
    _, c = env
    r = c.get("/health", headers={"X-Trace-Id": "abc123"})
    assert r.status_code == 200 and r.headers["X-Trace-Id"] == "abc123"


def test_idempotency_header_required(env):
    _, c = env
    r = c.post("/orders", json={"design_class": DESIGN, "qty": 10, "deadline": "2026-12-31"}, headers=H("buyer", "b1"))
    assert r.status_code == 400


def test_missing_identity_is_403(env):
    _, c = env
    assert c.get("/board").status_code == 403


def test_rbac(env):
    w, c = env
    _five_makers(w)
    r = c.post("/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"}, headers=H("buyer", "b1", "o1"))
    oid = r.json()["order_id"]
    assert c.post(f"/orders/{oid}/quote", json={"price_paise": 10**8}, headers=H("buyer", "b1", "q")).status_code == 403
    assert c.get("/board", headers=H("buyer", "b1")).status_code == 403
    assert c.get("/makers/maker2/mandates", headers=H("maker", "maker1")).status_code == 403
    assert c.get(f"/orders/{oid}", headers=H("buyer", "someone-else")).status_code == 404
    assert c.post("/makers", json={"maker_id": "x", "display_name": "X", "cluster": "c"},
                  headers=H("maker", "x", "r")).status_code == 403


def test_buyer_and_coordinator_never_see_floors(env):
    w, c = env
    _five_makers(w)
    oid = c.post("/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                 headers=H("buyer", "b1", "o1")).json()["order_id"]
    price = 300 * 31_337 * 11 // 10 + 1000
    assert c.post(f"/orders/{oid}/quote", json={"price_paise": price}, headers=H("coordinator", "c1", "q")).json()["ok"]
    buyer = json.dumps(c.get(f"/orders/{oid}", headers=H("buyer", "b1")).json())
    board = json.dumps(c.get(f"/board/{oid}", headers=H("coordinator", "c1")).json())
    assert "31337" not in buyer and "31337" not in board
    assert "maker1" not in buyer and "mnd_" not in buyer  # no maker or mandate identities
    assert "unit_pay" not in board
    own = c.get("/makers/maker1/mandates", headers=H("maker", "maker1")).json()
    assert own[0]["floor_paise"] == 31_337  # she sees her own floor
    pending = c.get("/makers/maker1/pending", headers=H("maker", "maker1")).json()
    assert pending["lines"][0]["unit_pay_paise"] >= 31_337


def test_end_to_end_over_http(env):
    w, c = env
    for i in range(1, 5):
        w.add_maker(f"maker{i}")
        w.sign(f"maker{i}")
    oid = c.post("/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                 headers=H("buyer", "b1", "o1")).json()["order_id"]
    r = c.post(f"/orders/{oid}/quote", json={"price_paise": PRICE_300}, headers=H("coordinator", "c1", "q1")).json()
    assert not r["ok"] and r["order"]["status_text"] == "firm 240, 60 still being sourced"
    # fifth maker over the voice channel's endpoints
    c.post("/makers", json={"maker_id": "maker5", "display_name": "M5", "cluster": "channapatna",
                            "consents": {"mandate": True}}, headers=H("coordinator", "c1", "r5"))
    d = c.post("/mandates/drafts", json={"maker_id": "maker5", "design_class": DESIGN, "qty": 60,
                                         "ready_by": "2026-12-20", "floor_paise": FLOOR},
               headers=H("maker", "maker5", "d5")).json()
    conf = c.post(f"/mandates/drafts/{d['draft_id']}/confirm", json={"digit": "1", "call_ref": "call-5"},
                  headers=H("maker", "maker5", "c5"))
    assert conf.json()["status"] == "CONFIRMED"
    r = c.post(f"/orders/{oid}/quote", json={"price_paise": PRICE_300}, headers=H("coordinator", "c1", "q2")).json()
    assert r["ok"] and r["order"]["quote"]["p_on_time"] is not None
    c.post(f"/orders/{oid}/accept", headers=H("buyer", "b1", "acc"))
    for i in range(1, 6):
        c.post(f"/orders/{oid}/makers/maker{i}/approve", headers=H("maker", f"maker{i}", f"ap{i}"))
    assert c.get(f"/orders/{oid}", headers=H("buyer", "b1")).json()["state"] == "APPROVED"
    bad = c.post(f"/orders/{oid}/settle", headers=H("coordinator", "c1", "st"))
    assert bad.status_code == 409
    audit = c.get("/audit/verify", headers=H("admin", "a1")).json()
    assert audit["ok"]
    m = c.get("/metrics", headers=H("admin", "a1")).json()
    assert m["guard_decisions"]["SHORT"] == 1 and m["guard_decisions"]["APPROVED"] == 1
    assert m["transitions_rejected"] == 1
