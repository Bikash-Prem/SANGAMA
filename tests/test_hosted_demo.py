"""Hosted demo mode (SANGAMA_ENV=demo): in-memory data, real sign-in, nothing dev-only exposed."""

from __future__ import annotations

import base64
import json

import httpx
import pytest

from adapters.sms import Msg91Sms, TwilioSms
from api.auth import Role
from common.config import ConfigError, Settings
from tests.helpers import World, client

SECRETS = dict(signing_key=b"s" * 32, field_key=b"f" * 32, pii_pepper=b"p" * 16, jwt_secret=b"j" * 32)
DEMO = dict(env="demo", database_url="sqlite://", sms_provider="twilio", cors_origins=("https://x.onrender.com",),
            **SECRETS)


# ------------------------------------------------------------------ settings
def test_demo_settings_validate_with_in_memory_db():
    s = Settings(**DEMO).validate()
    assert s.is_hosted and not s.is_prod and s.synthetic_data


@pytest.mark.parametrize("bad", [dict(dev_header_auth=True), dict(dev_clock=True), dict(sms_provider="mock"),  # mock SMS needs demo sign-ins
                                 dict(cors_origins=("*",)), dict(jwt_secret=b""),
                                 dict(database_url="sqlite:///file.db")])
def test_demo_refuses_unsafe_settings(bad):
    with pytest.raises(ConfigError):
        Settings(**{**DEMO, **bad}).validate()


@pytest.mark.parametrize("url", ["postgresql://u:p@db.internal:5432/sangama",
                                 "postgres://u:p@db.internal/sangama",
                                 "postgresql+psycopg://u:p@db.internal/sangama"])
def test_demo_accepts_a_postgres_database(url):
    Settings(**{**DEMO, "database_url": url}).validate()


def test_seed_runs_only_on_an_empty_database():
    from scripts.serve_demo import seed_if_empty

    w = World()
    assert seed_if_empty(w.svc, makers=3) is True
    assert seed_if_empty(w.svc, makers=3) is False  # a restart must not duplicate makers or mandates


def test_prod_rules_unchanged():
    with pytest.raises(ConfigError):
        Settings(env="prod", database_url="sqlite://", **SECRETS).validate()


def test_demo_hides_docs_dev_routes_and_dev_headers(monkeypatch):
    monkeypatch.delenv("SANGAMA_METRICS_TOKEN", raising=False)
    for k, v in {"TWILIO_ACCOUNT_SID": "AC1", "TWILIO_AUTH_TOKEN": "t", "TWILIO_SMS_FROM": "+15550001111"}.items():
        monkeypatch.setenv(k, v)
    c = client(World(), env="demo", dev_header_auth=False, sms_provider="twilio", storage_provider="memory")
    assert c.get("/openapi.json").status_code == 404
    assert c.get("/metrics").status_code == 404
    assert c.post("/v1/dev/demo/reset", headers={"Idempotency-Key": "k"}).status_code == 404
    assert c.get("/v1/orders", headers={"X-Role": "admin", "X-Actor-Id": "a"}).status_code == 401
    assert c.get("/v1/meta").json()["synthetic_data"] is True


# ------------------------------------------------------------------ SMS adapters
def _capture():
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        if "twilio" in str(req.url):
            return httpx.Response(201, json={"sid": "SM123"})
        return httpx.Response(200, json={"type": "success", "message": "req-1"})

    return seen, httpx.Client(transport=httpx.MockTransport(handler))


def test_twilio_sms_posts_form_with_basic_auth_and_is_idempotent():
    seen, http = _capture()
    sms = TwilioSms("AC1", "tok", "+15550001111", client=http)
    ref = sms.send("+919900001111", "SANGAMA code 123456.", idempotency_key="otp_1")
    assert ref == "SM123" and sms.send("+919900001111", "again", idempotency_key="otp_1") == "SM123"
    assert len(seen) == 1
    r = seen[0]
    assert str(r.url) == "https://api.twilio.com/2010-04-01/Accounts/AC1/Messages.json"
    assert r.headers["authorization"] == "Basic " + base64.b64encode(b"AC1:tok").decode()
    body = dict(x.split("=", 1) for x in r.content.decode().split("&"))
    assert body["To"] == "%2B919900001111" and body["From"] == "%2B15550001111"


