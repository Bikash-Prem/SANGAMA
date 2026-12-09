"""Step 3: task runtime (retry, timeout, DLQ), outbox relay, fallbacks, circuit breakers,
and HTTP contract tests for every real adapter (respx; no network, no keys)."""

import base64
import hashlib
import hmac
import json
import time

import httpx
import pytest
import respx
from sqlalchemy import select

from adapters.payments_razorpay import LivePaymentsRefused, RazorpayPayments
from adapters.speech import BhashiniSpeech, MockSpeech
from adapters.storage import GcsStorage, LocalStorage, MemoryStorage
from adapters.telephony import ExotelTelephony, MockTelephony, TwilioTelephony
from adapters.whatsapp import MetaWhatsApp, MockWhatsApp
from common.resilience import CircuitBreaker, CircuitOpen, RetryableError, backoff_delays, breaker, resilient
from db.models import DeadLetter, OutboxRecord
from tests.helpers import World
from workers.outbox import MemoryBus, relay
from workers.queue import InProcessQueue
from workers.runtime import PermanentError, TaskSpec, execute
from workers.tasks import Context, build_tasks

NOSLEEP = lambda s: None  # noqa: E731


@pytest.fixture(autouse=True)
def _reset_breakers():
    from common import resilience

    resilience._breakers.clear()
    yield
    resilience._breakers.clear()


# ---------------------------------------------------------------- runtime
def test_retry_then_success():
    n = {"i": 0}

    def flaky(_):
        n["i"] += 1
        if n["i"] < 3:
            raise ConnectionError("blip")
        return "ok"

    out = execute(TaskSpec("t", flaky, attempts=5), {}, sleep=NOSLEEP)
    assert out.ok and out.attempts == 3 and out.result == "ok"


def test_exhausted_retries_go_to_dead_letter():
    w = World()
    out = execute(TaskSpec("boom", lambda _: 1 / 0, attempts=3), {"x": 1}, w.svc.sm, sleep=NOSLEEP)
    assert not out.ok and out.dead_lettered
    with w.svc.sm() as s:
        dl = s.execute(select(DeadLetter)).scalar_one()
    assert dl.task == "boom" and dl.attempts == 3 and "ZeroDivisionError" in dl.error and dl.payload == {"x": 1}


def test_permanent_error_not_retried():
    calls = []

    def bad(_):
        calls.append(1)
        raise PermanentError("bad input")

    out = execute(TaskSpec("p", bad, attempts=5), {}, sleep=NOSLEEP)
    assert not out.ok and len(calls) == 1 and out.error.startswith("permanent")


def test_timeout_is_enforced():
    out = execute(TaskSpec("slow", lambda _: time.sleep(2), attempts=1, timeout_s=0.2), {}, sleep=NOSLEEP)
    assert not out.ok and "timeout" in out.error


def test_backoff_has_full_jitter_and_cap():
    import random

    d = backoff_delays(8, base_s=1, cap_s=5, rng=random.Random(1))
    assert len(d) == 7 and all(0 <= x <= 5 for x in d)


def test_in_process_queue_runs_async():
    done = []
    q = InProcessQueue({"t": TaskSpec("t", lambda p: done.append(p["n"]))})
    for i in range(5):
        q.enqueue("t", {"n": i})
    q.drain()
    assert sorted(done) == [0, 1, 2, 3, 4]


# ---------------------------------------------------------------- outbox
def test_outbox_relay_publishes_in_order_once():
    w = World()
    w.makers(2)
    bus = MemoryBus()
    r1 = relay(w.svc.sm, bus)
    assert r1["published"] > 0 and r1["lag"] == 0
    seqs = [m["seq"] for _, m in bus.messages]
    assert seqs == sorted(seqs)
    assert relay(w.svc.sm, bus)["published"] == 0  # nothing twice


def test_outbox_failure_keeps_row_and_retries():
    w = World()
    w.makers(1)

    class Flaky(MemoryBus):
        fail = True

        def publish(self, topic, message):
            if self.fail:
                raise ConnectionError("bus down")
            super().publish(topic, message)

    bus = Flaky()
    r = relay(w.svc.sm, bus)
    assert r["published"] == 0 and r["failed"] == 1 and r["lag"] > 0
    with w.svc.sm() as s:
        first = s.execute(select(OutboxRecord).order_by(OutboxRecord.id)).scalars().first()
    assert first.attempts == 1 and "bus down" in first.last_error
    bus.fail = False
    assert relay(w.svc.sm, bus)["lag"] == 0


# ---------------------------------------------------------------- tasks & fallbacks
def _ctx(w):
    from adapters.registry import Adapters
    from adapters.sms import MockSms

    ad = Adapters(payments=None, sms=MockSms(), telephony=MockTelephony(), whatsapp=MockWhatsApp(),
                  speech=MockSpeech(), storage=MemoryStorage())
    return ad, build_tasks(Context(w.svc, ad, MemoryBus()))


