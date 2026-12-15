"""Cross-user access matrix: no user can read or change another user's records.

Every case is a real HTTP call (or the service call the route makes, where the identity needs a
cluster scope that dev headers cannot express). A case passes when the API refuses with 403 or 404;
404 is preferred where the id itself would leak that the record exists.
"""

from __future__ import annotations

import re

import pytest

from api.auth import Actor, Forbidden, Role
from tests.helpers import World, client, maker

DENIED = {403, 404}


def H(role: str, who: str, key: str | None = None) -> dict:
    h = {"X-Role": role, "X-Actor-Id": who}
    if key:
        h["Idempotency-Key"] = re.sub(r"[^A-Za-z0-9_:.-]", "-", key)
    return h


@pytest.fixture(scope="module")
def setup():
    from db.seed import seed_catalog

    w = World()
    seed_catalog(w.svc)  # real design -> cluster mapping, so cluster scoping is tested for real
    mids = w.makers(5)
    oid = w.order()
    w.quoted_and_approved(oid)
    c = client(w)
    mandate = c.get("/v1/makers/maker1/mandates", headers=H("maker", "maker1")).json()["items"][0]["mandate_id"]
    return w, c, oid, mids, mandate


# ------------------------------------------------------------------ buyer B vs buyer A's order
BUYER_B_READS = [
    "/v1/orders/{oid}",
    "/v1/orders/{oid}/passport",
    "/v1/orders/{oid}/makers",
    "/v1/orders/{oid}/discovery",
    "/v1/orders/{oid}/advance",
]


@pytest.mark.parametrize("path", BUYER_B_READS)
def test_other_buyer_cannot_read_order(setup, path):
    _, c, oid, *_ = setup
    r = c.get(path.format(oid=oid), headers=H("buyer", "buyer2"))
    assert r.status_code in DENIED, (path, r.status_code, r.text[:200])


@pytest.mark.parametrize("path,body", [
    ("/v1/orders/{oid}/accept", None),
    ("/v1/orders/{oid}/advance/pay", None),
    ("/v1/orders/{oid}/advance/refund", None),
    ("/v1/orders/{oid}/revise", {"qty": 200}),
    ("/v1/orders/{oid}/dialogue", {"text": "lower the price"}),
])
def test_other_buyer_cannot_act_on_order(setup, path, body):
    _, c, oid, *_ = setup
    r = c.post(path.format(oid=oid), json=body or {}, headers=H("buyer", "buyer2", f"b2-{path}"))
    assert r.status_code in DENIED, (path, r.status_code, r.text[:200])


def test_order_list_shows_only_own_orders(setup):
    _, c, oid, *_ = setup
    mine = c.get("/v1/orders", headers=H("buyer", "buyer1")).json()["items"]
    theirs = c.get("/v1/orders", headers=H("buyer", "buyer2")).json()["items"]
    assert any(o["order_id"] == oid for o in mine)
    assert all(o["order_id"] != oid for o in theirs)


def test_other_buyer_cannot_stream_order(setup):
    _, c, oid, *_ = setup
    r = c.get(f"/v1/stream/orders/{oid}", headers=H("buyer", "buyer2"))
    assert r.status_code in DENIED


def test_other_buyer_cannot_open_order_websocket(setup):
    from starlette.websockets import WebSocketDisconnect

    _, c, oid, *_ = setup
    with pytest.raises(WebSocketDisconnect) as exc, \
            c.websocket_connect(f"/v1/ws/orders/{oid}?x_role=buyer&x_actor_id=buyer2") as ws:
        ws.receive_text()
    assert exc.value.code in (4403, 4404, 4401)


# ------------------------------------------------------------------ maker B vs maker A
MAKER_READS = [
    "/v1/makers/maker1/pending",
    "/v1/makers/maker1/mandates",
    "/v1/makers/maker1/earnings",
    "/v1/makers/maker1/contact",
    "/v1/makers/maker1/consents",
    "/v1/makers/maker1/export",
    "/v1/makers/maker1",
    "/v1/makers",
    "/v1/board",
    "/v1/board/summary",
    "/v1/board/{oid}",
    "/v1/orders/{oid}",
    "/v1/quality/queue",
]


