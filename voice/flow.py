"""IVR dialogue: missed call -> callback -> Kannada IVR -> qty, date, floor -> read-back -> press 1.

Design rules:
  * Every number is entered or confirmed on the KEYPAD. Speech recognition may
    pre-fill the quantity, but only a keypad "1" accepts it (ASR can mishear).
  * Low ASR confidence (< 0.85, ASSUMED), an ASR outage, or a silent caller all
    fall back to keypad entry. Three invalid inputs hand over to a coordinator.
  * Commitments are only taken on calls WE placed to her registered number (the
    callback). An inbound call is only a callback request, so a spoofed caller ID
    cannot sign a mandate.
  * State is persisted per call; if a 2G call drops, the next call within 30 min
    resumes at the last confirmed step.
  * The floor is held encrypted in the session (``floor_slot``), never in plain slots.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from sqlalchemy import select

from api.auth import Actor, Role
from common import crypto
from db.models import DesignRecord, MakerRecord, VoiceSession
from services.base import new_id
from voice.prompts import parse_spoken_number, t

ASR_MIN_CONFIDENCE = 0.85   # ASSUMED threshold; tune on field recordings
MAX_RETRIES = 3
RESUME_WINDOW = timedelta(minutes=30)
DEFAULT_VALIDITY_DAYS = 14


@dataclass
class Prompt:
    say: str
    lang: str
    gather: str = "dtmf"        # dtmf | dtmf_speech | none
    num_digits: int | None = 1  # None = until '#'
    end: bool = False
    state: str = ""
    data: dict = field(default_factory=dict)


@dataclass
class CallEvent:
    digits: str | None = None
    speech_text: str | None = None
    speech_confidence: float | None = None
    audio: bytes | None = None


class VoiceFlow:
    def __init__(self, svc: Any, speech: Any = None):
        self.svc, self.speech = svc, speech

    # ------------------------------------------------------------------ entry points
    def missed_call(self, caller: str, call_ref: str) -> dict:
        """Inbound missed call: identify, then schedule a callback. Never commits anything."""
        maker = self._maker_by_phone(caller)
        return {"callback": bool(maker), "maker_id": maker.maker_id if maker else None,
                "task": {"name": "place_callback", "payload": {"to": caller, "call_ref": call_ref}} if maker else None}

    def handle(self, call_ref: str, caller: str, event: CallEvent, direction: str = "outbound") -> Prompt:
        with self.svc.tx() as s:
            sess = s.execute(select(VoiceSession).where(VoiceSession.call_ref == call_ref)).scalar_one_or_none()
            if sess is None:
                return self._start(s, call_ref, caller, direction)
            prompt = self._step(s, sess, event)
            sess.updated_at = self.svc.clock.now()
            return prompt

    # ------------------------------------------------------------------ start / resume
    def _start(self, s, call_ref: str, caller: str, direction: str) -> Prompt:
        maker = self._maker_by_phone(caller, s)
        lang = maker.language if maker and maker.language in ("kn", "en") else "kn"
        if maker is None:
            return Prompt(t(lang, "unknown_caller"), lang, "none", end=True, state="END")
        if direction != "outbound":
            return Prompt(t(lang, "callback_only"), lang, "none", end=True, state="CALLBACK_REQUESTED",
                          data={"task": {"name": "place_callback", "payload": {"to": caller, "call_ref": call_ref}}})
        now = self.svc.clock.now()
        prev = s.execute(select(VoiceSession).where(VoiceSession.maker_id == maker.maker_id)
                         .order_by(VoiceSession.updated_at.desc()).limit(1)).scalar_one_or_none()
        sess = VoiceSession(session_id=new_id("vs"), maker_id=maker.maker_id, call_ref=call_ref, state="LANGUAGE",
                            slots={}, language=lang, retries=0, updated_at=now)
        if prev and prev.state not in ("DONE", "END") and now - prev.updated_at < RESUME_WINDOW and prev.state != "LANGUAGE":
            sess.state, sess.slots, sess.language, sess.floor_slot = prev.state, dict(prev.slots), prev.language, prev.floor_slot
            prev.state = "END"
            s.add(sess)
            p = self._prompt_for(s, sess)
            return Prompt(t(sess.language, "resume") + " " + p.say, sess.language, p.gather, p.num_digits, state=sess.state)
        s.add(sess)
        return Prompt(t(lang, "language"), lang, state="LANGUAGE")

    def _maker_by_phone(self, phone: str, s=None) -> MakerRecord | None:
        try:
            h = crypto.lookup_hash(crypto.normalise_phone(phone))
        except ValueError:
            return None
        if s is not None:
            return s.execute(select(MakerRecord).where(MakerRecord.phone_hash == h,
                                                       MakerRecord.erased_at.is_(None))).scalar_one_or_none()
        with self.svc.tx() as s2:
            return s2.execute(select(MakerRecord).where(MakerRecord.phone_hash == h,
                                                        MakerRecord.erased_at.is_(None))).scalar_one_or_none()

    # ------------------------------------------------------------------ the state machine
    def _actor(self, sess: VoiceSession) -> Actor:
        return Actor(Role.MAKER, sess.maker_id)

    def _retry(self, sess: VoiceSession, s) -> Prompt:
        sess.retries += 1
        if sess.retries >= MAX_RETRIES:
            sess.state = "END"
            return Prompt(t(sess.language, "too_many"), sess.language, "none", end=True, state="HANDOFF",
                          data={"handoff": True})
        p = self._prompt_for(s, sess)
        return Prompt(t(sess.language, "invalid") + " " + p.say, sess.language, p.gather, p.num_digits, state=sess.state)

    def _go(self, s, sess: VoiceSession, state: str, prefix: str = "") -> Prompt:
        sess.state, sess.retries = state, 0
        p = self._prompt_for(s, sess)
        if prefix:
            p.say = prefix + " " + p.say
        return p

    def _designs(self, s, maker: MakerRecord) -> list[DesignRecord]:
        return list(s.execute(select(DesignRecord).where(DesignRecord.cluster_id == maker.cluster,
                                                         DesignRecord.active.is_(True))
                              .order_by(DesignRecord.design_class)).scalars())[:9]

    def _prompt_for(self, s, sess: VoiceSession) -> Prompt:
        L, st, sl = sess.language, sess.state, sess.slots
        if st == "LANGUAGE":
            return Prompt(t(L, "language"), L, state=st)
        if st == "CONSENT":
            return Prompt(t(L, "consent"), L, state=st)
        if st == "MENU":
            return Prompt(t(L, "menu"), L, state=st)
        if st == "DESIGN":
            maker = s.get(MakerRecord, sess.maker_id)
            opts = " ".join(t(L, "design_option", name=d.name, n=i + 1) for i, d in enumerate(self._designs(s, maker)))
            return Prompt(t(L, "design", options=opts), L, state=st)
        if st == "QTY":
            return Prompt(t(L, "qty"), L, "dtmf_speech", None, state=st)
        if st == "QTY_KEYPAD":
            return Prompt(t(L, "qty_keypad"), L, "dtmf", None, state=st)
        if st == "QTY_CONFIRM":
            return Prompt(t(L, "confirm_number", value=sl["qty_candidate"]), L, state=st)
        if st == "DAYS":
            return Prompt(t(L, "days"), L, "dtmf", None, state=st)
        if st == "DAYS_CONFIRM":
            return Prompt(t(L, "confirm_date", days=sl["days_candidate"], date=self._date(sl["days_candidate"])), L,
                          state=st)
        if st == "FLOOR":
            return Prompt(t(L, "floor"), L, "dtmf", None, state=st)
        if st == "FLOOR_CONFIRM":
            return Prompt(t(L, "confirm_floor", value=sl["floor_candidate_rupees"]), L, state=st)
        if st == "READBACK":
            return Prompt(t(L, "readback", design=sl["design_name"], qty=sl["qty"], date=self._date(sl["days"]),
                            floor=sess.floor_slot // 100, valid=DEFAULT_VALIDITY_DAYS), L, state=st)
        if st == "PROGRESS_STAGE":
            return Prompt(t(L, "stage_count", stage=sl["stages"][sl["stage_i"]]), L, "dtmf", None, state=st)
        if st == "APPROVAL":
            p = sl["pending"][sl["pending_i"]]
            return Prompt(t(L, "approval", qty=p["qty"], date=p["deadline"], pay=f"{p['unit_pay_paise'] / 100:.2f}"),
                          L, state=st)
        return Prompt(t(L, "goodbye"), L, "none", end=True, state=st)

    def _date(self, days: int) -> str:
        return (self.svc.clock.now().date() + timedelta(days=int(days))).isoformat()

    def _number(self, sess: VoiceSession, ev: CallEvent) -> tuple[int | None, bool]:
        """Returns (value, from_speech). Speech only counts above the confidence threshold."""
        if ev.digits:
            d = ev.digits.rstrip("#")
            return (int(d), False) if d.isdigit() and len(d) <= 6 else (None, False)
        text, conf = ev.speech_text, ev.speech_confidence
        if ev.audio is not None and self.speech is not None:
            try:
                tr = self.speech.asr(ev.audio, sess.language)
                text, conf = tr.text, tr.confidence
            except Exception:  # noqa: BLE001 - ASR down: keypad fallback
                return None, True
        if text and (conf or 0) >= ASR_MIN_CONFIDENCE:
            return parse_spoken_number(text), True
        return None, True

    def _step(self, s, sess: VoiceSession, ev: CallEvent) -> Prompt:
        L, st, sl = sess.language, sess.state, dict(sess.slots)
        d = (ev.digits or "").rstrip("#")
        actor = self._actor(sess)
        try:
            if st == "LANGUAGE":
                if d not in ("1", "2"):
                    return self._retry(sess, s)
                sess.language = "kn" if d == "1" else "en"
                return self._go(s, sess, "MENU" if self.svc.has_consent(s, sess.maker_id, "mandate") else "CONSENT")
            if st == "CONSENT":
                if d == "1":
                    self.svc.set_consent(actor, sess.maker_id, "mandate", True, evidence=f"ivr:{sess.call_ref}",
                                         idem_key=f"ivr-consent:{sess.call_ref}")
                    return self._go(s, sess, "MENU")
                if d == "2":
                    sess.state = "DONE"
                    return Prompt(t(L, "goodbye"), L, "none", end=True, state="DONE")
                return self._retry(sess, s)
            if st == "MENU":
                if d == "1":
                    return self._go(s, sess, "DESIGN")
                if d == "2":
                    return self._start_progress(s, sess)
                if d == "3":
                    return self._start_approvals(s, sess)
                return self._retry(sess, s)
            if st == "DESIGN":
                designs = self._designs(s, s.get(MakerRecord, sess.maker_id))
                if not d.isdigit() or not 1 <= int(d) <= len(designs):
                    return self._retry(sess, s)
                chosen = designs[int(d) - 1]
                sl.update(design_class=chosen.design_class, design_name=chosen.name)
                sess.slots = sl
                return self._go(s, sess, "QTY")
            if st in ("QTY", "QTY_KEYPAD"):
                value, from_speech = self._number(sess, ev)
                if value is None:
                    # Low confidence, ASR down or nothing heard: keypad fallback, not counted as an error.
                    if from_speech and st == "QTY":
                        return self._go(s, sess, "QTY_KEYPAD")
                    return self._retry(sess, s)
                if not 1 <= value <= 100_000:
                    return self._retry(sess, s)
                sl["qty_candidate"] = value
                sess.slots = sl
                return self._go(s, sess, "QTY_CONFIRM")
            if st == "QTY_CONFIRM":
                if d == "1":
                    sl["qty"] = sl.pop("qty_candidate")
                    sess.slots = sl
                    return self._go(s, sess, "DAYS")
                if d == "2":
                    return self._go(s, sess, "QTY_KEYPAD")
                return self._retry(sess, s)
            if st == "DAYS":
                if not d.isdigit() or not 1 <= int(d) <= 365:
                    return self._retry(sess, s)
                sl["days_candidate"] = int(d)
                sess.slots = sl
                return self._go(s, sess, "DAYS_CONFIRM")
            if st == "DAYS_CONFIRM":
                if d == "1":
                    sl["days"] = sl.pop("days_candidate")
                    sess.slots = sl
                    return self._go(s, sess, "FLOOR")
                if d == "2":
                    return self._go(s, sess, "DAYS")
                return self._retry(sess, s)
            if st == "FLOOR":
                if not d.isdigit() or not 0 <= int(d) <= 1_000_000:
                    return self._retry(sess, s)
                sl["floor_candidate_rupees"] = int(d)  # spoken back once, then moved to the encrypted slot
                sess.slots = sl
                return self._go(s, sess, "FLOOR_CONFIRM")
            if st == "FLOOR_CONFIRM":
                if d == "1":
                    sess.floor_slot = sl.pop("floor_candidate_rupees") * 100
                    sess.slots = sl
                    return self._go(s, sess, "READBACK")
                if d == "2":
                    sl.pop("floor_candidate_rupees", None)
                    sess.slots = sl
                    return self._go(s, sess, "FLOOR")
                return self._retry(sess, s)
            if st == "READBACK":
                return self._readback(s, sess, d)
            if st == "PROGRESS_STAGE":
                return self._progress(s, sess, d)
            if st == "APPROVAL":
                return self._approval(s, sess, d)
        except Exception as exc:  # noqa: BLE001 - never leave a caller in silence
            from api.observability import info

            info("ivr error", call_ref=sess.call_ref, state=st, error=type(exc).__name__)
            sess.state = "END"
            return Prompt(t(L, "too_many"), L, "none", end=True, state="HANDOFF", data={"handoff": True})
        return Prompt(t(L, "goodbye"), L, "none", end=True, state="DONE")

    def _readback(self, s, sess: VoiceSession, d: str) -> Prompt:
        L, sl, actor = sess.language, dict(sess.slots), self._actor(sess)
        if d == "2":
            sess.floor_slot = None
            sess.slots = {k: v for k, v in sl.items() if k in ("design_class", "design_name")}
            return self._go(s, sess, "QTY", t(L, "cancelled"))
        if d != "1":
            return self._retry(sess, s)
        ready_by = self.svc.clock.now().date() + timedelta(days=int(sl["days"]))
        s.flush()
        draft = self.svc.draft_mandate(actor, sess.maker_id, sl["design_class"], int(sl["qty"]), ready_by,
                                       int(sess.floor_slot), DEFAULT_VALIDITY_DAYS, idem_key=f"ivr-draft:{sess.call_ref}")
        res = self.svc.confirm_mandate(actor, draft["draft_id"], "1", sess.call_ref,
                                       idem_key=f"ivr-confirm:{sess.call_ref}")
        sess.state, sess.floor_slot = "DONE", None
        return Prompt(t(L, "signed"), L, "none", end=True, state="DONE", data={"mandate_id": res.get("mandate_id")})

    def _start_progress(self, s, sess: VoiceSession) -> Prompt:
        pending = self.svc.maker_pending(self._actor(sess), sess.maker_id)
        active = [a for a in pending["active"] if a["state"] in ("IN_PRODUCTION", "QUALITY_CHECK", "RE_PLANNING")]
        if not active:
            sess.state = "DONE"
            return Prompt(t(sess.language, "no_orders"), sess.language, "none", end=True, state="DONE")
        a = active[0]  # pilot: one active order at a time per maker is the common case
        sess.slots = {"order_id": a["order_id"], "stages": a["stages"], "stage_i": 0, "counts": {}}
        return self._go(s, sess, "PROGRESS_STAGE")

    def _progress(self, s, sess: VoiceSession, d: str) -> Prompt:
        sl = dict(sess.slots)
        if not d.isdigit():
            return self._retry(sess, s)
        sl["counts"][sl["stages"][sl["stage_i"]]] = int(d)
        sl["stage_i"] += 1
        sess.slots = sl
        if sl["stage_i"] < len(sl["stages"]):
            return self._go(s, sess, "PROGRESS_STAGE")
        s.flush()
        self.svc.checkin(self._actor(sess), sl["order_id"], sess.maker_id, sl["counts"],
                         idem_key=f"ivr-checkin:{sess.call_ref}")
        sess.state = "DONE"
        return Prompt(t(sess.language, "progress_saved"), sess.language, "none", end=True, state="DONE")

    def _start_approvals(self, s, sess: VoiceSession) -> Prompt:
        pending = self.svc.maker_pending(self._actor(sess), sess.maker_id)["lines"]
        if not pending:
            sess.state = "DONE"
            return Prompt(t(sess.language, "no_pending"), sess.language, "none", end=True, state="DONE")
        sess.slots = {"pending": pending, "pending_i": 0}
        return self._go(s, sess, "APPROVAL")

    def _approval(self, s, sess: VoiceSession, d: str) -> Prompt:
        sl, L, actor = dict(sess.slots), sess.language, self._actor(sess)
        if d not in ("1", "2"):
            return self._retry(sess, s)
        p = sl["pending"][sl["pending_i"]]
        s.flush()
        key = f"ivr-{'ap' if d == '1' else 'dec'}:{sess.call_ref}:{p['order_id']}"
        if d == "1":
            self.svc.maker_approve(actor, p["order_id"], sess.maker_id, idem_key=key)
        else:
            self.svc.maker_decline(actor, p["order_id"], sess.maker_id, idem_key=key)
        said = t(L, "approved" if d == "1" else "declined")
        sl["pending_i"] += 1
        sess.slots = sl
        if sl["pending_i"] < len(sl["pending"]):
            return self._go(s, sess, "APPROVAL", said)
        sess.state = "DONE"
        return Prompt(said + " " + t(L, "goodbye"), L, "none", end=True, state="DONE")