def test_msg91_sends_the_code_through_a_template():
    seen, http = _capture()
    sms = Msg91Sms("authkey", "tmpl-1", client=http)
    sms.send("+919900001111", "SANGAMA code 654321. Valid 5 minutes.", idempotency_key="otp_2")
    r = seen[0]
    assert str(r.url) == "https://control.msg91.com/api/v5/flow" and r.headers["authkey"] == "authkey"
    payload = json.loads(r.content)
    assert payload["template_id"] == "tmpl-1"
    assert payload["recipients"] == [{"mobiles": "919900001111", "otp": "654321"}]


# ------------------------------------------------------------------ sign-in
def _sign_in(w: World, login: str) -> dict:
    ch = w.svc.request_otp(login)
    code = w.svc.sms.last_to(login).split()[2].rstrip(".")
    return w.svc.verify_otp(ch["challenge_id"], code, login)


def test_unknown_phone_becomes_a_buyer_only_when_enabled():
    from services.identity import AuthError

    w = World()
    with pytest.raises(AuthError):
        _sign_in(w, "+919811112222")
    w.svc.buyer_phone_signup = True
    tok = _sign_in(w, "+919811113333")
    a = w.svc.actor_from_token(tok["access_token"])
    assert a.role is Role.BUYER


def test_registered_maker_phone_still_signs_in_as_that_maker():
    w = World()
    w.svc.buyer_phone_signup = True
    w.svc.register_maker(__import__("tests.helpers", fromlist=["COORD"]).COORD, "maker7", "Maker Seven",
                         "channapatna", phone="+919822223333", consents={"mandate": True, "phone": True}, idem_key="r7")
    a = w.svc.actor_from_token(_sign_in(w, "+919822223333")["access_token"])
    assert a.role is Role.MAKER and a.actor_id == "maker7"


def test_bootstrap_staff_from_env_is_idempotent():
    from scripts.serve_demo import bootstrap_staff

    w = World()
    spec = "admin:+919800000001,coordinator:+919800000002@channapatna"
    assert bootstrap_staff(w.svc, spec) == 2
    assert bootstrap_staff(w.svc, spec) == 0  # already there
    a = w.svc.actor_from_token(_sign_in(w, "+919800000002")["access_token"])
    assert a.role is Role.COORDINATOR and a.cluster == "channapatna"


def test_derive_keys_makes_32_byte_keys_from_random_strings():
    from common.config import _secret
    from scripts.serve_demo import derive_keys

    env = {"SANGAMA_FIELD_KEY": "x" * 44, "SANGAMA_JWT_SECRET": "b64:" + "A" * 43, "SANGAMA_SIGNING_KEY": ""}
    derive_keys(env)
    import os

    os.environ["_T_FK"] = env["SANGAMA_FIELD_KEY"]
    try:
        assert len(_secret("_T_FK", None)) == 32
    finally:
        del os.environ["_T_FK"]
    assert env["SANGAMA_JWT_SECRET"] == "b64:" + "A" * 43 and env["SANGAMA_SIGNING_KEY"] == ""


def test_demo_server_boots_with_real_settings(monkeypatch):
    from fastapi.testclient import TestClient

    from scripts.serve_demo import build

    for k, v in {"SANGAMA_ENV": "demo", "DATABASE_URL": "sqlite://", "SANGAMA_SMS": "twilio",
                 "TWILIO_ACCOUNT_SID": "AC1", "TWILIO_AUTH_TOKEN": "t", "TWILIO_SMS_FROM": "+15550001111",
                 "SANGAMA_FIELD_KEY": "f" * 40, "SANGAMA_SIGNING_KEY": "s" * 40, "SANGAMA_PII_PEPPER": "p" * 40,
                 "SANGAMA_JWT_SECRET": "j" * 40, "SANGAMA_CORS_ORIGINS": "https://sangama.onrender.com",
                 "SANGAMA_BUYER_PHONE_SIGNUP": "1", "SANGAMA_ENV_FILE": "nonexistent.env",
                 "SANGAMA_BOOTSTRAP_STAFF": "admin:+919800000001"}.items():
        monkeypatch.setenv(k, v)
    c = TestClient(build(makers=5))
    meta = c.get("/v1/meta").json()
    assert meta["env"] == "demo" and meta["dev_sign_in"] is False
    # five synthetic makers (60 each) plus the demo listing's signed 240, less the 180 pieces that the seeded
    # DEMO order agreement (three makers x 60) has already promised
    assert c.get("/v1/public/capacity").json()["firm_qty"] == 5 * 60 + 240 - 180
    assert c.get("/docs").status_code == 404


