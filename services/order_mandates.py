"""Order mandates: each maker reviews, hears, signs or declines her share of an accepted order.

The existing approval of a line (``MAKER_APPROVED``) is not replaced. Signing a mandate performs that
approval, so the order's state machine and the guard in core/guard.py are untouched. What this module
adds is a permanent, versioned, verifiable record of exactly what she was shown and agreed to.

Who may see what:
  * the maker sees everything about her own mandate, including her own minimum price;
  * a coordinator or admin sees quantities, dates, status, hash and signature, but not her pay or her
    minimum (the same rule the order board already follows);
  * a buyer sees only a count and the dates, never a maker's identity, phone or money.
"""

from __future__ import annotations

import copy
import json
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, Role, require
from api.observability import current_trace_id
from core import order_mandate as om_rules
from core.lifecycle import OrderState
from core.mandates import verify
from core.order import OrderView
from db import eventstore
from db.models import ClusterRecord, MakerRecord, MandateRecord, OrderMandate, OrderMandateMessage, UserRecord
from services.base import ServiceBase, new_id, to_mandate
from services.errors import Conflict, Invalid, NotFound

S = OrderState
LIVE = ("SENT", "SIGNED")
SYSTEM = Actor(Role.SYSTEM, "order-mandates")
# Order events after which the set of mandates may need to change.
HOOK_TYPES = frozenset({"BUYER_ACCEPTED", "MAKER_APPROVED", "MAKER_DECLINED", "REPLAN_LINE_DECLINED",
                        "REPLAN_PROPOSED", "WITHDRAWN", "LOT_REPLACED", "ORDER_REVISED", "ORDER_SPLIT",
                        "LAPSED", "QUOTED", "QUOTE_REFUSED"})


