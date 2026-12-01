"""Calibration of the on-time probability, and chaos tests (worker crash, telephony down,
slow database, Redis down). Synthetic data."""

import json
import time

import pytest
from sqlalchemy import event

from adapters.telephony import MockTelephony
from common.resilience import CircuitOpen, RetryableError
from tests.helpers import BUYER, COORD, DESIGN, PRICE_300, World, client
from workers.runtime import TaskSpec, execute


# ---------------------------------------------------------------- calibration
@pytest.fixture(scope="module")
def cal():
    from sim.calibration import run

    return run(n_orders=700, write=False)["scenarios"]


def test_flat_prior_is_underconfident(cal):
    a = cal["independent"]
    assert a["mean_predicted"] < a["observed_rate"] - 0.05  # the as-built 50/50 prior is pessimistic


def test_empirical_prior_calibrates_the_mean(cal):
    e = cal["independent_empirical_prior"]
    assert abs(e["mean_predicted"] - e["observed_rate"]) < 0.06
    assert e["brier"] <= cal["independent"]["brier"]


def test_ignoring_a_common_shock_makes_the_model_overconfident(cal):
    s = cal["shock_ignored"]
    assert s["mean_predicted"] > s["observed_rate"] + 0.03


def test_modelling_the_shock_helps(cal):
    m, s = cal["shock_modelled"], cal["shock_ignored"]
    assert abs(m["mean_predicted"] - m["observed_rate"]) < abs(s["mean_predicted"] - s["observed_rate"])
    assert m["brier"] <= s["brier"] + 0.005


# ---------------------------------------------------------------- chaos: worker killed mid-task
pytestmark_chaos = pytest.mark.chaos


@pytest.mark.chaos
def test_worker_killed_after_side_effect_retries_without_double_call():
    """The process dies after the provider accepted the call but before the job was acked.
    The retry carries the same idempotency key, so the maker gets exactly one callback."""
    tel = MockTelephony()
    attempts = {"n": 0}

    def place(p):
        tel.place_call(p["to"], "mandate", idempotency_key=f"callback:{p['call_ref']}")
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise SystemExit("worker killed")  # simulated SIGKILL between side effect and ack
        return "ok"

    spec = TaskSpec("place_callback", place, attempts=3)
    with pytest.raises(SystemExit):
        execute(spec, {"to": "+919845012345", "call_ref": "mc-9"}, sleep=lambda s: None)
    # Arq redelivers the unacked job to another worker:
    out = execute(spec, {"to": "+919845012345", "call_ref": "mc-9"}, sleep=lambda s: None)
    assert out.ok and len(tel.calls) == 1


# ---------------------------------------------------------------- chaos: telephony down
@pytest.mark.chaos
def test_telephony_down_opens_circuit_dead_letters_and_hands_off():
    from common import resilience
    from common.resilience import resilient

    resilience._breakers.clear()
    w = World()
    calls = []

    def down():
        calls.append(1)
        raise RetryableError("exotel 503")

    def place(_):
        return resilient(down, name="exotel", attempts=2, sleep=lambda s: None)

    for i in range(4):
        out = execute(TaskSpec("place_callback", place, attempts=2), {"call_ref": f"c{i}"}, w.svc.sm, sleep=lambda s: None)
        assert not out.ok and out.dead_lettered
    assert resilience.breaker("exotel").state == "open"
    n = len(calls)
    with pytest.raises(CircuitOpen):
        place({})
    assert len(calls) == n  # fails fast: no calls while open
    from sqlalchemy import select

    from db.models import DeadLetter

    with w.svc.sm() as s:
        assert len(s.execute(select(DeadLetter)).scalars().all()) == 4  # the coordinator's call-back list
    resilience._breakers.clear()


@pytest.mark.chaos
def test_whatsapp_down_falls_back_to_sms():
    from adapters.registry import Adapters
    from adapters.sms import MockSms
    from adapters.whatsapp import MockWhatsApp
    from workers.tasks import Context, build_tasks

    class DownWA(MockWhatsApp):
        def send_text(self, *a, **k):
            raise ConnectionError("graph.facebook.com unreachable")

    ad = Adapters(payments=None, sms=MockSms(), telephony=None, whatsapp=DownWA(), speech=None, storage=None)
    out = execute(build_tasks(Context(None, ad))["notify_maker"], {"to": "+91900", "text": "hi", "key": "k"},
                  sleep=lambda s: None)
    assert out.ok and out.result["channel"] == "sms"