def test_sms_deployments_refuse_email_logins_and_say_so(monkeypatch):
    from services.errors import Invalid

    for k, v in {"TWILIO_ACCOUNT_SID": "AC1", "TWILIO_AUTH_TOKEN": "t", "TWILIO_SMS_FROM": "+15550001111"}.items():
        monkeypatch.setenv(k, v)
    w = World()
    w.svc.sms = TwilioSms("AC1", "t", "+15550001111")
    with pytest.raises(Invalid):
        w.svc.request_otp("buyer@example.org")
    c = client(w)
    assert c.get("/v1/meta").json()["sign_in"] == ["phone"]
    assert client(World()).get("/v1/meta").json()["sign_in"] == ["phone", "email"]


def test_sms_provider_failure_is_a_503_and_does_not_lock_the_number_out():
    from adapters.http import AdapterError

    class DownSms:
        delivers_email = False
        calls = 0

        def send(self, to, text, idempotency_key):
            DownSms.calls += 1
            raise AdapterError("twilio-sms: HTTP 401: bad credentials")

    w = World()
    w.svc.sms = DownSms()
    c = client(w)
    for _ in range(5):  # more than the resend limit: failed sends must not count against the user
        r = c.post("/v1/auth/otp", json={"login": "+919812300001"})
        assert r.status_code == 503, r.text
        body = r.json()
        assert body["code"] == "sms_unavailable"
        assert "twilio" not in r.text.lower() and "credential" not in r.text.lower()  # no provider internals
    assert DownSms.calls == 5


def test_public_url_and_cors_default_to_the_render_url_but_never_override():
    from scripts.serve_demo import origin_from_platform

    env = {"RENDER_EXTERNAL_URL": "https://sangama-demo.onrender.com/"}
    origin_from_platform(env)
    assert env["SANGAMA_PUBLIC_URL"] == "https://sangama-demo.onrender.com"
    assert env["SANGAMA_CORS_ORIGINS"] == "https://sangama-demo.onrender.com"

    env = {"RENDER_EXTERNAL_URL": "https://x.onrender.com", "SANGAMA_PUBLIC_URL": "https://shop.example",
           "SANGAMA_CORS_ORIGINS": "https://shop.example"}
    origin_from_platform(env)
    assert env["SANGAMA_PUBLIC_URL"] == "https://shop.example"
    assert env["SANGAMA_CORS_ORIGINS"] == "https://shop.example"

    env = {}
    origin_from_platform(env)
    assert env == {}


# ------------------------------------------------------------------ demo sign-in without paid SMS
MOCK_DEMO = {**DEMO, "sms_provider": "mock", "demo_logins": (("+919800000001", "482910"),)}


def _demo_world(**logins) -> World:
    from adapters.sms import MockSms

    w = World()
    w.svc.sms = MockSms()
    w.svc.sms.delivers_email = False
    w.svc.demo_logins = logins or {"+919800000001": "482910"}
    w.svc.buyer_phone_signup = True
    return w


def test_demo_with_mock_sms_validates_only_with_explicit_demo_logins():
    s = Settings(**MOCK_DEMO).validate()
    assert s.sms_provider == "mock" and s.demo_logins
    with pytest.raises(ConfigError):
        Settings(**{**MOCK_DEMO, "demo_logins": ()}).validate()  # nobody could ever sign in


@pytest.mark.parametrize("env", ["prod", "staging", "dev", "test"])
def test_demo_logins_are_refused_outside_the_demo(env):
    base = dict(env=env, database_url="postgresql+psycopg://u:p@h/db", demo_logins=(("+919800000001", "482910"),),
                **SECRETS)
    with pytest.raises(ConfigError, match="DEMO_LOGINS"):
        Settings(**base).validate()


@pytest.mark.parametrize("code", ["12345", "1234567", "abcdef", "000000", "123456", "654321"])
def test_demo_login_codes_must_be_six_non_trivial_digits(code):
    with pytest.raises(ConfigError):
        Settings(**{**MOCK_DEMO, "demo_logins": (("+919800000001", code),)}).validate()


def test_demo_logins_env_parsing(monkeypatch):
    from common.config import _demo_logins

    monkeypatch.setenv("SANGAMA_DEMO_LOGINS", "9800000001:482910, +919800000002:105937")
    assert _demo_logins() == (("+919800000001", "482910"), ("+919800000002", "105937"))
    monkeypatch.setenv("SANGAMA_DEMO_LOGINS", "no-code")
    with pytest.raises(ConfigError):
        _demo_logins()


