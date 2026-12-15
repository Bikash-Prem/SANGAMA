"""Routes filed by the frontend in design/api-gaps.md (G1-G12). Synthetic data only."""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from api.auth import Actor, Role
from api.service import FakeClock, Sangama
from db.seed import seed_catalog
from db.session import make_sessionmaker
from tests.helpers import COORD, KEY, World, client, test_settings


def H(role, actor, key=None):
    h = {"X-Role": role, "X-Actor-Id": actor}
    if key:
        h["Idempotency-Key"] = key
    return h


# ---------------------------------------------------------------- G1 / G2 / G3: dev routes
@pytest.fixture
def demo_client():
    from adapters.payments_sandbox import SandboxPayments
    from api.app import create_app

    clock = FakeClock(datetime.now(timezone.utc).replace(microsecond=0))
    svc = Sangama(make_sessionmaker("sqlite://"), KEY, SandboxPayments(), clock)
    return TestClient(create_app(svc, test_settings()))


def test_demo_reset_and_every_step_runs_the_story(demo_client):
    c = demo_client
    assert c.post("/v1/dev/demo/reset", headers=H("buyer", "b1", "r0")).status_code == 403  # RBAC
    r = c.post("/v1/dev/demo/reset", headers=H("admin", "a1", "r1"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["synthetic"] is True and body["seeded"]["makers"] == 4 and body["seeded"]["mandates"] == 4
    # Same key replays; a second reset with a new key wipes and re-seeds (no duplicate makers).
    assert c.post("/v1/dev/demo/reset", headers=H("admin", "a1", "r1")).json()["idempotent_replay"]
    assert c.post("/v1/dev/demo/reset", headers=H("admin", "a1", "r2")).status_code == 200
    assert len(c.get("/v1/makers", headers=H("coordinator", "c1")).json()["items"]) == 4

    # Order matters: quote before request_300 is a problem, not a crash.
    r = c.post("/v1/dev/demo/step/quote", headers=H("coordinator", "c1", "s0"))
    assert r.status_code == 409 and r.json()["code"] == "demo_step_failed"
    assert c.post("/v1/dev/demo/step/nope", headers=H("coordinator", "c1", "s00")).status_code == 404

    results = {}
    for i, name in enumerate(["request_300", "fifth_maker_signs", "quote", "buyer_accept", "maker_approvals",
                              "withdrawal", "replan", "quality", "settle", "passport"]):
        r = c.post(f"/v1/dev/demo/step/{name}", headers=H("coordinator", "c1", f"s{i}"))
        assert r.status_code == 200, (name, r.text)
        out = r.json()
        assert out["step"] == name and out["ok"] is True and out["order_id"]
        results[name] = out["result"]
    assert results["request_300"]["guard"]["decision"] != "APPROVED"  # 240 of 300 signed: refused
    assert results["quote"]["guard"]["decision"] == "APPROVED" and results["quote"]["quote"]["maker_count"] == 5
    assert results["maker_approvals"]["state"] == "APPROVED"
    assert results["withdrawal"]["work_started"] is False
    assert results["replan"]["proposed"] and results["quality"]["lots_passed"] >= 5
    assert results["settle"]["state"] == "SETTLED"
    pid = results["passport"]["passport_id"]
    oid = out["order_id"]
    # Replaying a step's key returns the stored reply instead of re-running it.
    assert c.post("/v1/dev/demo/step/settle", headers=H("coordinator", "c1", "s8")).json()["idempotent_replay"]
    # The story is visible through the new read routes too (G4, G6, G7).
    assert c.get(f"/v1/orders/{oid}/passport", headers=H("buyer", "buyer1")).json()["passport_id"] == pid
    names = c.get(f"/v1/orders/{oid}/makers", headers=H("buyer", "buyer1")).json()
    assert {"first_name": "Artisan", "initials": "A1", "village": "Channapatna"} in names
    earn = c.get("/v1/makers/maker1/earnings", headers=H("maker", "maker1")).json()
    assert earn["paid_paise"] > 0 and earn["pending_paise"] == 0


def test_demo_step_requires_idempotency_key(demo_client):
    r = demo_client.post("/v1/dev/demo/step/request_300", headers=H("admin", "a1"))
    assert r.status_code == 400 and r.headers["content-type"] == "application/problem+json"


@pytest.mark.parametrize("over", [{"env": "prod"}, {"env": "staging"}, {"dev_header_auth": False}])
def test_dev_routes_do_not_exist_outside_dev_with_dev_auth(over):
    c = client(World(), storage_provider="memory", **over)
    for method, path in [("POST", "/v1/dev/demo/reset"), ("POST", "/v1/dev/demo/step/quote"),
                         ("GET", "/v1/dev/otp-outbox?phone=%2B919000000001")]:
        r = c.request(method, path, headers=H("admin", "a1", "k"))
        assert r.status_code == 404, (over, path, r.status_code)
    assert not any(p.startswith("/v1/dev") for p in c.app.openapi()["paths"])


def test_otp_outbox_lets_dev_sign_in():
    w = World()
    w.svc.register_maker(COORD, "maker1", "Kamala Bai", "channapatna", consents={"mandate": True, "phone": True},
                         phone="+919000000001", idem_key="r1")
    c = client(w)
    assert c.get("/v1/dev/otp-outbox", params={"phone": "+919000000001"}).status_code == 404  # nothing sent yet
    ch = c.post("/v1/auth/otp", json={"login": "+919000000001"}).json()
    r = c.get("/v1/dev/otp-outbox", params={"phone": "+919000000001"})
    assert r.status_code == 200
    out = r.json()
    assert out["synthetic"] and len(out["code"]) == 6 and "+919000000001" not in out["phone_masked"]
    tok = c.post("/v1/auth/token", json={"challenge_id": ch["challenge_id"], "code": out["code"],
                                         "login": "+919000000001"})
    assert tok.status_code == 200 and tok.json()["access_token"]


# ---------------------------------------------------------------- G4 earnings
def test_earnings_pending_then_paid_and_rbac():
    w = World()
    w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    c = client(w)
    e = c.get("/v1/makers/maker1/earnings", headers=H("maker", "maker1")).json()
    assert e["paid_paise"] == 0 and e["pending_paise"] > 0 and e["currency"] == "INR"
    assert e["orders"][0]["order_id"] == oid and isinstance(e["pending_paise"], int)
    assert c.get("/v1/makers/maker1/earnings", headers=H("maker", "maker2")).status_code == 403
    assert c.get("/v1/makers/maker1/earnings", headers=H("buyer", "buyer1")).status_code == 403
    assert c.get("/v1/makers/maker1/earnings", headers=H("coordinator", "c1")).status_code == 200
    with pytest.raises(Exception, match="own cluster"):
        w.svc.maker_earnings(Actor(Role.COORDINATOR, "c2", "ilkal"), "maker1")
    assert c.get("/v1/makers/nobody/earnings", headers=H("coordinator", "c1")).status_code == 404

    w.svc.start_production(COORD, oid, idem_key="sp")
    w.finish(oid)
    w.svc.start_qc(COORD, oid, idem_key="qc")
    for i in range(1, 6):
        w.svc.qc_result(COORD, oid, f"maker{i}", "PASS", idem_key=f"p{i}")
    w.svc.settle(COORD, oid, idem_key="settle")
    payouts = w.svc.order_detail(COORD, oid)
    e2 = c.get("/v1/makers/maker1/earnings", headers=H("maker", "maker1")).json()
    assert e2["pending_paise"] == 0 and e2["paid_paise"] == e["pending_paise"]
    assert e2["orders"] == [{"order_id": oid, "design_class": payouts["design_class"], "state": "SETTLED",
                             "qty": e["orders"][0]["qty"], "paid_paise": e2["paid_paise"], "pending_paise": 0}]


# ---------------------------------------------------------------- G5 contact
def test_contact_returns_cluster_helpline_or_404():
    w = World()
    w.add_maker("maker1")
    c = client(w, cluster_helplines={"channapatna": {"name": "Coordinator desk", "phone": "+919000000500"}})
    r = c.get("/v1/makers/maker1/contact", headers=H("maker", "maker1"))
    assert r.status_code == 200
    assert r.json() == {"name": "Coordinator desk", "phone_masked": "+91*****500", "tel": "tel:+919000000500",
                        "cluster": "channapatna"}
    assert c.get("/v1/makers/maker1/contact", headers=H("maker", "maker2")).status_code == 403
    r = client(w).get("/v1/makers/maker1/contact", headers=H("maker", "maker1"))
    assert r.status_code == 404 and r.headers["content-type"] == "application/problem+json"


# ---------------------------------------------------------------- G6 passport link
def test_order_passport_link_read_only_twin():
    w = World()
    w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    w.svc.start_production(COORD, oid, idem_key="sp")
    c = client(w)
    r = c.get(f"/v1/orders/{oid}/passport", headers=H("buyer", "buyer1"))
    assert r.status_code == 404 and r.json()["code"] == "not_found"
    pid = c.post(f"/v1/orders/{oid}/passport", headers=H("coordinator", "c1")).json()["passport_id"]
    r = c.get(f"/v1/orders/{oid}/passport", headers=H("buyer", "buyer1"))
    assert r.json() == {"passport_id": pid, "url": f"http://localhost:8000/p/{pid}"}
    assert c.get(f"/v1/orders/{oid}/passport", headers=H("coordinator", "c1")).status_code == 200
    assert c.get(f"/v1/orders/{oid}/passport", headers=H("buyer", "intruder")).status_code == 404
    assert c.get(f"/v1/orders/{oid}/passport", headers=H("maker", "maker1")).status_code == 403


# ---------------------------------------------------------------- G7 buyer-safe makers + village column
def test_order_makers_only_consented_first_names():
    w = World()
    for i in range(1, 6):
        w.svc.register_maker(COORD, f"maker{i}", f"Kamala{i} Devi Bai", "channapatna",
                             consents={"mandate": True, "phone": True, "story_public": i != 2},
                             phone=f"+9190000000{i:02d}", village="Channapatna" if i != 3 else None,
                             idem_key=f"r{i}")
        w.sign(f"maker{i}")
    oid = w.order()
    w.quoted_and_approved(oid)
    c = client(w)
    r = c.get(f"/v1/orders/{oid}/makers", headers=H("buyer", "buyer1"))
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 4  # maker2 did not consent to story_public
    assert {"first_name": "Kamala1", "initials": "KD", "village": "Channapatna"} in items
    assert {"first_name": "Kamala3", "initials": "KD"} in items  # no village recorded: no key
    text = json.dumps(items)
    assert "maker" not in text and "+91" not in text and "paise" not in text and "Kamala2" not in text
    assert c.get(f"/v1/orders/{oid}/makers", headers=H("buyer", "intruder")).status_code == 404


def test_village_is_additive_existing_shapes_unchanged():
    """Makers without a village get byte-identical JSON from the existing routes."""
    w = World()
    c = client(w)
    body = {"maker_id": "m1", "display_name": "Asha", "cluster": "channapatna",
            "consents": {"mandate": True}}
    r1 = c.post("/v1/makers", json=body, headers=H("coordinator", "c1", "k1")).json()
    assert set(r1) == {"maker_id", "consents"}
    exp = c.get("/v1/makers/m1/export", headers=H("maker", "m1")).json()
    assert set(exp["profile"]) == {"display_name", "phone", "cluster", "language", "history"}
    r = c.post("/v1/makers", json={**body, "maker_id": "m2", "village": "Channapatna"},
               headers=H("coordinator", "c1", "k2"))
    assert r.json() == {**r1, "maker_id": "m2"}  # response JSON identical with or without a village
    exp = c.get("/v1/makers/m2/export", headers=H("maker", "m2")).json()
    assert exp["profile"]["village"] == "Channapatna"  # DPDP export includes what we hold
    c.post("/v1/makers/m2/erase", headers=H("maker", "m2", "e"))
    from db.models import MakerRecord

    with w.svc.tx() as s:
        assert s.get(MakerRecord, "m2").village is None  # erased with the rest of her profile


# ---------------------------------------------------------------- G8 WebSocket fallback
def _later(fn, delay=0.4):
    def run():
        time.sleep(delay)
        fn()

    threading.Thread(target=run).start()


def test_ws_order_carries_same_event_json_as_sse():
    w = World()
    w.makers(5)
    oid = w.order()
    c = client(w)
    _later(lambda: w.svc.quote(COORD, oid, 300 * 20_000 * 11 // 10 + 300_00, idem_key="q"))
    with c.websocket_connect(f"/v1/ws/orders/{oid}?x_role=buyer&x_actor_id=buyer1") as ws:
        ev = ws.receive_json()
    assert set(ev) == {"order_id", "type", "state", "version"}
    assert ev["order_id"] == oid and ev["type"] == "QUOTED"


def test_ws_board_with_access_token_and_auth_failures():
    w = World()
    seed_catalog(w.svc)  # the coordinator is scoped to channapatna; orders must map to it to be streamed
    w.makers(5)
    c = client(w)
    w.svc.create_staff_user(None, "coordinator", "coord@example.org", cluster="channapatna")
    ch = w.svc.request_otp("coord@example.org")
    code = w.svc.sms.last_to("coord@example.org").split()[2].rstrip(".")
    token = w.svc.verify_otp(ch["challenge_id"], code, "coord@example.org")["access_token"]
    _later(lambda: w.order())
    with c.websocket_connect(f"/v1/ws/board?access_token={token}") as ws:
        assert ws.receive_json()["type"] == "ORDER_REQUESTED"
    oid = w.order()
    for url, code_ in [("/v1/ws/board", 4401), ("/v1/ws/board?access_token=bad", 4401),
                       ("/v1/ws/board?x_role=buyer&x_actor_id=buyer1", 4403),
                       (f"/v1/ws/orders/{oid}?x_role=buyer&x_actor_id=intruder", 4404)]:
        with pytest.raises(WebSocketDisconnect) as exc, c.websocket_connect(url):
            pass
        assert exc.value.code == code_, url
    # Dev identity is not accepted on a deployment without dev sign-in.
    with pytest.raises(WebSocketDisconnect) as exc, \
            client(w, dev_header_auth=False).websocket_connect("/v1/ws/board?x_role=coordinator&x_actor_id=c"):
        pass
    assert exc.value.code == 4401


# ---------------------------------------------------------------- G9 CORS
def test_cors_preflight_allows_idempotency_and_request_id():
    c = client(World())
    r = c.options("/v1/orders", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
                                         "Access-Control-Request-Headers": "idempotency-key,x-request-id"})
    assert r.status_code == 200
    allowed = r.headers["access-control-allow-headers"].lower()
    assert "idempotency-key" in allowed and "x-request-id" in allowed and "authorization" in allowed
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
    r = c.get("/v1/meta", headers={"Origin": "http://localhost:5173", "X-Request-Id": "req42"})
    exposed = r.headers["access-control-expose-headers"].lower()
    assert "x-request-id" in exposed and "etag" in exposed and "x-trace-id" in exposed
    assert r.headers["X-Request-Id"] == "req42" == r.headers["X-Trace-Id"]
    r = c.options("/v1/orders", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in r.headers


def test_cors_preflight_allows_dev_role_headers_only_with_dev_header_auth():
    """The Android app calls the API cross-origin (no dev proxy), so dev header auth must pass CORS."""
    pre = {"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
           "Access-Control-Request-Headers": "x-role,x-actor-id,idempotency-key"}
    r = client(World(), dev_header_auth=True).options("/v1/orders", headers=pre)
    assert r.status_code == 200
    allowed = r.headers["access-control-allow-headers"].lower()
    assert "x-role" in allowed and "x-actor-id" in allowed
    r = client(World(), dev_header_auth=False).options("/v1/orders", headers=pre)
    assert r.status_code == 400  # dev identity headers stay off the CORS allow-list in prod


def test_dev_cors_defaults_include_loopback_ports(monkeypatch, tmp_path):
    from common.config import load_settings

    monkeypatch.setenv("SANGAMA_ENV_FILE", str(tmp_path / "none.env"))
    monkeypatch.delenv("SANGAMA_CORS_ORIGINS", raising=False)
    monkeypatch.setenv("SANGAMA_ENV", "dev")
    origins = load_settings().cors_origins
    for o in ("http://localhost:5173", "http://127.0.0.1:5173", "http://127.0.0.1:4175", "http://localhost:4175"):
        assert o in origins
    monkeypatch.setenv("SANGAMA_CORS_ORIGINS", "https://app.example")
    assert load_settings().cors_origins == ("https://app.example",)


# ---------------------------------------------------------------- G10 / G11 / G12 public
def _public_world() -> World:
    w = World()
    seed_catalog(w.svc)
    for i in range(1, 8):
        w.svc.register_maker(COORD, f"maker{i}", f"Maker {i}", "channapatna", consents={"mandate": True},
                             village="Channapatna" if i <= 5 else "Honganur", idem_key=f"r{i}")
        w.sign(f"maker{i}")
    return w


def test_public_clusters_k_anonymous_villages_no_auth():
    w = _public_world()
    c = client(w)
    r = c.get("/v1/public/clusters")
    assert r.status_code == 200
    by = {x["id"]: x for x in r.json()}
    ch = by["channapatna"]
    assert ch["district"] == "Ramanagara" and isinstance(ch["lat"], float) and ch["active_mandates"] == 7
    assert ch["villages"] == [{"name": "Channapatna", "lat": 12.65, "lon": 77.21, "active_mandates": 5}]
    assert by["ilkal"]["villages"] == [] and by["ilkal"]["active_mandates"] is None  # < k makers: suppressed
    text = r.text
    assert "Honganur" not in text and "maker" not in text.lower()  # 2 makers: rolled up, never named


def test_public_capacity_live_aggregate_and_rate_limit():
    w = _public_world()
    c = client(w)
    cap = c.get("/v1/public/capacity").json()
    assert cap["firm_qty"] == 7 * 60 and cap["sourcing_qty"] == 0 and cap["open_orders"] == 0
    assert cap["synthetic"] is True and cap["as_of"] and cap["cluster"] == "channapatna"
    w.order(qty=100)
    cap = c.get("/v1/public/capacity").json()
    assert cap["open_orders"] == 1 and cap["sourcing_qty"] == 100
    limited = client(w, rate_limit_per_min=10)
    codes = [limited.get("/v1/public/capacity").status_code for _ in range(15)]
    assert 429 in codes


def test_public_capacity_not_synthetic_in_prod_settings():
    w = _public_world()
    c = client(w, env="prod", dev_header_auth=False, storage_provider="memory")
    assert c.get("/v1/public/capacity").json()["synthetic"] is False


def test_public_stream_pushes_snapshot_on_change():
    w = _public_world()
    c = client(w)
    _later(lambda: w.order(qty=50), delay=0.5)
    with c.stream("GET", "/v1/stream/public?max_events=2&recheck_s=0.1") as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        text = "".join(r.iter_text())
    snaps = [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]
    assert len(snaps) == 2 and snaps[0]["open_orders"] == 0 and snaps[1]["open_orders"] == 1
    assert "event: capacity" in text


# ---------------------------------------------------------------- BUG-009: demo steps tolerate UI progress
def _steps(c, names, tag):
    out = {}
    for n in names:
        r = c.post(f"/v1/dev/demo/step/{n}", headers=H("coordinator", "c1", f"{tag}-{n}"))
        assert r.status_code == 200, (n, r.text)
        out[n] = r.json()
    return out


_TO_ACCEPT = ["request_300", "fifth_maker_signs", "quote", "buyer_accept"]


def _fresh_demo(c, tag):
    assert c.post("/v1/dev/demo/reset", headers=H("admin", "a1", f"{tag}-reset")).status_code == 200
    return _steps(c, _TO_ACCEPT, tag)


def test_maker_approvals_tolerates_line_already_approved_in_app(demo_client):
    c = demo_client
    s = _fresh_demo(c, "b9")
    oid = s["request_300"]["order_id"]
    mid = c.get("/v1/order-mandates", headers=H("maker", "maker1")).json()["items"][0]["id"]
    rb = c.post(f"/v1/order-mandates/{mid}/read-back", json={"lang": "en"}, headers=H("maker", "maker1", "b9-rb")).json()
    code = "".join(rb["text"].rstrip(".").split()[-4:])
    r = c.post(f"/v1/order-mandates/{mid}/sign", json={"code": code}, headers=H("maker", "maker1", "b9-m1"))
    assert r.status_code == 200, r.text
    out = _steps(c, ["maker_approvals"], "b9")["maker_approvals"]
    assert out["ok"] is True and out["result"]["state"] == "APPROVED"
    via = {a["maker_id"]: a["via"] for a in out["result"]["approvals"]}
    assert via["maker1"] == "app (already approved)" and via["maker2"] == "app" and via["maker5"] == "ivr"
    assert c.get(f"/v1/orders/{oid}", headers=H("buyer", "buyer1")).json()["state"] == "APPROVED"


def test_maker_approvals_when_everything_already_approved(demo_client):
    c = demo_client
    _fresh_demo(c, "b9b")
    _steps(c, ["maker_approvals"], "b9b")
    out = c.post("/v1/dev/demo/step/maker_approvals", headers=H("coordinator", "c1", "b9b-again"))
    assert out.status_code == 200, out.text
    assert out.json()["result"]["state"] == "APPROVED"
    assert all("already approved" in a["via"] for a in out.json()["result"]["approvals"])


def test_later_steps_tolerate_ui_progress(demo_client):
    c = demo_client
    s = _fresh_demo(c, "b9c")
    oid = s["request_300"]["order_id"]
    _steps(c, ["maker_approvals"], "b9c")
    # Coordinator already started production and a maker already withdrew in the UI.
    assert c.post(f"/v1/orders/{oid}/start-production", headers=H("coordinator", "c1", "ui-sp")).status_code == 200
    w = _steps(c, ["withdrawal"], "b9c")["withdrawal"]
    leaver = w["result"]["maker_id"]
    again = c.post("/v1/dev/demo/step/withdrawal", headers=H("coordinator", "c1", "b9c-w2"))
    assert again.status_code == 200, again.text
    assert again.json()["result"]["maker_id"] == leaver
    _steps(c, ["replan"], "b9c")
    r = c.post("/v1/dev/demo/step/replan", headers=H("coordinator", "c1", "b9c-r2"))
    assert r.status_code == 200, r.text
    _steps(c, ["quality", "settle"], "b9c")
    r = c.post("/v1/dev/demo/step/settle", headers=H("coordinator", "c1", "b9c-s2"))
    assert r.status_code == 200, r.text
    assert r.json()["result"]["state"] == "SETTLED"