class OrderMandatesMixin(ServiceBase):
    order_mandate_ttl = timedelta(hours=48)  # ASSUMED: an unsigned mandate expires after 48 h

    # ------------------------------------------------------------------ building the terms
    def _share_lines(self, v: OrderView, maker_id: str) -> list:
        return sorted((l for l in v.active_lines() if l.maker_id == maker_id), key=lambda l: l.line_id)

    def _ctx_lines(self, s: Session, v: OrderView, maker_id: str) -> list[om_rules.LineCtx]:
        now = self.clock.now()
        reserved = self.committed(s, exclude_order=v.order_id)
        out = []
        for l in self._share_lines(v, maker_id):
            rec = s.get(MandateRecord, l.mandate_id)
            if rec is None:
                raise NotFound("signed capacity not found")
            res = verify(to_mandate(rec), self.key, now)
            valid, why = res.ok and not rec.revoked, ("revoked" if rec.revoked else res.reason)
            out.append(om_rules.LineCtx(
                line_id=l.line_id, capacity_id=l.mandate_id, qty=l.qty, unit_pay_paise=l.unit_pay_paise,
                floor_paise=rec.floor_paise, capacity_qty=rec.qty, other_reserved=reserved.get(l.mandate_id, 0),
                ready_by=rec.ready_by, capacity_valid=valid, capacity_why="" if valid else why))
        return out

    def _check(self, s: Session, v: OrderView, maker_id: str) -> om_rules.Check:
        plan = v.active_lines()
        return om_rules.check_share(
            today=self.clock.now().date(), deadline=v.deadline, order_qty=v.qty, plan_qty=sum(l.qty for l in plan),
            line_ids_of_plan=[l.line_id for l in plan], lines=self._ctx_lines(s, v, maker_id))

    def _build(self, s: Session, v: OrderView, maker_id: str) -> tuple[dict, dict]:
        now = self.clock.now()
        ctx = self._ctx_lines(s, v, maker_id)
        design = self.design(s, v.design_class)
        cluster = s.get(ClusterRecord, self.cluster_of(s, v.design_class))
        qty = sum(c.qty for c in ctx)
        total = sum(c.qty * c.unit_pay_paise for c in ctx)
        ready_by = max(c.ready_by for c in ctx)
        caps = {c.capacity_id: c for c in ctx}
        signed_total = sum(c.capacity_qty for c in caps.values())
        reserved_other = sum(min(c.other_reserved, c.capacity_qty) for c in caps.values())
        terms = {
            "schema": om_rules.SCHEMA,
            "order": {
                "order_id": v.order_id, "design_class": v.design_class, "product": self.design_name(s, v.design_class),
                "spec": {str(k): (", ".join(map(str, val)) if isinstance(val, (list, tuple)) else str(val))
                     for k, val in sorted((design.attributes if design else {}).items())},
                "notes": v.notes, "order_qty": v.qty,
                # Accounts hold a login, not a name, so no first name is available. Place is the cluster.
                "buyer": {"first_name": "", "place": cluster.name if cluster else ""},
            },
            "share": {"qty": qty, "of": v.qty,
                      "lines": [{"line_id": c.line_id, "qty": c.qty, "unit_pay_paise": c.unit_pay_paise} for c in ctx]},
            "money": {"currency": "INR", "test_money": True, "total_paise": total,
                      "unit_min_paise": min(c.unit_pay_paise for c in ctx),
                      "unit_max_paise": max(c.unit_pay_paise for c in ctx),
                      "at_or_above_minimum": all(c.unit_pay_paise >= c.floor_paise for c in ctx)},
            "fee": {"fee_bps": v.fee_bps, "paid_by": "buyer", "taken_from_maker_price": False},
            "time": {"ready_by": ready_by.isoformat(), "deliver_by": v.deadline.isoformat(),
                     "start_by": max(now.date(), ready_by - timedelta(days=om_rules.START_LEAD_DAYS)).isoformat(),
                     "start_lead_days_assumed": om_rules.START_LEAD_DAYS},
            "payment": {"method": "TEST_MONEY", "when": "after the quality check",
                        "if_withdrawn": "Before work starts nothing is owed. After, the stages you finished are paid "
                                        "and another maker takes the rest. There is no penalty."},
            "quality": list(om_rules.QUALITY_CHECKLIST), "packaging": om_rules.PACKAGING,
            "contact": "Message the coordinator in the app, or use the call button on your job screen.",
            "capacity": {"signed_qty": signed_total, "reserved_by_other_orders": reserved_other, "this_share": qty,
                         "remaining_after": max(0, signed_total - reserved_other - qty)},
            "demo": {"signature": om_rules.LABEL_EN, "simulated": True},
        }
        private = {"floors": {c.line_id: c.floor_paise for c in ctx}}
        return terms, private

    # ------------------------------------------------------------------ audit and messages
    def _om_audit(self, s: Session, om: OrderMandate, type_: str, extra: dict | None = None, who: str = "") -> None:
        # The audit log gets the hash, never a pay figure or a minimum price.
        eventstore.append(s, f"omandate:{om.id}", type_, {
            "order_id": om.order_id, "maker_id": om.maker_id, "version": om.version, "status": om.status,
            "terms_hash": om.terms_hash, **(extra or {})}, who or SYSTEM.label, self.clock.now(), current_trace_id())
        s.info["wrote"] = True

    def _maker_user(self, s: Session, maker_id: str) -> str:
        u = s.execute(select(UserRecord).where(UserRecord.maker_id == maker_id)).scalar_one_or_none()
        return u.user_id if u else maker_id

    def _tell_staff(self, s: Session, v: OrderView, kind: str, text: str) -> None:
        self._notify_staff(s, self.cluster_of(s, v.design_class), kind, text, f"/coordinator/orders/{v.order_id}")  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ lifecycle: issue, reconcile, expire
    def _live(self, s: Session, order_id: str) -> list[OrderMandate]:
        return list(s.execute(select(OrderMandate).where(
            OrderMandate.order_id == order_id, OrderMandate.status.in_(LIVE))).scalars())

    def _next_version(self, s: Session, order_id: str, maker_id: str) -> int:
        last = s.execute(select(OrderMandate.version).where(
            OrderMandate.order_id == order_id, OrderMandate.maker_id == maker_id)
            .order_by(OrderMandate.version.desc()).limit(1)).scalar()
        return (last or 0) + 1

    def _create_mandate(self, s: Session, v: OrderView, maker_id: str, who: str) -> OrderMandate | None:
        """Create (and send) a mandate if the guard for mandates allows it. Otherwise tell the coordinator why."""
        chk = self._check(s, v, maker_id)
        if not chk.ok:
            why = "; ".join(r.public_en for r in chk.reasons)
            eventstore.append(s, f"omandate-order:{v.order_id}", "ORDER_MANDATE_REFUSED",
                              {"maker_id": maker_id, "codes": [r.code for r in chk.reasons]},
                              who, self.clock.now(), current_trace_id())
            self._tell_staff(s, v, "mandate_refused", f"A mandate for {v.order_id} was not issued: {why}")
            return None
        terms, private = self._build(s, v, maker_id)
        now = self.clock.now()
        om = OrderMandate(
            id=new_id("om"), order_id=v.order_id, maker_id=maker_id, version=self._next_version(s, v.order_id, maker_id),
            status="SENT", terms_json=terms, private_enc=json.dumps(private, sort_keys=True),
            terms_hash=om_rules.terms_hash(terms, private), created_by=who, created_at=now,
            expires_at=now + self.order_mandate_ttl)
        s.add(om)
        s.flush()
        self._om_audit(s, om, "ORDER_MANDATE_SENT", {"expires_at": om.expires_at.isoformat()}, who)
        self.notify(s, self._maker_user(s, maker_id), "mandate_sent",  # type: ignore[attr-defined]
                    f"Order {v.order_id}: please read and sign your mandate.", "/maker")
        return om

    def _after_order_event(self, s: Session, v: OrderView, type_: str, data: dict, actor: Actor) -> None:
        if type_ not in HOOK_TYPES:
            return
        who = actor.label
        for om in self._live(s, v.order_id):
            terms = om.terms_json
            mine = {x["line_id"]: (x["qty"], x["unit_pay_paise"]) for x in terms["share"]["lines"]}
            cur = {l.line_id: (l.qty, l.unit_pay_paise) for l in self._share_lines(v, om.maker_id)}
            note, new = "", None
            if v.state is S.LAPSED:
                new, note = ("EXPIRED", "the order lapsed") if om.status == "SENT" else ("SUPERSEDED", "the order lapsed")
            elif cur != mine:
                if om.status == "SIGNED" and type_ in ("WITHDRAWN", "LOT_REPLACED") and data.get("maker_id") == om.maker_id:
                    new, note = "WITHDRAWN", "the maker withdrew from the order"
                else:
                    new, note = "SUPERSEDED", "the plan for this order changed"
            elif om.status == "SENT" and type_ == "MAKER_APPROVED" and data.get("maker_id") == om.maker_id:
                new, note = "SUPERSEDED", "approved by phone; no mandate was signed"
            if new:
                om.status, om.status_note = new, note
                self._om_audit(s, om, f"ORDER_MANDATE_{new}", {"why": note}, who)
                kind = {"WITHDRAWN": "mandate_withdrawn", "EXPIRED": "mandate_expired"}.get(new, "mandate_changed")
                self.notify(s, self._maker_user(s, om.maker_id), kind,  # type: ignore[attr-defined]
                            f"Order {v.order_id}: your mandate is now {new.lower()} ({note}).", "/maker")
                if new in ("WITHDRAWN", "EXPIRED"):
                    self._tell_staff(s, v, kind, f"Order {v.order_id}: a maker's mandate is {new.lower()} ({note}).")
        if v.buyer_accepted and v.state in (S.QUOTED, S.RE_PLANNING):
            have = {m.maker_id for m in self._live(s, v.order_id)}
            for maker_id in sorted({l.maker_id for l in v.active_lines() if not l.approved}):
                if maker_id not in have:
                    self._create_mandate(s, v, maker_id, who)

    def expire_order_mandates(self, s: Session, now) -> list[str]:
        """Job: an unsigned mandate past its time becomes EXPIRED and the coordinator is told."""
        done = []
        for om in s.execute(select(OrderMandate).where(OrderMandate.status == "SENT",
                                                       OrderMandate.expires_at <= now)).scalars():
            om.status, om.status_note = "EXPIRED", "not signed in time"
            self._om_audit(s, om, "ORDER_MANDATE_EXPIRED", {"why": om.status_note})
            self.notify(s, self._maker_user(s, om.maker_id), "mandate_expired",  # type: ignore[attr-defined]
                        f"Order {om.order_id}: your mandate was not signed in time and has expired.", "/maker")
            try:
                v = self.order(s, om.order_id)
                self._tell_staff(s, v, "mandate_expired", f"Order {om.order_id}: a maker did not sign in time.")
            except NotFound:
                pass
            done.append(om.id)
        return done

    # ------------------------------------------------------------------ views
    def _redact(self, terms: dict) -> dict:
        """What staff and buyers get: no pay, no minimum price, no capacity."""
        t = copy.deepcopy(terms)
        t.pop("money", None)
        t.pop("capacity", None)
        t["fee"].pop("taken_from_maker_price", None)
        t["payment"] = {"method": t["payment"]["method"], "when": t["payment"]["when"]}
        for line in t["share"]["lines"]:
            line.pop("unit_pay_paise", None)
        t["redacted"] = "the maker's pay and minimum price are private"
        return t

    def _summary(self, om: OrderMandate) -> dict:
        t = om.terms_json
        return {"id": om.id, "order_id": om.order_id, "version": om.version, "status": om.status,
                "product": t["order"]["product"], "qty": t["share"]["qty"], "of": t["share"]["of"],
                "ready_by": t["time"]["ready_by"], "deliver_by": t["time"]["deliver_by"],
                "expires_at": om.expires_at.isoformat(), "signed_at": om.signed_at.isoformat() if om.signed_at else None,
                "status_note": om.status_note}

    def _full(self, om: OrderMandate, own: bool) -> dict:
        t = copy.deepcopy(om.terms_json) if own else self._redact(om.terms_json)
        if own:
            floors = json.loads(om.private_enc)["floors"]
            t["money"]["min_paise_per_line"] = floors
        return {**self._summary(om), "terms": t, "terms_hash": om.terms_hash, "maker_id": om.maker_id,
                "signature_method": om.signature_method, "signature_label": om_rules.LABEL_EN if om.signature else "",
                "signature_label_kn": om_rules.LABEL_KN if om.signature else "",
                "declined_reason": om.declined_reason, "read_back_heard": om.readback_at is not None}

    def _mine(self, s: Session, actor: Actor, mandate_id: str) -> OrderMandate:
        om = s.get(OrderMandate, mandate_id)
        if om is None or actor.actor_id != om.maker_id:
            raise NotFound("no such mandate")  # another maker's id must not confirm it exists
        return om

    def _staff_or_own(self, s: Session, actor: Actor, mandate_id: str) -> tuple[OrderMandate, bool]:
        om = s.get(OrderMandate, mandate_id)
        if om is None:
            raise NotFound("no such mandate")
        if actor.role is Role.MAKER:
            if actor.actor_id != om.maker_id:
                raise NotFound("no such mandate")
            return om, True
        require(actor, "omandate.read_staff")
        self.order(s, om.order_id, actor)  # a coordinator outside the cluster gets "not found"
        return om, False

    def my_order_mandates(self, actor: Actor) -> dict:
        require(actor, "omandate.read_own")
        with self.tx() as s:
            rows = s.execute(select(OrderMandate).where(OrderMandate.maker_id == actor.actor_id)
                             .order_by(OrderMandate.created_at.desc()).limit(100)).scalars()
            return {"items": [self._summary(r) for r in rows]}

    def order_mandate(self, actor: Actor, mandate_id: str) -> dict:
        with self.tx() as s:
            om, own = self._staff_or_own(s, actor, mandate_id)
            return self._full(om, own)

    def order_mandates_of_order(self, actor: Actor, order_id: str) -> dict:
        """Coordinator or admin: every version for the order. A buyer: only a count and the dates."""
        with self.tx() as s:
            if actor.role is Role.BUYER:
                require(actor, "omandate.read_buyer")
                v = self.order(s, order_id, actor)
                if v.buyer_id != actor.actor_id:
                    raise NotFound(f"order {order_id} not found")
                rows = [m for m in s.execute(select(OrderMandate).where(OrderMandate.order_id == order_id)).scalars()
                        if m.status in LIVE]
                return {"order_id": order_id, "makers": len(rows),
                        "signed": sum(1 for m in rows if m.status == "SIGNED"),
                        "waiting": sum(1 for m in rows if m.status == "SENT"),
                        "deliver_by": v.deadline.isoformat() if v.deadline else None}
            require(actor, "omandate.read_staff")
            self.order(s, order_id, actor)
            rows = s.execute(select(OrderMandate).where(OrderMandate.order_id == order_id)
                             .order_by(OrderMandate.maker_id, OrderMandate.version)).scalars()
            return {"items": [{**self._summary(r), "maker_id": r.maker_id, "terms_hash": r.terms_hash} for r in rows]}

    def check_order_mandate(self, actor: Actor, mandate_id: str) -> dict:
        """Run the guard for mandates now, without changing anything. Reasons use plain words."""
        with self.tx() as s:
            om, own = self._staff_or_own(s, actor, mandate_id)
            if om.status != "SENT":
                return {"ok": om.status == "SIGNED", "status": om.status, "reasons": []}
            v = self.order(s, om.order_id)
            chk = self._check(s, v, om.maker_id)
            return {"ok": chk.ok, "status": om.status, "reasons": [
                {"code": r.code, "en": r.en if own else r.public_en, "kn": r.kn if own else r.public_kn}
                for r in chk.reasons]}

    def read_back(self, actor: Actor, mandate_id: str, lang: str = "kn") -> dict:
        require(actor, "omandate.sign")
        if lang not in ("kn", "en"):
            raise Invalid("language must be kn or en")
        with self.tx() as s:
            om = self._mine(s, actor, mandate_id)
            if om.status != "SENT":
                raise Conflict(f"this mandate is {om.status.lower()}; nothing to read back")
            code = om_rules.confirm_code(self.key, om.id, om.terms_hash)
            om.readback_at = self.clock.now()
            self._om_audit(s, om, "ORDER_MANDATE_READBACK", {"lang": lang}, actor.label)
            return {"mandate_id": om.id, "lang": lang, "text": om_rules.read_back(om.terms_json, code, lang),
                    "label": om_rules.LABEL_KN if lang == "kn" else om_rules.LABEL_EN}

    # ------------------------------------------------------------------ actions
    def sign_order_mandate(self, actor: Actor, mandate_id: str, code: str, idem_key: str | None = None) -> dict:
        require(actor, "omandate.sign")

        def fn(s: Session) -> dict:
            om = self._mine(s, actor, mandate_id)
            now = self.clock.now()
            if om.status != "SENT":
                raise Conflict(f"this mandate is {om.status.lower()} and cannot be signed")
            if now >= om.expires_at:
                raise Conflict("this mandate has expired; ask the coordinator to send it again")
            if om.readback_at is None:
                raise Conflict("listen to the read-back first; the code is at the end of it")
            if om_rules.terms_hash(om.terms_json, json.loads(om.private_enc)) != om.terms_hash:
                raise Conflict("the stored terms do not match their hash; ask the coordinator")
            if not code or code.strip() != om_rules.confirm_code(self.key, om.id, om.terms_hash):
                raise Conflict("that code is not right; listen to the end of the read-back")
            v = self.order(s, om.order_id)
            if v.state not in (S.QUOTED, S.RE_PLANNING):
                raise Conflict(f"the order is {v.state.value.lower()}; this mandate can no longer be signed")
            mine = {x["line_id"]: (x["qty"], x["unit_pay_paise"]) for x in om.terms_json["share"]["lines"]}
            if {l.line_id: (l.qty, l.unit_pay_paise) for l in self._share_lines(v, om.maker_id)} != mine:
                raise Conflict("the plan for this order changed; ask the coordinator for a new mandate")
            chk = self._check(s, v, om.maker_id)  # the guard for mandates, again, with fresh data
            if not chk.ok:
                raise Conflict(" ".join(r.en for r in chk.reasons))
            om.signed_at = now
            om.signature_method = om_rules.SIGNATURE_METHOD
            om.signature = om_rules.signature(self.key, om.id, om.maker_id, om.terms_hash, now.isoformat(),
                                              om.signature_method)
            om.status = "SIGNED"
            s.flush()
            self._om_audit(s, om, "ORDER_MANDATE_SIGNED", {"method": om.signature_method, "signed_at": now.isoformat(),
                                                           "label": om_rules.LABEL_EN}, actor.label)
            self._approve(s, om.order_id, om.maker_id, actor)  # signing is her approval of the line
            self._tell_staff(s, v, "mandate_signed", f"Order {v.order_id}: a maker signed her mandate.")
            self.notify(s, self._maker_user(s, om.maker_id), "mandate_signed",  # type: ignore[attr-defined]
                        f"Order {v.order_id}: you signed your mandate (demo signature).", "/maker")
            return {"mandate_id": om.id, "status": "SIGNED", "signed_at": now.isoformat(),
                    "label": om_rules.LABEL_EN, "order_state": self.order(s, om.order_id).state.value}

        return self.run(actor, "omandate.sign", idem_key, {"mandate_id": mandate_id, "code": code}, fn)

    def decline_order_mandate(self, actor: Actor, mandate_id: str, reason: str, idem_key: str | None = None) -> dict:
        require(actor, "omandate.sign")
        if reason not in om_rules.DECLINE_REASONS:
            raise Invalid(f"choose a reason: {', '.join(om_rules.DECLINE_REASONS)}")

        def fn(s: Session) -> dict:
            om = self._mine(s, actor, mandate_id)
            if om.status != "SENT":
                raise Conflict(f"this mandate is {om.status.lower()} and cannot be declined")
            om.status, om.declined_reason, om.status_note = "DECLINED", reason, "declined by the maker"
            self._om_audit(s, om, "ORDER_MANDATE_DECLINED", {"reason": reason}, actor.label)
            self._decline(s, om.order_id, om.maker_id, actor)  # the order goes back to sourcing, as before
            v = self.order(s, om.order_id)
            self._tell_staff(s, v, "mandate_declined", f"Order {v.order_id}: a maker declined her share "
                                                      f"({om_rules.DECLINE_REASONS[reason][0].lower()}).")
            return {"mandate_id": om.id, "status": "DECLINED", "order_state": v.state.value}

        return self.run(actor, "omandate.decline", idem_key, {"mandate_id": mandate_id, "reason": reason}, fn)

    def ask_order_mandate_question(self, actor: Actor, mandate_id: str, text: str, idem_key: str | None = None) -> dict:
        require(actor, "omandate.sign")
        text = (text or "").strip()
        if not 1 <= len(text) <= 500:
            raise Invalid("write a question of 1 to 500 characters")

        def fn(s: Session) -> dict:
            om = self._mine(s, actor, mandate_id)
            s.add(OrderMandateMessage(mandate_id=om.id, sender=actor.label, text=text, created_at=self.clock.now()))
            self._om_audit(s, om, "ORDER_MANDATE_QUESTION", {"length": len(text)}, actor.label)
            v = self.order(s, om.order_id)
            self._tell_staff(s, v, "mandate_question", f"Order {v.order_id}: a maker asks: {text[:200]}")
            return {"mandate_id": om.id, "sent": True}

        return self.run(actor, "omandate.question", idem_key, {"mandate_id": mandate_id, "text": text}, fn)

    def withdraw_order_mandate(self, actor: Actor, mandate_id: str, idem_key: str | None = None) -> dict:
        """She withdraws from a signed share. The order re-plans through the existing path."""
        require(actor, "omandate.sign")

        def fn(s: Session) -> dict:
            om = self._mine(s, actor, mandate_id)
            if om.status != "SIGNED":
                raise Conflict(f"this mandate is {om.status.lower()}; only a signed one can be withdrawn")
            return self._withdraw(s, om.order_id, om.maker_id, actor) | {"mandate_id": om.id}

        return self.run(actor, "omandate.withdraw", idem_key, {"mandate_id": mandate_id}, fn)

    def issue_order_mandate(self, actor: Actor, order_id: str, maker_id: str, idem_key: str | None = None) -> dict:
        """Coordinator: send a mandate again (after it expired, or to refresh the time). A signed one is never
        replaced; its terms are permanent. To change numbers the coordinator quotes again, through the guard."""
        require(actor, "omandate.issue")

        def fn(s: Session) -> dict:
            v = self.order(s, order_id, actor)
            if not (v.buyer_accepted and v.state in (S.QUOTED, S.RE_PLANNING)):
                raise Conflict("mandates are sent once the buyer has accepted the quote")
            if not any(l.maker_id == maker_id and not l.approved for l in v.active_lines()):
                raise Conflict("this maker has nothing waiting for a mandate on this order")
            for old in self._live(s, order_id):
                if old.maker_id == maker_id:
                    if old.status == "SIGNED":
                        raise Conflict("this mandate is signed and permanent")
                    old.status, old.status_note = "SUPERSEDED", "sent again by the coordinator"
                    self._om_audit(s, old, "ORDER_MANDATE_SUPERSEDED", {"why": old.status_note}, actor.label)
            made = self._create_mandate(s, v, maker_id, actor.label)
            if made is None:
                raise Conflict("the guard for mandates refused; see the reasons in the order's notifications")
            return {"mandate_id": made.id, "version": made.version, "status": made.status}

        return self.run(actor, "omandate.issue", idem_key, {"order_id": order_id, "maker_id": maker_id}, fn)

    def verify_order_mandate(self, actor: Actor, mandate_id: str) -> dict:
        """Recompute the hash from what is stored and check the signature."""
        with self.tx() as s:
            om, _own = self._staff_or_own(s, actor, mandate_id)
            unchanged = om_rules.terms_hash(om.terms_json, json.loads(om.private_enc)) == om.terms_hash
            sig = bool(om.signature) and om_rules.signature_ok(
                self.key, om.id, om.maker_id, om.terms_hash, om.signed_at.isoformat(), om.signature_method, om.signature)
            ok = unchanged and (sig or not om.signature)
            msg = ("Terms unchanged since signing." if om.signature else "Terms unchanged since sending.") if ok else \
                  "WARNING: the stored terms or signature do not match. Do not rely on this mandate."
            return {"mandate_id": om.id, "status": om.status, "terms_unchanged": unchanged,
                    "signature_valid": sig if om.signature else None, "ok": ok, "message": msg,
                    "label": om_rules.LABEL_EN if om.signature else ""}

    def order_mandate_pdf(self, actor: Actor, mandate_id: str) -> bytes:
        """The PDF of one mandate for the maker it belongs to, or for staff (without pay, minimum prices or capacity)."""
        from core import order_mandate_pdf

        with self.tx() as s:
            om, own = self._staff_or_own(s, actor, mandate_id)
            return order_mandate_pdf.build(self._full(om, own))

