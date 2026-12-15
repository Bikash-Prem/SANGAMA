"""Signed Capacity Mandates: draft (captured on the call), confirm (keypad 1), list, revoke."""

from __future__ import annotations

import hashlib
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, Forbidden, require, require_self
from api.observability import current_trace_id
from core.lifecycle import OrderState
from core.mandates import Mandate, sign
from db import eventstore
from db.models import MakerRecord, MandateDraft, MandateRecord
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound

DRAFT_TTL = timedelta(minutes=30)  # ASSUMED: read-back must be confirmed within the call window


class MandatesMixin(ServiceBase):
    def draft_mandate(self, actor: Actor, maker_id: str, design_class: str, qty: int, ready_by: date,
                      floor_paise: int, valid_days: int = 14, idem_key: str | None = None) -> dict:
        """Terms captured on the call. Nothing is binding until confirm_mandate with keypad 1."""
        require(actor, "mandate.draft")
        require_self(actor, maker_id)
        req = {"maker_id": maker_id, "design_class": design_class, "qty": qty, "ready_by": ready_by,
               "floor_paise": floor_paise, "valid_days": valid_days}

        def fn(s: Session) -> dict:
            maker = s.get(MakerRecord, maker_id)
            if maker is None or maker.erased_at:
                raise NotFound("maker not registered")
            if not self.has_consent(s, maker_id, "mandate"):  # type: ignore[attr-defined]
                raise Forbidden("maker has not consented to mandate data use")
            if qty <= 0 or floor_paise < 0 or not 1 <= valid_days <= 90:
                raise Invalid("qty must be positive, floor non-negative, validity 1-90 days")
            now = self.clock.now()
            if ready_by < now.date():
                raise Invalid("ready-by date is in the past")
            d = self.design(s, design_class)
            if d is not None and not d.active and not self._is_listing_design(s, design_class):  # type: ignore[attr-defined]
                raise Invalid("design is not active")
            draft = MandateDraft(
                draft_id=new_id("drf"), maker_id=maker_id, design_class=design_class, qty=qty,
                ready_by=ready_by, floor_paise=floor_paise, mandate_expires_at=now + timedelta(days=valid_days),
                created_at=now, draft_expires_at=now + DRAFT_TTL,
            )
            s.add(draft)
            # Read-back goes only to this maker's own call or screen.
            return {
                "draft_id": draft.draft_id,
                "read_back": {"design_class": design_class, "qty": qty, "ready_by": ready_by.isoformat(),
                              "floor_paise": floor_paise, "valid_until": draft.mandate_expires_at.isoformat()},
                "prompt": "press 1 to confirm, 2 to change",
            }

        return self.run(actor, "mandate.draft", idem_key, req, fn)

    def confirm_mandate(self, actor: Actor, draft_id: str, digit: str, call_ref: str,
                        idem_key: str | None = None) -> dict:
        require(actor, "mandate.confirm")
        req = {"draft_id": draft_id, "digit": digit, "call_ref": call_ref}

        def fn(s: Session) -> dict:
            d = s.get(MandateDraft, draft_id)
            if d is None:
                raise NotFound("draft not found")
            require_self(actor, d.maker_id)
            now = self.clock.now()
            if d.status != "PENDING":
                raise Conflict(f"draft already {d.status.lower()}")
            if now >= d.draft_expires_at:
                d.status = "EXPIRED"
                return {"draft_id": draft_id, "status": "EXPIRED"}
            if digit != "1":
                d.status = "CANCELLED"
                return {"draft_id": draft_id, "status": "CANCELLED", "next": "re-ask terms"}
            m = sign(Mandate(
                mandate_id=new_id("mnd"), maker_id=d.maker_id, design_class=d.design_class, qty=d.qty,
                ready_by=d.ready_by, floor_paise=d.floor_paise, expires_at=d.mandate_expires_at,
                signed_at=now, confirmation_ref=call_ref,
            ), self.key)
            s.add(MandateRecord(
                mandate_id=m.mandate_id, maker_id=m.maker_id, design_class=m.design_class, qty=m.qty,
                ready_by=m.ready_by, floor_paise=m.floor_paise, expires_at=m.expires_at, signed_at=m.signed_at,
                confirmation_ref=m.confirmation_ref, signature=m.signature,
            ))
            d.status, d.mandate_id = "CONFIRMED", m.mandate_id
            # The audit log gets a digest of the terms, never the floor itself.
            eventstore.append(s, f"mandate:{m.mandate_id}", "MANDATE_CONFIRMED", {
                "maker_id": m.maker_id, "design_class": m.design_class, "qty": m.qty,
                "ready_by": m.ready_by, "expires_at": m.expires_at, "call_ref": call_ref,
                "terms_sha256": hashlib.sha256(m.canonical_terms()).hexdigest(),
            }, actor.label, now, current_trace_id())
            secs = (now - d.created_at).total_seconds()
            self.metrics.mandate_completion_s.append(secs)
            self.track(s, "mandate_confirmed", seconds=secs, design_class=m.design_class)
            return {"draft_id": draft_id, "status": "CONFIRMED", "mandate_id": m.mandate_id}

        return self.run(actor, "mandate.confirm", idem_key, req, fn)

    def my_mandates(self, actor: Actor, maker_id: str) -> list[dict]:
        require(actor, "mandate.read_own")
        require_self(actor, maker_id)
        with self.tx() as s:
            committed = self.committed(s)
            rows = s.execute(select(MandateRecord).where(MandateRecord.maker_id == maker_id)
                             .order_by(MandateRecord.signed_at)).scalars()
            self.log_access(s, actor, maker_id, ["floor_paise"], "maker views own mandates")
            return [{
                "mandate_id": r.mandate_id, "design_class": r.design_class, "qty": r.qty,
                "committed_qty": committed.get(r.mandate_id, 0), "ready_by": r.ready_by.isoformat(),
                "floor_paise": r.floor_paise,  # visible to her only
                "expires_at": r.expires_at.isoformat(), "revoked": r.revoked,
            } for r in rows]

    def revoke_mandate(self, actor: Actor, mandate_id: str, reason: str = "", idem_key: str | None = None) -> dict:
        require(actor, "mandate.revoke")

        def fn(s: Session) -> dict:
            r = s.get(MandateRecord, mandate_id)
            if r is None:
                raise NotFound("mandate not found")
            require_self(actor, r.maker_id)
            for oid in self.orders_touching_mandate(s, mandate_id):
                v = self.order(s, oid)
                if v.state is OrderState.QUOTED:
                    self.move(s, v, OrderState.SOURCING, "MAKER_DECLINED",
                              {"maker_id": r.maker_id, "why": "mandate revoked"}, actor)
                elif v.state is not OrderState.SETTLED:
                    raise Conflict(f"mandate is committed to order {oid}; withdraw from that order instead")
            r.revoked, r.revoked_reason = True, reason
            eventstore.append(s, f"mandate:{mandate_id}", "MANDATE_REVOKED", {"reason": reason},
                              actor.label, self.clock.now(), current_trace_id())
            return {"mandate_id": mandate_id, "revoked": True}

        return self.run(actor, "mandate.revoke", idem_key, {"mandate_id": mandate_id, "reason": reason}, fn)
