"""Check-in agent: friendly reminders before halfway and 75% milestones.

Drafts short messages (no pay, no floor) in the maker's language and enqueues
them on the WhatsApp -> SMS fallback chain. It reads the ledger, never writes to
it, and never penalises: a missed check-in is an early warning for a human.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from typing import Any

from sqlalchemy import select

from api.auth import Actor, require
from db.models import MakerRecord, OrderProjection

TEXT = {
    "en": "SANGAMA: order {short} - how many pieces are {stage}? Reply with a number, or call {ivr} and press 2.",
    "kn": "ಸಂಗಮ: ಆರ್ಡರ್ {short} - ಎಷ್ಟು ತುಣುಕುಗಳು {stage}? ಸಂಖ್ಯೆಯೊಂದಿಗೆ ಉತ್ತರಿಸಿ, ಅಥವಾ {ivr} ಗೆ ಕರೆ ಮಾಡಿ 2 ಒತ್ತಿ.",
}
LEAD = timedelta(days=1)  # ASSUMED: remind one day before each milestone


def due_reminders(svc: Any, actor: Actor, ivr_number: str = "080-SANGAMA") -> list[dict]:
    require(actor, "jobs.run")
    now = svc.clock.now()
    out = []
    with svc.tx() as s:
        for (oid,) in s.execute(select(OrderProjection.order_id).where(OrderProjection.state == "IN_PRODUCTION")):
            v = svc.order(s, oid)
            if not v.production_started_at:
                continue
            end = datetime.combine(v.deadline, time.min, tzinfo=timezone.utc)
            stages = svc.stages(s, v.design_class)
            for label, frac in (("halfway", 0.5), ("75%", 0.75)):
                t = v.production_started_at + (end - v.production_started_at) * frac
                if not (t - LEAD <= now < t):
                    continue
                for maker in v.active_makers():
                    if maker in v.delivered_at:
                        continue
                    mk = s.get(MakerRecord, maker)
                    if mk is None or not mk.phone_enc or not svc.has_consent(s, maker, "phone"):
                        continue  # no consent to message her: the coordinator will call instead
                    svc.log_access(s, actor, maker, ["phone"], f"check-in reminder {label}")
                    lang = mk.language if mk.language in TEXT else "en"
                    out.append({"task": "notify_maker", "payload": {
                        "to": mk.phone_enc, "key": f"remind:{oid}:{maker}:{label}",
                        "text": TEXT[lang].format(short=oid[-6:], stage=stages[-1][0], ivr=ivr_number)}})
    return out
