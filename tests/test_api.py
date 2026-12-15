"""HTTP layer: /v1 routes, RBAC, idempotency header, problem+json, ETags, what each role sees."""

import json

import pytest

from tests.helpers import DESIGN, FLOOR, PRICE_300, World, client


def H(role, actor, key=None):
    h = {"X-Role": role, "X-Actor-Id": actor}
    if key:
        h["Idempotency-Key"] = key
    return h


@pytest.fixture
def env():
    w = World()
    return w, client(w)


def test_health_ready_and_trace_id(env):
    _, c = env
    r = c.get("/healthz", headers={"X-Trace-Id": "abc123"})
    assert r.status_code == 200 and r.headers["X-Trace-Id"] == "abc123"
    assert c.get("/readyz").json() == {"ok": True, "checks": {"database": "ok"}}


def test_errors_are_problem_json(env):
    _, c = env
    r = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 10, "deadline": "2026-12-31"}, headers=H("buyer", "b1"))
    assert r.status_code == 400 and r.headers["content-type"] == "application/problem+json"
    body = r.json()
    assert body["status"] == 400 and body["type"].endswith("bad_request") and body["trace_id"]
    r = c.post("/v1/orders", json={"design_class": DESIGN, "qty": -1, "deadline": "x"}, headers=H("buyer", "b1", "k"))
    assert r.status_code == 422 and r.json()["code"] == "validation" and r.json()["errors"]
    r = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 1, "deadline": "2026-12-31", "evil": 1},
               headers=H("buyer", "b1", "k2"))
    assert r.status_code == 422  # unknown fields refused


def test_missing_identity_is_401(env):
    _, c = env
    r = c.get("/v1/board")
    assert r.status_code == 401 and r.headers["WWW-Authenticate"] == "Bearer"


def test_rbac(env):
    w, c = env
    w.makers(5, floor=31_337)
    oid = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                 headers=H("buyer", "b1", "o1")).json()["order_id"]
    assert c.post(f"/v1/orders/{oid}/quote", json={"price_paise": 10**8}, headers=H("buyer", "b1", "q")).status_code == 403
    assert c.get("/v1/board", headers=H("buyer", "b1")).status_code == 403
    assert c.get("/v1/makers/maker2/mandates", headers=H("maker", "maker1")).status_code == 403
    assert c.get(f"/v1/orders/{oid}", headers=H("buyer", "someone-else")).status_code == 404
    assert c.post("/v1/makers", json={"maker_id": "x", "display_name": "X", "cluster": "c"},
                  headers=H("maker", "x", "r")).status_code == 403
    assert c.put("/v1/admin/clusters/x", json={"name": "x", "craft_id": "y"},
                 headers=H("coordinator", "c")).status_code == 403


def test_buyer_and_coordinator_never_see_floors(env):
    w, c = env
    w.makers(5, floor=31_337)
    oid = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                 headers=H("buyer", "b1", "o1")).json()["order_id"]
    price = 300 * 31_337 * 11 // 10 + 1000
    assert c.post(f"/v1/orders/{oid}/quote", json={"price_paise": price},
                  headers=H("coordinator", "c1", "q")).json()["ok"]
    buyer = json.dumps(c.get(f"/v1/orders/{oid}", headers=H("buyer", "b1")).json())
    board = json.dumps(c.get(f"/v1/board/{oid}", headers=H("coordinator", "c1")).json())
    assert "31337" not in buyer and "31337" not in board
    assert "maker1" not in buyer and "mnd_" not in buyer
    assert "unit_pay" not in board
    own = c.get("/v1/makers/maker1/mandates", headers=H("maker", "maker1")).json()["items"]
    assert own[0]["floor_paise"] == 31_337
    pending = c.get("/v1/makers/maker1/pending", headers=H("maker", "maker1")).json()
    assert pending["lines"][0]["unit_pay_paise"] >= 31_337