def test_demo_server_boots_with_mock_sms_and_no_twilio_credentials(monkeypatch):
    from fastapi.testclient import TestClient

    from scripts.serve_demo import build

    for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_SMS_FROM", "SANGAMA_MAIL"):
        monkeypatch.delenv(k, raising=False)
    for k, v in {"SANGAMA_ENV": "demo", "DATABASE_URL": "sqlite://", "SANGAMA_SMS": "mock",
                 "SANGAMA_DEMO_LOGINS": "+919800000001:482910",
                 "SANGAMA_FIELD_KEY": "f" * 40, "SANGAMA_SIGNING_KEY": "s" * 40, "SANGAMA_PII_PEPPER": "p" * 40,
                 "SANGAMA_JWT_SECRET": "j" * 40, "SANGAMA_CORS_ORIGINS": "https://sangama.onrender.com",
                 "SANGAMA_BUYER_PHONE_SIGNUP": "1", "SANGAMA_ENV_FILE": "nonexistent.env",
                 "SANGAMA_BOOTSTRAP_STAFF": "admin:+919800000001"}.items():
        monkeypatch.setenv(k, v)
    c = TestClient(build(makers=3))
    assert c.get("/v1/meta").json()["sign_in"] == ["phone"]
    # the code is configured, so the full HTTP flow signs the bootstrap admin in; the code is never in a response
    r = c.post("/v1/auth/otp", json={"login": "+919800000001"})
    assert r.status_code == 200 and "482910" not in r.text
    v = c.post("/v1/auth/token", json={"challenge_id": r.json()["challenge_id"], "code": "482910",
                                            "login": "+919800000001"})
    assert v.status_code == 200 and v.json()["role"] == "admin"
    assert "482910" not in v.text
    assert c.get("/v1/dev/otp-outbox", params={"phone": "+919800000001"}).status_code == 404  # outbox not public


def test_configured_demo_phone_signs_in_without_any_sms_and_code_is_one_time():
    from services.identity import AuthError

    w = _demo_world()
    ch = w.svc.request_otp("+919800000001")
    assert w.svc.sms.outbox == []  # nothing texted, nothing recorded
    assert w.svc.verify_otp(ch["challenge_id"], "482910", "+919800000001")["role"] == "buyer"
    with pytest.raises(AuthError):  # used
        w.svc.verify_otp(ch["challenge_id"], "482910", "+919800000001")


def test_unlisted_phone_gets_a_random_unreadable_code_not_the_demo_code():
    from services.identity import AuthError

    w = _demo_world()
    ch = w.svc.request_otp("+919811110000")
    with pytest.raises(AuthError):
        w.svc.verify_otp(ch["challenge_id"], "482910", "+919811110000")  # another phone's demo code does not work
    ch2 = w.svc.request_otp("+919811110000")
    with pytest.raises(AuthError):
        w.svc.verify_otp(ch2["challenge_id"], "482910", "+919811110000")


def test_demo_code_is_bound_to_its_own_phone_and_challenge():
    from services.identity import AuthError

    w = _demo_world(**{"+919800000001": "482910", "+919800000002": "105937"})
    ch = w.svc.request_otp("+919800000001")
    with pytest.raises(AuthError):
        w.svc.verify_otp(ch["challenge_id"], "105937", "+919800000001")  # the other demo user's code
    with pytest.raises(AuthError):
        w.svc.verify_otp(ch["challenge_id"], "482910", "+919800000002")  # right code, wrong login


def test_demo_code_expires_and_attempts_are_limited():
    from services.identity import OTP_MAX_ATTEMPTS, AuthError

    w = _demo_world()
    ch = w.svc.request_otp("+919800000001")
    w.clock.advance(minutes=6)
    with pytest.raises(AuthError):
        w.svc.verify_otp(ch["challenge_id"], "482910", "+919800000001")
    ch = w.svc.request_otp("+919800000001")
    for _ in range(OTP_MAX_ATTEMPTS):
        with pytest.raises(AuthError):
            w.svc.verify_otp(ch["challenge_id"], "000001", "+919800000001")
    with pytest.raises(AuthError, match="too many"):  # locked even for the right code
        w.svc.verify_otp(ch["challenge_id"], "482910", "+919800000001")


