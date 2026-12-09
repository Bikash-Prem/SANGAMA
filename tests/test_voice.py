"""Step 5: the IVR mandate call as a testable dialogue (Kannada and English). Synthetic."""

import json
import time

import pytest

from api.webhooks import sign
from db.seed import seed_catalog
from tests.helpers import BUYER, COORD, PRICE_300, World, client
from voice.flow import CallEvent, VoiceFlow
from voice.prompts import parse_spoken_number
from voice.simulator import replay

PHONE = "+919845012345"


@pytest.fixture
def w():
    world = World()
    seed_catalog(world.svc)
    world.svc.register_maker(COORD, "maker1", "Lakshmi Devi", "channapatna", language="kn",
                             consents={"phone": True}, phone=PHONE, idem_key="r1")
    return world


def D(x):
    return {"digits": x}


SIGN_KN = {"caller": PHONE, "steps": [D("1"),          # Kannada
                                      D("1"),          # consent to mandate data use
                                      D("1"),          # menu: new commitment
                                      D("1"),          # design 1
                                      {"speech": "ಅರವತ್ತು", "confidence": 0.95},  # ASR hint "sixty"
                                      D("1"),          # confirm 60 on keypad
                                      D("20#"), D("1"),  # 20 days, confirm
                                      D("200#"), D("1"),  # Rs 200 floor, confirm
                                      D("1")]}         # read-back: press 1


def test_full_kannada_mandate_call_signs_a_mandate(w):
    tr = replay(VoiceFlow(w.svc), SIGN_KN, "call-kn-1")
    assert tr[0]["ivr"].startswith("ಕನ್ನಡಕ್ಕೆ 1")
    readback = [x for x in tr if x.get("state") == "READBACK"][0]["ivr"]
    assert "60" in readback and "200" in readback and "2026-12-21" in readback  # every number read back
    assert tr[-1]["state"] == "DONE" and tr[-1]["data"]["mandate_id"].startswith("mnd_")
    m = w.svc.my_mandates(__import__("tests.helpers", fromlist=["maker"]).maker("maker1"), "maker1")
    assert m[0]["qty"] == 60 and m[0]["floor_paise"] == 20_000 and m[0]["design_class"] == "channapatna-rattle-v1"
    consents = w.svc.consent_status(__import__("tests.helpers", fromlist=["maker"]).maker("maker1"), "maker1")
    assert consents["consents"]["mandate"] is True


def test_low_asr_confidence_falls_back_to_keypad(w):
    sc = {"caller": PHONE, "steps": [D("2"), D("1"), D("1"), D("1"),
                                     {"speech": "sixty", "confidence": 0.40},  # low confidence: ignored
                                     D("60#"), D("1"), D("10#"), D("1"), D("150#"), D("1"), D("1")]}
    tr = replay(VoiceFlow(w.svc), sc, "call-en-low")
    states = [x["state"] for x in tr if "state" in x]
    assert "QTY_KEYPAD" in states and tr[-1]["state"] == "DONE"


def test_asr_outage_falls_back_to_keypad(w):
    from adapters.speech import MockSpeech

    flow = VoiceFlow(w.svc, MockSpeech(down=True))
    sc = {"caller": PHONE, "steps": [D("2"), D("1"), D("1"), D("1"), {"audio": "sixty"}, D("60#")]}
    tr = replay(flow, sc, "call-asr-down")
    assert [x["state"] for x in tr if "state" in x][-2:] == ["QTY_KEYPAD", "QTY_CONFIRM"]


def test_speech_is_never_committed_without_keypad(w):
    sc = {"caller": PHONE, "steps": [D("2"), D("1"), D("1"), D("1"), {"speech": "ninety", "confidence": 0.99},
                                     D("2"), D("60#"), D("1"), D("10#"), D("1"), D("150#"), D("1"), D("1")]}
    tr = replay(VoiceFlow(w.svc), sc, "call-mishear")
    assert "You said 90" in [x for x in tr if x.get("state") == "QTY_CONFIRM"][0]["ivr"]
    from tests.helpers import maker

    assert w.svc.my_mandates(maker("maker1"), "maker1")[0]["qty"] == 60  # she corrected the mishearing


def test_readback_2_restarts_and_nothing_is_signed(w):
    sc = {"caller": PHONE, "steps": [D("2"), D("1"), D("1"), D("1"), D("60#"), D("1"), D("10#"), D("1"),
                                     D("150#"), D("1"), D("2")]}
    tr = replay(VoiceFlow(w.svc), sc, "call-change")
    from tests.helpers import maker

    assert tr[-1]["state"] == "QTY" and w.svc.my_mandates(maker("maker1"), "maker1") == []


def test_three_bad_inputs_hand_over_to_coordinator(w):
    tr = replay(VoiceFlow(w.svc), {"caller": PHONE, "steps": [D("9"), D("9"), D("9")]}, "call-bad")
    assert tr[-1]["state"] == "HANDOFF"


def test_dropped_2g_call_resumes(w):
    flow = VoiceFlow(w.svc)
    replay(flow, {"caller": PHONE, "steps": [D("2"), D("1"), D("1"), D("1"), D("45#"), D("1")]}, "call-drop-1")
    p = flow.handle("call-drop-2", PHONE, CallEvent(), "outbound")
    assert p.state == "DAYS" and "cut off" in p.say  # resumes after the confirmed quantity