# ---------------------------------------------------------------- chaos: slow database
@pytest.mark.chaos
def test_slow_database_times_out_then_idempotent_retry_completes_once():
    w = World()
    w.makers(5)
    c = client(w, request_timeout_s=0.3)
    engine = w.svc.sm.kw["bind"]

    def slow(*_a, **_k):
        time.sleep(0.05)

    event.listen(engine, "before_cursor_execute", slow)
    try:
        r1 = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                    headers={"X-Role": "buyer", "X-Actor-Id": "buyer1", "Idempotency-Key": "slow-1"})
        assert r1.status_code == 504 and r1.json()["code"] == "timeout"
    finally:
        event.remove(engine, "before_cursor_execute", slow)
    # The client retries with the SAME key. Whichever of the two executions commits first wins;
    # the other is refused by the idempotency record's primary key and rolled back.
    r2 = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                headers={"X-Role": "buyer", "X-Actor-Id": "buyer1", "Idempotency-Key": "slow-1"})
    assert r2.status_code in (200, 201, 409)
    time.sleep(1.5)  # let the timed-out execution finish in the background
    r3 = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 300, "deadline": "2026-12-31"},
                headers={"X-Role": "buyer", "X-Actor-Id": "buyer1", "Idempotency-Key": "slow-1"})
    assert r3.status_code in (200, 201) and r3.json()["idempotent_replay"] is True
    assert len(w.svc.board(COORD)["items"]) == 1  # exactly one order despite the timeout and retries


@pytest.mark.chaos
def test_redis_down_rate_limiter_fails_open():
    from api.ratelimit import RedisRateLimiter

    class Dead:
        def register_script(self, _):
            def run(**_):
                raise ConnectionError("redis down")

            return run

    assert RedisRateLimiter(Dead()).allow("k") == (True, 0.0)


@pytest.mark.chaos
def test_llm_down_quotes_still_flow_through_coordinator():
    from adapters.llm import MockLLM
    from agents.buyer_dialogue import BuyerDialogueAgent

    w = World()
    w.makers(5)
    oid = w.order()
    r = BuyerDialogueAgent(w.svc, MockLLM(down=True)).run(oid, "300 pieces at Rs 240 each")
    assert r.handoff and r.reply["order"]["state"] == "SOURCING"
    assert w.svc.quote(COORD, oid, PRICE_300, idem_key="human")["ok"]  # the human path is unaffected
    assert w.svc.buyer_view(BUYER, oid)["state"] == "QUOTED"


def test_calibration_report_is_labelled(cal):
    assert set(cal) == {"independent", "independent_empirical_prior", "shock_ignored", "shock_modelled"}
    assert json.dumps(cal)  # serialisable for reports/calibration.json


@pytest.mark.chaos
def test_concurrent_requests_do_not_corrupt_the_chain():
    """Regression for the load-test finding: concurrent writes on the shared in-memory DB."""
    import threading

    from tests.helpers import ADMIN

    w = World()
    w.makers(5)
    c = client(w)
    errors = []

    def buyer(i):
        for j in range(5):
            r = c.post("/v1/orders", json={"design_class": DESIGN, "qty": 10, "deadline": "2026-12-31"},
                       headers={"X-Role": "buyer", "X-Actor-Id": f"b{i}", "Idempotency-Key": f"cc-{i}-{j}"})
            if r.status_code >= 500:
                errors.append(r.status_code)
            c.get("/v1/board", headers={"X-Role": "coordinator", "X-Actor-Id": "c1"})

    ts = [threading.Thread(target=buyer, args=(i,)) for i in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert errors == []
    assert len(w.svc.board(COORD, limit=100)["items"]) == 40
    assert w.svc.verify_audit(ADMIN)["ok"]


@pytest.mark.chaos
def test_racing_executions_of_one_idempotency_key_return_one_result():
    """Two threads run the same request with the same key at the same time: one order, both
    callers get the same answer (the loser replays the winner's stored response)."""
    import threading

    w = World()
    w.makers(1)
    out, barrier = [], threading.Barrier(2)

    def go():
        barrier.wait()
        out.append(w.svc.request_order(BUYER, DESIGN, 10, __import__("datetime").date(2026, 12, 31), idem_key="race"))

    ts = [threading.Thread(target=go) for _ in range(2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(out) == 2 and out[0]["order_id"] == out[1]["order_id"]
    assert len(w.svc.board(COORD)["items"]) == 1