def test_demo_code_requests_are_rate_limited():
    from services.errors import Conflict
    from services.identity import OTP_RESEND_LIMIT

    w = _demo_world()
    for _ in range(OTP_RESEND_LIMIT):
        w.svc.request_otp("+919800000001")
    with pytest.raises(Conflict):
        w.svc.request_otp("+919800000001")


def test_demo_login_gives_the_role_of_the_account_never_more():
    from scripts.serve_demo import bootstrap_staff

    w = _demo_world()
    bootstrap_staff(w.svc, "admin:+919800000009")  # staff phone that is NOT a demo login
    # a demo phone that is not staff is just a buyer
    a = w.svc.actor_from_token(w.svc.verify_otp(w.svc.request_otp("+919800000001")["challenge_id"], "482910",
                                                "+919800000001")["access_token"])
    assert a.role is Role.BUYER
    # the admin phone cannot be entered with a demo code that belongs to another phone
    from services.identity import AuthError
    ch = w.svc.request_otp("+919800000009")
    with pytest.raises(AuthError):
        w.svc.verify_otp(ch["challenge_id"], "482910", "+919800000009")



# ------------------------------------------------------------------ email sign-in codes (free SMTP)
def test_demo_with_mock_sms_validates_with_email_codes():
    Settings(**{**DEMO, "sms_provider": "mock", "mail_provider": "smtp"}).validate()


def test_email_demo_refuses_phones_except_demo_logins(monkeypatch):
    from fastapi.testclient import TestClient

    from scripts.serve_demo import build

    for k, v in {"SANGAMA_ENV": "demo", "DATABASE_URL": "sqlite://", "SANGAMA_SMS": "mock", "SANGAMA_MAIL": "smtp",
                 "SMTP_HOST": "smtp.example.org", "SMTP_PORT": "587", "SMTP_USER": "u", "SMTP_PASSWORD": "p",
                 "SMTP_FROM": "SANGAMA <u@example.org>", "SANGAMA_DEMO_LOGINS": "+919800000001:482910",
                 "SANGAMA_FIELD_KEY": "f" * 40, "SANGAMA_SIGNING_KEY": "s" * 40, "SANGAMA_PII_PEPPER": "p" * 40,
                 "SANGAMA_JWT_SECRET": "j" * 40, "SANGAMA_CORS_ORIGINS": "https://sangama.onrender.com",
                 "SANGAMA_ENV_FILE": "nonexistent.env"}.items():
        monkeypatch.setenv(k, v)
    c = TestClient(build(makers=2))
    assert c.get("/v1/meta").json()["sign_in"] == ["email"]
    r = c.post("/v1/auth/otp", json={"login": "+919811111111"}, headers={"Idempotency-Key": "k1"})
    assert r.status_code == 422 and "email address" in r.text  # a mock SMS would reach nobody
    r = c.post("/v1/auth/otp", json={"login": "+919800000001"}, headers={"Idempotency-Key": "k2"})
    assert r.status_code == 200  # the explicit demo phone keeps its fixed code


def test_old_synthetic_design_names_are_renamed_once():
    from db.seed import ADMIN, seed_catalog
    from scripts.serve_demo import rename_old_designs

    w = World()
    seed_catalog(w.svc)
    w.svc.upsert_design(ADMIN, "ilkal-saree-v1", "ilkal", "ilkal", "Ilkal saree (synthetic)",
                        {"length_m": 5.5, "border": "tope teni"})
    assert rename_old_designs(w.svc) == 1
    assert rename_old_designs(w.svc) == 0
    names = {d["design_class"]: d["name"] for d in w.svc.catalog(ADMIN)["designs"]}
    assert names["ilkal-saree-v1"] == "Ilkal saree" and names["channapatna-rattle-v1"] == "Lacquered rattle"


def test_bootstrap_maker_number_signs_in_as_a_seeded_maker():
    from scripts.serve_demo import bootstrap_staff, seed_if_empty

    w = World()
    seed_if_empty(w.svc, makers=2)  # seeded without phones, like the hosted demo
    spec = "maker:+919800000077@channapatna"
    assert bootstrap_staff(w.svc, spec) == 1
    assert bootstrap_staff(w.svc, spec) == 0  # a restart links nothing new
    a = w.svc.actor_from_token(_sign_in(w, "+919800000077")["access_token"])
    assert a.role is Role.MAKER and a.actor_id == "maker1"