def test_inbound_call_cannot_commit(w):
    p = VoiceFlow(w.svc).handle("in-1", PHONE, CallEvent(), "inbound")
    assert p.end and p.state == "CALLBACK_REQUESTED" and p.data["task"]["name"] == "place_callback"


def test_unknown_caller_is_turned_away(w):
    p = VoiceFlow(w.svc).handle("x", "+919000000000", CallEvent(), "outbound")
    assert p.end and "not registered" in p.say or "ನೋಂದಣಿ" in p.say


def test_floor_never_stored_in_plain_session_slots(w):
    flow = VoiceFlow(w.svc)
    replay(flow, {"caller": PHONE, "steps": [D("2"), D("1"), D("1"), D("1"), D("60#"), D("1"), D("10#"), D("1"),
                                             D("777#"), D("1")]}, "call-floor")
    with w.svc.sm() as s:
        from sqlalchemy import text

        slots, enc = s.execute(text("SELECT slots, floor_slot FROM voice_sessions WHERE call_ref='call-floor'")).one()
    assert "777" not in str(slots) and "77700" not in enc


def test_progress_and_approval_by_voice(w):
    from tests.helpers import maker

    for i in range(2, 6):
        w.add_maker(f"maker{i}")
        w.sign(f"maker{i}")
    replay(VoiceFlow(w.svc), SIGN_KN, "call-sign")
    oid = w.order()
    assert w.svc.quote(COORD, oid, PRICE_300, idem_key="q")["ok"]
    w.svc.accept_quote(BUYER, oid, idem_key="a")
    for i in range(2, 6):
        w.svc.maker_approve(maker(f"maker{i}"), oid, f"maker{i}", idem_key=f"ap{i}")
    tr = replay(VoiceFlow(w.svc), {"caller": PHONE, "steps": [D("2"), D("3"), D("1")]}, "call-approve")
    assert "rupees" in [x for x in tr if x.get("state") == "APPROVAL"][0]["ivr"]
    assert w.board(oid)["state"] == "APPROVED"
    w.svc.start_production(COORD, oid, idem_key="sp")
    replay(VoiceFlow(w.svc), {"caller": PHONE, "steps": [D("2"), D("2"), D("60#"), D("30#"), D("0#")]}, "call-prog")
    assert w.board(oid)["stages_done"]["maker1"] == {"turning": 60, "lacquering": 30, "finishing": 0}


def test_spoken_number_parser():
    assert parse_spoken_number("ಅರವತ್ತು ಐದು") == 65 and parse_spoken_number("sixty") == 60
    assert parse_spoken_number("120") == 120 and parse_spoken_number("hmm") is None


def _signed_post(c, path, payload, event_id):
    body = json.dumps(payload).encode()
    ts = int(time.time())
    return c.post(path, content=body, headers={"Content-Type": "application/json", "X-Sangama-Timestamp": str(ts),
                                               "X-Sangama-Signature": sign(b"wh-tel", ts, body),
                                               "X-Sangama-Event-Id": event_id})


def test_missed_call_webhook_schedules_callback(w):
    c = client(w)
    r = _signed_post(c, "/v1/voice/missed-call", {"caller": PHONE, "call_ref": "mc-1"}, "mc-1")
    assert r.json() == {"accepted": True}
    q = c.app.state.queue
    assert q.results and q.results[-1][0] == "place_callback" and q.results[-1][1].ok
    assert c.app.state.svc.adapters.telephony.calls[-1]["to"] == PHONE
    r2 = _signed_post(c, "/v1/voice/missed-call", {"caller": "+919000000000"}, "mc-2")
    assert r2.json() == {"accepted": True}  # same answer for unknown numbers


def test_generic_session_endpoint_and_duplicate_keypress(w):
    c = client(w)
    p = _signed_post(c, "/v1/voice/session", {"call_ref": "g1", "caller": PHONE}, "e1").json()
    assert p["state"] == "LANGUAGE"
    a = _signed_post(c, "/v1/voice/session", {"call_ref": "g1", "caller": PHONE, "digits": "2"}, "e2").json()
    dup = _signed_post(c, "/v1/voice/session", {"call_ref": "g1", "caller": PHONE, "digits": "2"}, "e2").json()
    assert a["state"] == "CONSENT" and dup == {"duplicate": True}


def test_twiml_end_of_call_is_escaped(w, monkeypatch):
    import xml.etree.ElementTree as ET

    from voice.flow import Prompt

    monkeypatch.setattr(VoiceFlow, "handle", lambda self, *a, **k: Prompt("Rattle & <b>toy</b> saved", "en", "none", end=True))
    c = client(w)
    r = c.post("/v1/voice/twilio", content=b"CallSid=CA1&From=%2B919845012345&Direction=outbound-api",
               headers={"Content-Type": "application/x-www-form-urlencoded", "x-mock-signature": "ok"})
    assert r.status_code == 200
    root = ET.fromstring(r.content)  # parses: nothing injected into the TwiML
    assert root.find("Say").text == "Rattle & <b>toy</b> saved" and root.find("Hangup") is not None


def test_twilio_webhook_requires_valid_signature(w):
    c = client(w)
    r = c.post("/v1/voice/twilio", content=b"CallSid=CA1", headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert r.status_code == 403