def test_etag_and_if_none_match(env):
    w, c = env
    oid = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 10, "deadline": "2026-12-31"},
                 headers=H("buyer", "b1", "o1")).json()["order_id"]
    r = c.get(f"/v1/orders/{oid}", headers=H("buyer", "b1"))
    etag = r.headers["ETag"]
    assert c.get(f"/v1/orders/{oid}", headers={**H("buyer", "b1"), "If-None-Match": etag}).status_code == 304
    c.post(f"/v1/orders/{oid}/quote", json={"price_paise": 10**7}, headers=H("coordinator", "c1", "q"))
    assert c.get(f"/v1/orders/{oid}", headers={**H("buyer", "b1"), "If-None-Match": etag}).status_code == 200


def test_if_match_precondition(env):
    w, c = env
    w.makers(5)
    oid = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                 headers=H("buyer", "b1", "o1")).json()["order_id"]
    c.post(f"/v1/orders/{oid}/quote", json={"price_paise": PRICE_300}, headers=H("coordinator", "c1", "q"))
    r = c.post(f"/v1/orders/{oid}/accept", headers={**H("buyer", "b1", "a"), "If-Match": 'W/"stale-1"'})
    assert r.status_code == 412


def test_end_to_end_over_http(env):
    w, c = env
    for i in range(1, 5):
        w.add_maker(f"maker{i}")
        w.sign(f"maker{i}")
    oid = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                 headers=H("buyer", "b1", "o1")).json()["order_id"]
    r = c.post(f"/v1/orders/{oid}/quote", json={"price_paise": PRICE_300},
               headers=H("coordinator", "c1", "q1")).json()
    assert not r["ok"] and r["order"]["status_text"] == "firm 240, 60 still being sourced"
    c.post("/v1/makers", json={"maker_id": "maker5", "display_name": "M5", "cluster": "channapatna",
                               "consents": {"mandate": True}}, headers=H("coordinator", "c1", "r5"))
    d = c.post("/v1/mandates/drafts", json={"maker_id": "maker5", "design_class": DESIGN, "qty": 60,
                                            "ready_by": "2026-12-20", "floor_paise": FLOOR},
               headers=H("maker", "maker5", "d5")).json()
    conf = c.post(f"/v1/mandates/drafts/{d['draft_id']}/confirm", json={"digit": "1", "call_ref": "call-5"},
                  headers=H("maker", "maker5", "c5"))
    assert conf.json()["status"] == "CONFIRMED"
    r = c.post(f"/v1/orders/{oid}/quote", json={"price_paise": PRICE_300},
               headers=H("coordinator", "c1", "q2")).json()
    assert r["ok"] and r["order"]["quote"]["p_on_time"] is not None
    c.post(f"/v1/orders/{oid}/accept", headers=H("buyer", "b1", "acc"))
    for i in range(1, 6):
        who = f"maker{i}"
        mine = [m for m in c.get("/v1/order-mandates", headers=H("maker", who)).json()["items"] if m["status"] == "SENT"]
        assert len(mine) == 1
        # the old approve route is closed while a mandate waits to be signed
        assert c.post(f"/v1/orders/{oid}/makers/{who}/approve", headers=H("maker", who, f"no{i}")).status_code == 409
        rb = c.post(f"/v1/order-mandates/{mine[0]['id']}/read-back", json={"lang": "en"}, headers=H("maker", who, f"rb{i}")).json()
        code = "".join(rb["text"].rstrip(".").split()[-4:])
        r = c.post(f"/v1/order-mandates/{mine[0]['id']}/sign", json={"code": code}, headers=H("maker", who, f"ap{i}"))
        assert r.status_code == 200 and r.json()["status"] == "SIGNED"
    assert c.get(f"/v1/orders/{oid}", headers=H("buyer", "b1")).json()["state"] == "APPROVED"
    assert c.post(f"/v1/orders/{oid}/settle", headers=H("coordinator", "c1", "st")).status_code == 409
    assert c.get("/v1/admin/audit/verify", headers=H("admin", "a1")).json()["ok"]
    m = c.get("/v1/admin/metrics/pilot", headers=H("admin", "a1")).json()
    assert m["guard_refusal_rate"] == 0.5
    prom = c.get("/metrics")
    assert prom.status_code == 200 and b"sangama_guard_decisions_total" in prom.content