def test_notify_falls_back_to_sms_when_whatsapp_unreachable():
    w = World()
    ad, tasks = _ctx(w)
    ad.whatsapp.unreachable.add("+919845012345")
    out = execute(tasks["notify_maker"], {"to": "+919845012345", "text": "Order ready", "key": "n1"}, sleep=NOSLEEP)
    assert out.ok and out.result["channel"] == "sms" and ad.sms.outbox[-1][0] == "+919845012345"


def test_callback_retries_transient_failure_and_is_idempotent():
    w = World()
    ad, tasks = _ctx(w)
    ad.telephony.fail_next = 2
    out = execute(tasks["place_callback"], {"to": "+919845012345", "call_ref": "mc-1"}, sleep=NOSLEEP)
    assert out.ok and out.attempts == 3
    again = execute(tasks["place_callback"], {"to": "+919845012345", "call_ref": "mc-1"}, sleep=NOSLEEP)
    assert again.result == out.result and len(ad.telephony.calls) == 1


def test_due_jobs_task():
    w = World()
    _, tasks = _ctx(w)
    out = execute(tasks["due_jobs"], {}, sleep=NOSLEEP)
    assert out.ok and out.result["lapsed"] == []


# ---------------------------------------------------------------- circuit breaker
def test_circuit_opens_then_half_opens():
    t = [0.0]
    cb = CircuitBreaker("x", failure_threshold=3, reset_after_s=10, clock=lambda: t[0])
    for _ in range(3):
        cb.failure()
    assert cb.state == "open"
    with pytest.raises(CircuitOpen):
        cb.before()
    t[0] = 11
    assert cb.state == "half_open"
    cb.success()
    assert cb.state == "closed"


def test_resilient_fails_fast_when_open():
    calls = []

    def down():
        calls.append(1)
        raise RetryableError("503")

    for _ in range(3):
        with pytest.raises(RetryableError):
            resilient(down, name="svc-down", attempts=2, sleep=NOSLEEP)
    assert breaker("svc-down").state == "open"
    n = len(calls)
    with pytest.raises(CircuitOpen):
        resilient(down, name="svc-down", sleep=NOSLEEP)
    assert len(calls) == n  # no call made while open


# ---------------------------------------------------------------- contract tests (respx)
@respx.mock
def test_exotel_contract():
    route = respx.post("https://api.exotel.com/v1/Accounts/SID/Calls/connect.json").mock(
        return_value=httpx.Response(200, json={"Call": {"Sid": "exo-123"}}))
    t = ExotelTelephony("SID", "KEY", "TOKEN", "08012345678", "https://api.example/v1/voice/exotel", "pass-secret")
    assert t.place_call("+919845012345", "mandate", "idem-1") == "exo-123"
    req = route.calls.last.request
    assert req.headers["authorization"].startswith("Basic ")
    body = dict(x.split("=") for x in req.content.decode().split("&"))
    assert body["From"] == "%2B919845012345" and body["CustomField"] == "idem-1"
    assert t.verify_inbound("", {"token": "pass-secret"}, {}) and not t.verify_inbound("", {"token": "TOKEN"}, {})


@respx.mock
def test_twilio_contract_and_signature():
    route = respx.post("https://api.twilio.com/2010-04-01/Accounts/AC1/Calls.json").mock(
        return_value=httpx.Response(201, json={"sid": "CA9"}))
    t = TwilioTelephony("AC1", "tok", "+15550001111", "https://api.example/v1/voice/twilio")
    assert t.place_call("+919845012345", "mandate", "idem-2") == "CA9"
    assert route.calls.last.request.headers["I-Twilio-Idempotency-Token"] == "idem-2"
    url, params = "https://api.example/v1/voice/twilio", {"Digits": "1", "CallSid": "CA9"}
    sig = base64.b64encode(hmac.new(b"tok", (url + "CallSidCA9Digits1").encode(), hashlib.sha1).digest()).decode()
    assert t.verify_inbound(url, params, {"x-twilio-signature": sig})
    assert not t.verify_inbound(url, {**params, "Digits": "2"}, {"x-twilio-signature": sig})


@respx.mock
def test_retry_on_5xx_then_success_and_no_retry_on_4xx():
    from adapters.http import AdapterError

    route = respx.post("https://api.twilio.com/2010-04-01/Accounts/AC1/Calls.json").mock(
        side_effect=[httpx.Response(503), httpx.Response(201, json={"sid": "CA1"})])
    t = TwilioTelephony("AC1", "tok", "+1", "https://x")
    import adapters.http as ah

    orig = ah.resilient
    ah.resilient = lambda fn, **kw: orig(fn, **{**kw, "sleep": NOSLEEP})
    try:
        assert t.place_call("+91", "m", "k") == "CA1" and route.call_count == 2
        respx.post("https://api.twilio.com/2010-04-01/Accounts/AC2/Calls.json").mock(return_value=httpx.Response(400))
        with pytest.raises(AdapterError):
            TwilioTelephony("AC2", "tok", "+1", "https://x").place_call("+91", "m", "k2")
    finally:
        ah.resilient = orig