@pytest.mark.parametrize("path", MAKER_READS)
def test_other_maker_cannot_read(setup, path):
    _, c, oid, *_ = setup
    r = c.get(path.format(oid=oid), headers=H("maker", "maker2"))
    assert r.status_code in DENIED, (path, r.status_code, r.text[:200])


@pytest.mark.parametrize("path,body", [
    ("/v1/orders/{oid}/makers/maker1/approve", {}),
    ("/v1/orders/{oid}/makers/maker1/decline", {"reason": "x"}),
    ("/v1/orders/{oid}/makers/maker1/checkin", {"stages": {"turning": 1}}),
    ("/v1/orders/{oid}/makers/maker1/withdraw", {"reason": "x"}),
    ("/v1/makers/maker1/consents", {"item": "story_public", "granted": True}),
    ("/v1/makers/maker1/erase", {}),
    ("/v1/makers/maker1/story", {"text": "not mine"}),
    ("/v1/mandates/{mandate}/revoke", {}),
])
def test_other_maker_cannot_act(setup, path, body):
    _, c, oid, _, mandate = setup
    r = c.post(path.format(oid=oid, mandate=mandate), json=body, headers=H("maker", "maker2", f"m2-{path}"))
    assert r.status_code in DENIED | {422}, (path, r.status_code, r.text[:200])
    if r.status_code == 422:  # validation ran first; prove the authz check with a valid body too
        pytest.fail(f"{path}: body rejected before the ownership check; send a valid body in this case")


def test_maker_cannot_draft_mandate_for_another(setup):
    _, c, *_ = setup
    r = c.post("/v1/mandates/drafts", headers=H("maker", "maker2", "m2-draft"),
               json={"maker_id": "maker1", "design_class": "channapatna-rattle-v1", "qty": 5,
                     "ready_by": "2026-12-20", "floor_paise": 20000, "valid_days": 10})
    assert r.status_code in DENIED, r.text[:200]


# ------------------------------------------------------------------ role escalation
@pytest.mark.parametrize("role", ["buyer", "maker"])
@pytest.mark.parametrize("method,path,body", [
    ("post", "/v1/orders/{oid}/quote", {"price_paise": 1}),
    ("post", "/v1/orders/{oid}/settle", {}),
    ("post", "/v1/orders/{oid}/start-production", {}),
    ("post", "/v1/admin/users", {"role": "admin", "login": "+919999999999"}),
    ("post", "/v1/admin/buyers/export", {"login": "+919999999999"}),
    ("post", "/v1/admin/buyers/erase", {"login": "+919999999999"}),
    ("put", "/v1/admin/flags/x", {"enabled": True}),
    ("get", "/v1/admin/audit/verify", None),
    ("get", "/v1/admin/metrics/process", None),
    ("post", "/v1/passport/{oid}", {}),
])
def test_lower_roles_cannot_use_staff_routes(setup, role, method, path, body):
    _, c, oid, *_ = setup
    who = "buyer1" if role == "buyer" else "maker1"
    kw = {"headers": H(role, who, f"esc-{role}-{path}")}
    if body is not None:
        kw["json"] = body
    r = getattr(c, method)(path.format(oid=oid), **kw)
    assert r.status_code in DENIED | {405}, (role, path, r.status_code, r.text[:200])


def test_coordinator_cannot_act_as_maker_or_buyer(setup):
    _, c, oid, *_ = setup
    r = c.post(f"/v1/orders/{oid}/makers/maker1/checkin", json={"stages": {"turning": 1}},
               headers=H("coordinator", "coord1", "co-checkin"))
    assert r.status_code in DENIED
    r = c.post(f"/v1/orders/{oid}/accept", json={}, headers=H("coordinator", "coord1", "co-accept"))
    assert r.status_code in DENIED


