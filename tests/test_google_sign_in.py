"""Buyer "Sign in with Google": only buyers, only verified emails, only our client id."""

from __future__ import annotations

import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from services import OidcVerifier
from services.identity import AuthError
from tests.helpers import ADMIN, World

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
CLIENT_ID = "test.apps.googleusercontent.com"


class _Jwks:
    def get_signing_key_from_jwt(self, token):
        return type("K", (), {"key": KEY.public_key()})()


VERIFIER = OidcVerifier(("https://accounts.google.com", "accounts.google.com"), CLIENT_ID, jwk_client=_Jwks())


def _token(email: str, **over) -> str:
    now = int(time.time())
    claims = {"iss": "https://accounts.google.com", "aud": CLIENT_ID, "sub": "g1", "iat": now, "exp": now + 60,
              "email": email, "email_verified": True, **over}
    return jwt.encode(claims, KEY, algorithm="RS256")


def _actor(w, token):
    return w.svc.actor_from_token(w.svc.oidc_login(token, VERIFIER)["access_token"])


@pytest.mark.parametrize("issuer", ["https://accounts.google.com", "accounts.google.com"])
def test_new_buyer_then_the_same_account_again(issuer):
    w = World()
    first = _actor(w, _token("new.buyer@example.org", iss=issuer))
    again = _actor(w, _token("New.Buyer@example.org", iss=issuer))
    assert first.role.value == "buyer" and again.actor_id == first.actor_id


@pytest.mark.parametrize("role", ["admin", "coordinator", "system"])
def test_staff_accounts_are_refused(role):
    w = World()
    w.svc.create_staff_user(ADMIN, role, "staff@example.org", cluster="channapatna")
    with pytest.raises(AuthError):
        w.svc.oidc_login(_token("staff@example.org"), VERIFIER)


@pytest.mark.parametrize("bad", [dict(aud="someone-else"), dict(iss="https://evil.example"),
                                 dict(email_verified=False), dict(exp=int(time.time()) - 60)])
def test_bad_tokens_are_refused(bad):
    with pytest.raises(AuthError):
        World().svc.oidc_login(_token("x@example.org", **bad), VERIFIER)


def test_deactivated_buyer_is_refused():
    w = World()
    buyer = _actor(w, _token("gone@example.org"))
    w.svc.deactivate_user(ADMIN, buyer.actor_id)
    with pytest.raises(AuthError):
        w.svc.oidc_login(_token("gone@example.org"), VERIFIER)
