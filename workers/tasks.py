"""Background tasks. Each is idempotent and safe to retry.

  due_jobs         lapse stale sourcing/holds, expire re-plan proposals, flag missed check-ins
  relay_outbox     publish committed events
  place_callback   a maker gave a missed call: call her back into the IVR
  notify_maker     WhatsApp first; SMS when WhatsApp fails or she has no data
  analyse_photo    quality gate on an uploaded photo (flags only)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from api.auth import Actor, Role
from workers.runtime import PermanentError, TaskSpec

SYSTEM = Actor(Role.SYSTEM, "worker")


@dataclass
class Context:
    svc: Any
    adapters: Any
    bus: Any = None


def build_tasks(ctx: Context) -> dict[str, TaskSpec]:
    def due_jobs(_: dict) -> dict:
        return ctx.svc.run_due_jobs(SYSTEM)

    def relay_outbox(_: dict) -> dict:
        from workers.outbox import relay

        return relay(ctx.svc.sm, ctx.bus)

    def place_callback(p: dict) -> dict:
        to = p.get("to")
        if not to:
            raise PermanentError("no number to call")
        ref = ctx.adapters.telephony.place_call(to, flow=p.get("flow", "mandate"),
                                                idempotency_key=f"callback:{p['call_ref']}")
        return {"call": ref}

    def notify_maker(p: dict) -> dict:
        """Low-bandwidth fallback chain: WhatsApp -> SMS. Text is short and has no floor or pay."""
        to, text, key = p["to"], p["text"][:300], p["key"]
        try:
            return {"channel": "whatsapp", "ref": ctx.adapters.whatsapp.send_text(to, text, idempotency_key=key)}
        except Exception:  # noqa: BLE001 - any WhatsApp failure falls back to SMS
            return {"channel": "sms", "ref": ctx.adapters.sms.send(to, text, idempotency_key=f"sms:{key}")}

    def analyse_photo(p: dict) -> dict:
        from quality.gate import analyse_media

        return analyse_media(ctx.svc, ctx.adapters.storage, p["check_id"])

    return {
        "due_jobs": TaskSpec("due_jobs", due_jobs, attempts=3, timeout_s=120),
        "relay_outbox": TaskSpec("relay_outbox", relay_outbox, attempts=3, timeout_s=30),
        "place_callback": TaskSpec("place_callback", place_callback, attempts=5, timeout_s=20),
        "notify_maker": TaskSpec("notify_maker", notify_maker, attempts=5, timeout_s=20),
        "analyse_photo": TaskSpec("analyse_photo", analyse_photo, attempts=3, timeout_s=60),
    }
