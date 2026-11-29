"""Auth (OTP, JWT, rotating refresh with reuse detection, OIDC), headers, rate limits, webhooks, SSE."""

import json
import threading
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from api.ratelimit import MemoryRateLimiter
from api.webhooks import sign
from services import OidcVerifier
from services.identity import AuthError
from tests.helpers import COORD, PRICE_300, World, client


@pytest.fixture
def w():
    return World()


def _maker_with_phone(w, mid="maker1", phone="9845012345"):
    w.svc.register_maker(COORD, mid, "Lakshmi", "channapatna", consents={"mandate": True, "phone": True},
                         phone=phone, idem_key=f"reg-{mid}")


def _otp(w, login):
    from common.crypto import normalise_phone

    ch = w.svc.request_otp(login)
    dest = normalise_phone(login) if "@" not in login else login.strip().lower()
    code = w.svc.sms.last_to(dest).split("code ")[1][:6]
    return ch["challenge_id"], code


def test_maker_phone_otp_login_and_scoped_token(w):
    _maker_with_phone(w)
    cid, code = _otp(w, "98450 12345")
    tok = w.svc.verify_otp(cid, code, "+91 98450 12345")
    a = w.svc.actor_from_token(tok["access_token"])
    assert a.role.value == "maker" and a.actor_id == "maker1" and a.cluster == "channapatna"


def test_unknown_phone_cannot_login(w):
    cid, code = _otp(w, "9000000000")
    with pytest.raises(AuthError):
        w.svc.verify_otp(cid, code, "9000000000")


def test_wrong_code_counts_attempts_and_locks(w):
    _maker_with_phone(w)
    cid, code = _otp(w, "9845012345")
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        with pytest.raises(AuthError):
            w.svc.verify_otp(cid, wrong, "9845012345")
    with pytest.raises(AuthError, match="too many"):
        w.svc.verify_otp(cid, code, "9845012345")


def test_otp_single_use_and_expiry(w):
    _maker_with_phone(w)
    cid, code = _otp(w, "9845012345")
    w.svc.verify_otp(cid, code, "9845012345")
    with pytest.raises(AuthError):
        w.svc.verify_otp(cid, code, "9845012345")
    cid2, code2 = _otp(w, "9845012345")
    w.clock.advance(minutes=6)
    with pytest.raises(AuthError):
        w.svc.verify_otp(cid2, code2, "9845012345")


def test_otp_request_does_not_reveal_unknown_accounts(w):
    _maker_with_phone(w)
    a = w.svc.request_otp("9845012345")
    b = w.svc.request_otp("9000000001")
    assert set(a) == set(b) and a["channel"] == b["channel"] == "phone"


def test_buyer_email_self_signup(w):
    cid, code = _otp(w, "Buyer@Example.com")
    tok = w.svc.verify_otp(cid, code, "buyer@example.com")
    assert w.svc.actor_from_token(tok["access_token"]).role.value == "buyer"


def test_refresh_rotation_and_reuse_detection(w):
    cid, code = _otp(w, "b@example.com")
    t1 = w.svc.verify_otp(cid, code, "b@example.com")
    t2 = w.svc.refresh(t1["refresh_token"])
    assert t2["refresh_token"] != t1["refresh_token"]
    with pytest.raises(AuthError, match="reuse"):
        w.svc.refresh(t1["refresh_token"])  # stolen old token replayed
    with pytest.raises(AuthError):
        w.svc.refresh(t2["refresh_token"])  # whole family revoked


def test_expired_and_forged_access_tokens_refused(w):
    cid, code = _otp(w, "b@example.com")
    tok = w.svc.verify_otp(cid, code, "b@example.com")
    claims = {"sub": "x", "role": "admin", "iat": 1, "exp": 2**31, "iss": "sangama"}
    with pytest.raises(AuthError):
        w.svc.actor_from_token(jwt.encode(claims, "wrong" * 8, algorithm="HS256"))
    with pytest.raises(AuthError):
        w.svc.actor_from_token(jwt.encode(claims, None, algorithm="none"))
    with pytest.raises(AuthError):
        w.svc.actor_from_token(jwt.encode({**claims, "exp": 10}, w.svc.jwt_secret, algorithm="HS256"))
    assert w.svc.actor_from_token(tok["access_token"])


def test_staff_and_deactivation(w):
    from tests.helpers import ADMIN

    u = w.svc.create_staff_user(ADMIN, "coordinator", "lead@cluster.example", cluster="channapatna")
    cid, code = _otp(w, "lead@cluster.example")
    tok = w.svc.verify_otp(cid, code, "lead@cluster.example")
    assert w.svc.actor_from_token(tok["access_token"]).cluster == "channapatna"
    w.svc.deactivate_user(ADMIN, u["user_id"])
    with pytest.raises(AuthError):
        w.svc.refresh(tok["refresh_token"])


def test_oidc_buyer_sso_with_local_jwks(w):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class FakeJwks:
        def get_signing_key_from_jwt(self, token):
            return type("K", (), {"key": key.public_key()})()

    v = OidcVerifier("https://idp.example", "sangama-web", jwk_client=FakeJwks())
    now = int(time.time())
    base = {"iss": "https://idp.example", "sub": "u1", "iat": now, "exp": now + 60, "email_verified": True}
    good = jwt.encode({**base, "aud": "sangama-web", "email": "buyer@corp.example"}, key, algorithm="RS256")
    assert w.svc.actor_from_token(w.svc.oidc_login(good, v)["access_token"]).role.value == "buyer"
    bad_aud = jwt.encode({**base, "aud": "other", "email": "x@corp.example"}, key, algorithm="RS256")
    with pytest.raises(AuthError):
        w.svc.oidc_login(bad_aud, v)
    unverified = jwt.encode({**base, "aud": "sangama-web", "email": "y@corp.example", "email_verified": False},
                            key, algorithm="RS256")
    with pytest.raises(AuthError):
        w.svc.oidc_login(unverified, v)


