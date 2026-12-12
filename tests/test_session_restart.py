"""A sign-in survives a server restart when (and only when) the database does.

A temporary SQLite file stands in for a permanent database here. The app itself still refuses
file databases; hosted persistence needs PostgreSQL.
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.payments_sandbox import SandboxPayments
from api.auth import Role
from db.models import Base
from services import FakeClock, Sangama
from services.identity import AuthError
from tests.helpers import KEY, T0, World

PHONE = "+919811110000"


def _server(sm, sms) -> Sangama:
    """A freshly started server process on the given database."""
    svc = Sangama(sm, KEY, SandboxPayments(), FakeClock(T0), sms=sms, jwt_secret=b"j" * 32)
    svc.buyer_phone_signup = True
    return svc


def _sign_in(svc: Sangama) -> dict:
    challenge = svc.request_otp(PHONE)
    code = svc.sms.last_to(PHONE).split()[2].rstrip(".")
    return svc.verify_otp(challenge["challenge_id"], code, PHONE)


def test_still_signed_in_and_named_after_a_restart(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'restart.db'}")
    Base.metadata.create_all(engine)
    sm = sessionmaker(bind=engine, expire_on_commit=False)
    sms = World().svc.sms
    first = _sign_in(_server(sm, sms))

    restarted = _server(sm, sms)
    again = restarted.refresh(first["refresh_token"])
    actor = restarted.actor_from_token(again["access_token"])
    assert actor.role is Role.BUYER and restarted.display_for(actor) == PHONE
    engine.dispose()


def test_the_in_memory_demo_forgets_every_sign_in():
    """Today's hosted demo: documents the limit that the permanent database removes."""
    w = World()
    w.svc.buyer_phone_signup = True
    tokens = _sign_in(w.svc)
    with pytest.raises(AuthError):
        World().svc.refresh(tokens["refresh_token"])


def test_a_maker_is_shown_by_name():
    w = World()
    w.add_maker("maker1")
    from tests.helpers import maker

    assert w.svc.display_for(maker("maker1")) == "Maker1"
