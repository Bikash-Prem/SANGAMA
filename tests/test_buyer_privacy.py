"""Buyer export and erasure, and who may issue a quote."""

from __future__ import annotations

import pytest

from api.auth import Actor, Forbidden, Role
from services.errors import Conflict, NotFound
from services.identity import AuthError
from tests.helpers import ADMIN, BUYER, DEADLINE, DESIGN, World, maker

PHONE = "+919811114444"


def _buyer(w: World) -> tuple[Actor, dict]:
    w.svc.buyer_phone_signup = True
    ch = w.svc.request_otp(PHONE)
    tokens = w.svc.verify_otp(ch["challenge_id"], w.svc.sms.last_to(PHONE).split()[2].rstrip("."), PHONE)
    return w.svc.actor_from_token(tokens["access_token"]), tokens


def test_export_holds_the_account_and_only_their_orders():
    w = World()
    buyer, _ = _buyer(w)
    mine = w.svc.request_order(buyer, DESIGN, 50, DEADLINE, 7, idem_key="mine")["order_id"]
    w.svc.request_order(BUYER, DESIGN, 60, DEADLINE, 7, idem_key="theirs")
    data = w.svc.export_buyer(ADMIN, PHONE)
    assert data["account"]["login"] == PHONE
    assert [o["order_id"] for o in data["orders"]] == [mine]


def test_erasure_removes_the_login_and_ends_the_session():
    w = World()
    buyer, tokens = _buyer(w)
    assert w.svc.erase_buyer(ADMIN, PHONE, idem_key="e1")["erased"]
    assert w.svc.display_for(buyer) == ""
    with pytest.raises(AuthError):
        w.svc.refresh(tokens["refresh_token"])
    with pytest.raises(NotFound):
        w.svc.export_buyer(ADMIN, PHONE)


def test_erasure_waits_for_open_orders():
    w = World()
    buyer, _ = _buyer(w)
    w.svc.request_order(buyer, DESIGN, 50, DEADLINE, 7, idem_key="open")
    with pytest.raises(Conflict):
        w.svc.erase_buyer(ADMIN, PHONE, idem_key="e2")


@pytest.mark.parametrize("role", [Role.BUYER, Role.MAKER, Role.COORDINATOR])
def test_only_an_admin_handles_privacy_requests(role):
    w = World()
    _buyer(w)
    for call in (w.svc.export_buyer, w.svc.erase_buyer):
        with pytest.raises(Forbidden):
            call(Actor(role, "x"), PHONE)


@pytest.mark.parametrize("actor", [BUYER, maker("maker1"), ADMIN])
def test_only_a_coordinator_or_the_system_issues_a_quote(actor):
    w = World()
    w.makers(5)
    oid = w.order()
    with pytest.raises(Forbidden):
        w.svc.quote(actor, oid, 10_000_000, idem_key="q")