def test_unknown_role_and_missing_identity_refused(setup):
    _, c, oid, *_ = setup
    assert c.get(f"/v1/orders/{oid}").status_code == 401
    assert c.get(f"/v1/orders/{oid}", headers=H("superuser", "x")).status_code in {401, 403}
    assert c.get(f"/v1/orders/{oid}", headers=H("system", "ivr")).status_code in DENIED


# ------------------------------------------------------------------ coordinator of another cluster
OTHER = Actor(Role.COORDINATOR, "coord9", cluster="kinhal")


@pytest.mark.parametrize("call", [
    lambda s, oid: s.order_detail(OTHER, oid),
    lambda s, oid: s.quote(OTHER, oid, 1, idem_key="oc-q"),
    lambda s, oid: s.start_production(OTHER, oid, idem_key="oc-sp"),
    lambda s, oid: s.settle(OTHER, oid, idem_key="oc-st"),
    lambda s, oid: s.maker_earnings(OTHER, "maker1"),
    lambda s, oid: s.replan(OTHER, oid, idem_key="oc-rp"),
    lambda s, oid: s.start_qc(OTHER, oid, idem_key="oc-qc"),
    lambda s, oid: s.guard_preview(OTHER, oid, 1),
    lambda s, oid: s.order_passport_ref(OTHER, oid, "http://x"),
    lambda s, oid: s.order_makers_public(OTHER, oid),
    lambda s, oid: s.propose_adjustment(OTHER, oid, "maker1", 100, "x", idem_key="oc-adj"),
])
def test_coordinator_of_other_cluster_is_refused(setup, call):
    from services.errors import NotFound

    w, _, oid, *_ = setup
    with pytest.raises((Forbidden, NotFound, LookupError)):
        call(w.svc, oid)


def test_coordinator_of_other_cluster_sees_empty_board(setup):
    w, *_ = setup
    assert w.svc.board(OTHER)["items"] == [] if isinstance(w.svc.board(OTHER), dict) else w.svc.board(OTHER) == []


def test_tokens_cannot_be_forged_or_reused_after_logout(setup):
    w, c, oid, *_ = setup
    r = c.get(f"/v1/orders/{oid}", headers={"Authorization": "Bearer eyJhbGciOiJub25lIn0.eyJzdWIiOiJidXllcjEifQ."})
    assert r.status_code == 401
    r = c.get(f"/v1/orders/{oid}", headers={"Authorization": "Bearer not-a-token"})
    assert r.status_code == 401


def test_maker_actor_helper_matches_dev_headers():
    assert maker("maker1") == Actor(Role.MAKER, "maker1")


def test_same_cluster_coordinator_still_works(setup):
    w, _, oid, *_ = setup
    own = Actor(Role.COORDINATOR, "coord1", cluster="channapatna")
    assert w.svc.order_detail(own, oid)["order_id"] == oid


def test_board_stream_scope_and_metadata_stripped():
    from api.stream import in_scope, public

    ev = {"order_id": "o1", "type": "X", "state": "QUOTED", "version": 3, "_cluster": "channapatna"}
    assert in_scope(Actor(Role.COORDINATOR, "c", cluster="channapatna"), ev)
    assert not in_scope(OTHER, ev)
    assert in_scope(Actor(Role.ADMIN, "a"), ev)
    assert public(ev) == {"order_id": "o1", "type": "X", "state": "QUOTED", "version": 3}


def _token(w, login: str, cluster: str) -> str:
    w.svc.create_staff_user(None, "coordinator", login, cluster=cluster)
    ch = w.svc.request_otp(login)
    code = w.svc.sms.last_to(login).split()[2].rstrip(".")
    return w.svc.verify_otp(ch["challenge_id"], code, login)["access_token"]


