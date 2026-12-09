"""/v1/voice: telephony entry points.

  POST /v1/voice/twilio          Twilio voice webhook (X-Twilio-Signature verified), returns TwiML
  POST /v1/voice/session         Generic signed JSON bridge (our webhook scheme) for Exotel passthru
                                 middleware or any other provider; returns the next prompt as JSON
  POST /v1/voice/missed-call     Signed missed-call notification -> schedule a callback
Inbound calls never commit anything; commitments happen on the callback we place.
"""

from __future__ import annotations

import json
from urllib.parse import parse_qsl

from fastapi import APIRouter, Request, Response
from starlette.concurrency import run_in_threadpool

from adapters.telephony import _x, twiml_say_gather
from api.fastjson import FastJSONRoute
from api.problems import problem
from api.webhooks import WebhookRejected, claim_nonce, verify
from voice.flow import CallEvent, Prompt, VoiceFlow

router = APIRouter(prefix="/v1/voice", tags=["voice"], route_class=FastJSONRoute)
LANG_CODES = {"kn": "kn-IN", "en": "en-IN"}


def _flow(request: Request) -> VoiceFlow:
    svc = request.app.state.svc
    return VoiceFlow(svc, getattr(getattr(svc, "adapters", None), "speech", None))


def _after(request: Request, p: Prompt) -> None:
    task = p.data.get("task")
    if task:
        request.app.state.queue.enqueue(task["name"], task["payload"])


@router.post("/twilio", include_in_schema=True, summary="Twilio voice webhook (TwiML)")
async def twilio(request: Request):
    body = (await request.body()).decode()
    params = dict(parse_qsl(body))
    tel = getattr(getattr(request.app.state.svc, "adapters", None), "telephony", None)
    url = str(request.url).split("?")[0]
    if tel is None or not tel.verify_inbound(url, params, {k.lower(): v for k, v in request.headers.items()}):
        return Response(status_code=403)
    outbound = params.get("Direction", "").startswith("outbound")
    caller = params.get("To") if outbound else params.get("From", "")
    conf = params.get("Confidence")
    ev = CallEvent(digits=params.get("Digits"), speech_text=params.get("SpeechResult"),
                   speech_confidence=float(conf) if conf else None)
    p = await run_in_threadpool(_flow(request).handle, params.get("CallSid", ""), caller or "", ev,
                                "outbound" if outbound else "inbound")
    _after(request, p)
    if p.end:
        # nosemgrep: raw-html-format - p.say is escaped with _x (test_twiml_end_of_call_is_escaped)
        xml = (f'<?xml version="1.0" encoding="UTF-8"?><Response><Say language="{LANG_CODES[p.lang]}">'
               f"{_x(p.say)}</Say><Hangup/></Response>")  # escaped: prompts can include design names
    else:
        xml = twiml_say_gather(p.say, LANG_CODES[p.lang], url, p.num_digits or 6)
    return Response(xml, media_type="application/xml")


async def _verified_json(request: Request, source: str = "telephony"):
    body = await request.body()
    secret = request.app.state.settings.webhook_secrets.get(source, b"")
    try:
        event_id = verify(secret, {k.lower(): v for k, v in request.headers.items()}, body)
    except WebhookRejected as exc:
        return None, None, problem(exc.status, "Webhook rejected", exc.reason, "webhook_rejected", request)
    return event_id, json.loads(body or b"{}"), None


@router.post("/session", summary="Generic IVR turn (signed JSON): returns the next prompt")
async def session(request: Request):
    event_id, payload, err = await _verified_json(request)
    if err:
        return err
    svc = request.app.state.svc

    def work():
        with svc.tx() as s:
            if not claim_nonce(s, "telephony", event_id):
                return None  # duplicate delivery of the same keypress: do not advance the dialogue twice
        ev = CallEvent(digits=payload.get("digits"), speech_text=payload.get("speech_text"),
                       speech_confidence=payload.get("speech_confidence"))
        return _flow(request).handle(str(payload["call_ref"])[:120], str(payload["caller"])[:20], ev,
                                     payload.get("direction", "outbound"))

    p = await run_in_threadpool(work)
    if p is None:
        return {"duplicate": True}
    _after(request, p)
    return {"say": p.say, "lang": p.lang, "gather": p.gather, "num_digits": p.num_digits, "end": p.end,
            "state": p.state}


@router.post("/missed-call", summary="Signed missed-call notification; schedules a callback")
async def missed_call(request: Request):
    event_id, payload, err = await _verified_json(request)
    if err:
        return err
    svc = request.app.state.svc

    def work():
        with svc.tx() as s:
            if not claim_nonce(s, "telephony", event_id):
                return {"duplicate": True}
        return _flow(request).missed_call(str(payload["caller"])[:20], str(payload.get("call_ref", event_id))[:120])

    r = await run_in_threadpool(work)
    if r.get("task"):
        request.app.state.queue.enqueue(r["task"]["name"], r["task"]["payload"])
    # Never confirm to the network whether the number is registered.
    return {"accepted": True}
