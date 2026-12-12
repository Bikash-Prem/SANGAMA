"""DPDP rights for buyers: export everything held about one buyer, and erase it on request."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from api.auth import Actor, require
from api.observability import current_trace_id
from common import crypto
from db import eventstore
from db.models import DataRequest, OrderProjection, OtpChallenge, RefreshToken, UserRecord
from services.base import ServiceBase, new_id
from services.errors import Conflict, NotFound
from services.identity import _normalise_login

CLOSED = ("SETTLED", "LAPSED")


class BuyersMixin(ServiceBase):
    def _buyer(self, s: Session, login: str) -> UserRecord:
        lh = crypto.lookup_hash(_normalise_login(login)[0])
        user = s.execute(select(UserRecord).where(UserRecord.login_hash == lh)).scalar_one_or_none()
        if user is None or user.role != "buyer":
            raise NotFound("no buyer account with that phone number or email")
        return user

    def _orders_of(self, s: Session, user_id: str) -> list[OrderProjection]:
        return list(s.execute(select(OrderProjection).where(OrderProjection.buyer_id == user_id)).scalars())

    def export_buyer(self, actor: Actor, login: str) -> dict:
        require(actor, "privacy.manage")
        with self.tx() as s:
            user = self._buyer(s, login)
            now = self.clock.now()
            # DataRequest.maker_id holds the id of the person the request is about; here a buyer's.
            s.add(DataRequest(request_id=new_id("dr"), maker_id=user.user_id, kind="EXPORT", status="DONE",
                              created_at=now, completed_at=now))
            orders = [{"order_id": o.order_id, "design_class": o.design_class, "qty": o.qty, "state": o.state,
                       "deadline": o.deadline.isoformat() if o.deadline else None,
                       "updated_at": o.updated_at.isoformat()} for o in self._orders_of(s, user.user_id)]
            return {"user_id": user.user_id, "exported_at": now.isoformat(),
                    "account": {"login": user.login_enc, "org": user.org, "created_at": user.created_at.isoformat(),
                                "active": user.active},
                    "orders": orders}

    def erase_buyer(self, actor: Actor, login: str, idem_key: str | None = None) -> dict:
        """Removes the login, organisation and sessions. Past orders stay under a random id, for the ledger."""
        require(actor, "privacy.manage")

        def fn(s: Session) -> dict:
            user = self._buyer(s, login)
            if any(o.state not in CLOSED for o in self._orders_of(s, user.user_id)):
                raise Conflict("this buyer has an order in progress; settle it or let it lapse first")
            now = self.clock.now()
            s.execute(delete(OtpChallenge).where(OtpChallenge.login_hash == user.login_hash))
            s.execute(delete(RefreshToken).where(RefreshToken.user_id == user.user_id))
            user.login_hash = f"erased:{user.user_id}"[:64]
            user.login_enc = ""
            user.org = ""
            user.active = False
            s.add(DataRequest(request_id=new_id("dr"), maker_id=user.user_id, kind="ERASE", status="DONE",
                              created_at=now, completed_at=now))
            eventstore.append(s, f"user:{user.user_id}", "BUYER_ERASED", {}, actor.label, now, current_trace_id())
            return {"user_id": user.user_id, "erased": True}

        return self.run(actor, "buyer.erase", idem_key, {"buyer": crypto.lookup_hash(_normalise_login(login)[0])}, fn)