@respx.mock
def test_meta_whatsapp_contract_and_signature():
    route = respx.post("https://graph.facebook.com/v20.0/PHONE/messages").mock(
        return_value=httpx.Response(200, json={"messages": [{"id": "wamid.1"}]}))
    wa = MetaWhatsApp("tok", "PHONE", "app-secret")
    assert wa.send_template("+919845012345", "order_update", "kn", ["ORD1", "60"], "k") == "wamid.1"
    sent = json.loads(route.calls.last.request.content)
    assert sent["to"] == "919845012345" and sent["template"]["language"]["code"] == "kn"
    body = b'{"entry":[]}'
    sig = "sha256=" + hmac.new(b"app-secret", body, hashlib.sha256).hexdigest()
    assert wa.verify_inbound(body, {"x-hub-signature-256": sig}) and not wa.verify_inbound(body, {})


@respx.mock
def test_bhashini_pipeline_contract():
    respx.post(BhashiniSpeech.CONFIG_URL).mock(return_value=httpx.Response(200, json={
        "pipelineInferenceAPIEndPoint": {"callbackUrl": "https://infer.example/compute",
                                         "inferenceApiKey": {"value": "inf-key"}},
        "pipelineResponseConfig": [{"config": [{"serviceId": "ai4bharat/kn-asr"}]}]}))
    compute = respx.post("https://infer.example/compute").mock(return_value=httpx.Response(200, json={
        "pipelineResponse": [{"output": [{"source": "ಅರವತ್ತು", "confidence": 0.62}]}]}))
    sp = BhashiniSpeech("uid", "key")
    t = sp.asr(b"\x00\x01", "kn")
    assert t.text == "ಅರವತ್ತು" and t.confidence == 0.62
    req = json.loads(compute.calls.last.request.content)
    assert compute.calls.last.request.headers["Authorization"] == "inf-key"
    assert req["pipelineTasks"][0]["config"]["serviceId"] == "ai4bharat/kn-asr"


@respx.mock
def test_razorpay_contract_live_refusal_and_webhook():
    respx.post("https://api.razorpay.com/v1/orders").mock(
        return_value=httpx.Response(200, json={"id": "order_1", "amount": 100}))
    po = respx.post("https://api.razorpay.com/v1/payouts").mock(
        return_value=httpx.Response(200, json={"id": "pout_1", "amount": 50, "status": "processing"}))
    rp = RazorpayPayments("rzp_test_x", "secret", "2323230000", webhook_secret="whs")
    assert rp.create_collect("ord_1", 100, "collect:ord_1").ref == "order_1"
    r = rp.payout("maker1", 50, "payout:ord_1:maker1")
    assert r.status == "PROCESSING" and po.calls.last.request.headers["X-Payout-Idempotency"] == "payout:ord_1:maker1"
    body = b'{"event":"payment.captured"}'
    assert rp.verify_webhook(body, hmac.new(b"whs", body, hashlib.sha256).hexdigest())
    with pytest.raises(LivePaymentsRefused):
        RazorpayPayments("rzp_live_x", "s", "a")


@respx.mock
def test_gcs_contract_encrypts_blob():
    store = {}

    def up(request):
        store["blob"] = request.content
        return httpx.Response(200, json={"name": "k"})

    respx.post("https://storage.googleapis.com/upload/storage/v1/b/bkt/o").mock(side_effect=up)
    respx.get("https://storage.googleapis.com/storage/v1/b/bkt/o/photos%2Fa.jpg").mock(
        side_effect=lambda r: httpx.Response(200, content=store["blob"]))
    g = GcsStorage("bkt", token="t")
    g.put("photos/a.jpg", b"JPEGDATA", "image/jpeg")
    assert b"JPEGDATA" not in store["blob"] and g.get("photos/a.jpg") == b"JPEGDATA"


def test_storage_roundtrip_and_path_traversal(tmp_path):
    local = LocalStorage(str(tmp_path))
    for st in (MemoryStorage(), local):
        st.put("voice/m1/story.ogg", b"OGGVORBISDATA", "audio/ogg")
        assert st.get("voice/m1/story.ogg") == b"OGGVORBISDATA"
        for bad in ("../etc/passwd", "/abs", "a/../../b"):
            with pytest.raises(ValueError):
                st.put(bad, b"x", "x")
    on_disk = (tmp_path / "voice/m1/story.ogg").read_bytes()
    assert b"OGGVORBISDATA" not in on_disk  # encrypted at rest
    local.delete("voice/m1/story.ogg")
    assert not (tmp_path / "voice/m1/story.ogg").exists()


def test_registry_builds_mocks_without_keys_and_fails_loudly_with_partial_keys(monkeypatch):
    from adapters.registry import build_adapters
    from common.config import ConfigError
    from tests.helpers import test_settings

    ad = build_adapters(test_settings())
    assert type(ad.telephony).__name__ == "MockTelephony" and type(ad.llm).__name__ == "MockLLM"
    monkeypatch.delenv("TWILIO_ACCOUNT_SID", raising=False)
    with pytest.raises(ConfigError, match="TWILIO"):
        build_adapters(test_settings(telephony_provider="twilio"))