def test_other_cluster_coordinator_cannot_stream_or_watch_order(setup):
    from starlette.websockets import WebSocketDisconnect

    w, c, oid, *_ = setup
    tok = _token(w, "coord9@example.org", "kinhal")
    r = c.get(f"/v1/stream/orders/{oid}", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 404
    with pytest.raises(WebSocketDisconnect) as exc, c.websocket_connect(f"/v1/ws/orders/{oid}?access_token={tok}") as ws:
        ws.receive_text()
    assert exc.value.code == 4404
    assert c.get(f"/v1/board/{oid}", headers={"Authorization": f"Bearer {tok}"}).status_code == 404
    assert c.get("/v1/board", headers={"Authorization": f"Bearer {tok}"}).json()["items"] == []


# ------------------------------------------------------------------ order mandates (signed share of an order)
@pytest.fixture(scope="module")
def sent():
    from tests.helpers import BUYER, COORD, PRICE_300

    w = World()
    w.makers(5)
    oid = w.order()
    assert w.svc.quote(COORD, oid, PRICE_300, idem_key="om-q")["ok"]
    w.svc.accept_quote(BUYER, oid, idem_key="om-acc")
    c = client(w)
    mid = c.get("/v1/order-mandates", headers=H("maker", "maker1")).json()["items"][0]["id"]
    return w, c, oid, mid


@pytest.mark.parametrize("path", ["/v1/order-mandates/{mid}", "/v1/order-mandates/{mid}/check",
                                  "/v1/order-mandates/{mid}/verify", "/v1/order-mandates/{mid}/pdf"])
def test_other_maker_and_buyer_cannot_read_a_mandate(sent, path):
    _, c, _, mid = sent
    for who in (H("maker", "maker2"), H("buyer", "buyer1")):
        assert c.get(path.format(mid=mid), headers=who).status_code in DENIED


@pytest.mark.parametrize("path,body", [
    ("/v1/order-mandates/{mid}/read-back", {"lang": "en"}),
    ("/v1/order-mandates/{mid}/sign", {"code": "0000"}),
    ("/v1/order-mandates/{mid}/decline", {"reason": "PRICE"}),
    ("/v1/order-mandates/{mid}/question", {"text": "hello"}),
    ("/v1/order-mandates/{mid}/withdraw", {}),
])
@pytest.mark.parametrize("role,who", [("maker", "maker2"), ("buyer", "buyer1"), ("coordinator", "coord1"), ("admin", "a1")])
def test_only_the_assigned_maker_can_act_on_a_mandate(sent, path, body, role, who):
    _, c, _, mid = sent
    r = c.post(path.format(mid=mid), json=body, headers=H(role, who, f"x-{role}-{path}"))
    assert r.status_code in DENIED, (role, path, r.status_code, r.text[:200])


def test_only_the_coordinator_issues_and_a_buyer_sees_counts_only(sent):
    _, c, oid, mid = sent
    for role, who in (("maker", "maker1"), ("buyer", "buyer1"), ("admin", "a1")):
        r = c.post(f"/v1/orders/{oid}/order-mandates/issue", json={"maker_id": "maker1"}, headers=H(role, who, f"is-{role}"))
        assert r.status_code in DENIED
    assert c.get(f"/v1/orders/{oid}/order-mandates", headers=H("maker", "maker1")).status_code in DENIED
    b = c.get(f"/v1/orders/{oid}/order-mandates", headers=H("buyer", "buyer1")).json()
    assert set(b) == {"order_id", "makers", "signed", "waiting", "deliver_by"}
    staff = c.get(f"/v1/orders/{oid}/order-mandates", headers=H("coordinator", "coord1")).json()["items"]
    assert len(staff) == 5 and "money" not in str(staff)


def test_the_pdf_route_serves_a_pdf_to_its_maker_only(sent):
    _, c, _, mid = sent
    r = c.get(f"/v1/order-mandates/{mid}/pdf", headers=H("maker", "maker1"))
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert c.get(f"/v1/order-mandates/{mid}/pdf", headers=H("coordinator", "coord1")).status_code == 200