def test_bearer_flow_over_http_and_cookie_refresh_needs_csrf(w):
    _maker_with_phone(w)
    c = client(w, dev_header_auth=False)
    ch = c.post("/v1/auth/otp", json={"login": "9845012345"}).json()
    code = w.svc.sms.last_to("+919845012345").split("code ")[1][:6]
    r = c.post("/v1/auth/token", json={"challenge_id": ch["challenge_id"], "code": code, "login": "9845012345"})
    tok = r.json()["access_token"]
    assert c.get("/v1/auth/me", headers={"Authorization": f"Bearer {tok}"}).json()["actor_id"] == "maker1"
    assert c.get("/v1/auth/me", headers={"X-Role": "admin", "X-Actor-Id": "x"}).status_code == 401
    assert c.post("/v1/auth/refresh").status_code == 403  # cookie present, CSRF header missing
    csrf = c.cookies.get("sangama_csrf")
    assert c.post("/v1/auth/refresh", headers={"X-CSRF-Token": csrf}).status_code == 200


def test_security_headers_and_cors(w):
    c = client(w)
    r = c.get("/healthz")
    for h in ("Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy"):
        assert h in r.headers
    r = c.options("/v1/orders", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in {k.lower() for k in r.headers}
    r = c.options("/v1/orders", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_brotli_compression(w):
    c = client(w)
    r = c.get("/openapi.json", headers={"Accept-Encoding": "br"})
    assert r.headers.get("content-encoding") == "br"


def test_rate_limit_token_bucket():
    t = [0.0]
    rl = MemoryRateLimiter(per_minute=60, burst=3, clock=lambda: t[0])
    assert [rl.allow("k")[0] for _ in range(4)] == [True, True, True, False]
    t[0] += 1.0
    assert rl.allow("k")[0]


def test_rate_limit_http_429(w):
    c = client(w, rate_limit_per_min=10)
    responses = [c.get("/v1/catalog", headers={"X-Role": "buyer", "X-Actor-Id": "b"}) for _ in range(30)]
    limited = [r for r in responses if r.status_code == 429]
    assert limited and "Retry-After" in limited[0].headers


def test_redis_rate_limiter_with_fakeredis():
    import fakeredis

    from api.ratelimit import RedisRateLimiter

    rl = RedisRateLimiter(fakeredis.FakeRedis(), per_minute=60, burst=2)
    assert [rl.allow("x")[0] for _ in range(3)] == [True, True, False]


def _hook(c, source, payload, secret, event_id="evt-1", ts=None):
    body = json.dumps(payload).encode()
    ts = ts or int(time.time())
    return c.post(f"/v1/webhooks/{source}", content=body, headers={
        "Content-Type": "application/json", "X-Sangama-Timestamp": str(ts),
        "X-Sangama-Signature": sign(secret, ts, body), "X-Sangama-Event-Id": event_id})


def test_webhook_signature_replay_and_window(w):
    w.makers(1)
    oid = w.order(qty=10)
    c = client(w)
    p = {"order_id": oid, "ref": "pay_1", "status": "AUTHORISED", "amount_paise": 100}
    assert _hook(c, "payments", p, b"wh-pay").json()["recorded"]
    assert _hook(c, "payments", p, b"wh-pay").json()["duplicate"]  # replay of the same event id
    assert _hook(c, "payments", p, b"wrong", event_id="e2").status_code == 401
    assert _hook(c, "payments", p, b"wh-pay", event_id="e3", ts=int(time.time()) - 3600).status_code == 401
    assert w.event_types(oid).count("PAYMENT_STATUS") == 1


def test_sse_stream_delivers_order_events(w):
    w.makers(5)
    c = client(w)
    oid = w.order()

    def later():
        time.sleep(0.4)
        w.svc.quote(COORD, oid, PRICE_300, idem_key="q")

    threading.Thread(target=later).start()
    with c.stream("GET", f"/v1/stream/orders/{oid}?max_events=1",
                  headers={"X-Role": "buyer", "X-Actor-Id": "buyer1"}) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        text = "".join(r.iter_text())
    assert '"type": "QUOTED"' in text and oid in text


def test_sse_buyer_cannot_stream_others_order(w):
    c = client(w)
    oid = w.order(qty=10)
    r = c.get(f"/v1/stream/orders/{oid}?max_events=1", headers={"X-Role": "buyer", "X-Actor-Id": "intruder"})
    assert r.status_code == 404


def test_prod_settings_refuse_dev_flags():
    from common.config import ConfigError, Settings

    common = dict(signing_key=b"k", field_key=b"k" * 32, pii_pepper=b"p", jwt_secret=b"j" * 32)
    with pytest.raises(ConfigError):
        Settings(env="prod", database_url="postgresql://x", dev_header_auth=True, **common).validate()
    with pytest.raises(ConfigError):
        Settings(env="prod", database_url="sqlite://", **common).validate()
    with pytest.raises(ConfigError):
        Settings(env="prod", database_url="", **common).validate()
