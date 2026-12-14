"""Identity: phone OTP for makers, email OTP (or OIDC) for buyers, staff accounts by admin.

Tokens: short-lived JWT access tokens (HS256, 15 min default) and opaque rotating
refresh tokens stored only as SHA-256 hashes. Presenting an already-rotated
refresh token is treated as theft: the whole token family is revoked.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import jwt
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from adapters.http import AdapterError
from adapters.sms import SmsPort
from api.auth import Actor, Forbidden, Role, require
from common import crypto
from db.models import MakerRecord, OtpChallenge, RefreshToken, UserRecord
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound, Unavailable

log = logging.getLogger("sangama")

OTP_TTL = timedelta(minutes=5)
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_LIMIT = 5  # per login per OTP_TTL window
JWT_ALG = "HS256"


class SmsUnavailable(Unavailable):
    code = "sms_unavailable"


class AuthError(Forbidden):
    pass


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    expires_in: int
    role: str

    def as_dict(self) -> dict:
        return {"access_token": self.access_token, "refresh_token": self.refresh_token,
                "token_type": "Bearer",  # nosec B105 - OAuth token type name, not a secret
                "expires_in": self.expires_in, "role": self.role}


def _sha(v: str) -> str:
    return hashlib.sha256(v.encode()).hexdigest()


def _normalise_login(login: str) -> tuple[str, str]:
    """Returns (normalised, kind) where kind is 'phone' or 'email'."""
    if "@" in login:
        e = login.strip().lower()
        if len(e) > 254 or e.count("@") != 1 or "." not in e.split("@")[1]:
            raise Invalid("not a valid email address")
        return e, "email"
    try:
        return crypto.normalise_phone(login), "phone"
    except ValueError as exc:
        raise Invalid(str(exc)) from exc


class IdentityMixin(ServiceBase):
    sms: SmsPort
    jwt_secret: bytes
    access_ttl_s: int = 900
    refresh_ttl_s: int = 30 * 24 * 3600
    # Hosted demo only: {normalised phone: fixed code from the environment}. Empty everywhere else.
    demo_logins: dict[str, str] = {}

    def configure_identity(self, sms: SmsPort, jwt_secret: bytes, access_ttl_s: int = 900,
                           refresh_ttl_s: int = 30 * 24 * 3600) -> None:
        if len(jwt_secret) < 32:
            raise ValueError("JWT secret must be at least 32 bytes")
        self.sms, self.jwt_secret = sms, jwt_secret
        self.access_ttl_s, self.refresh_ttl_s = access_ttl_s, refresh_ttl_s

    # ---------------------------------------------------------------- OTP
    def request_otp(self, login: str) -> dict:
        """Always answers the same way, whether or not the login exists (no account enumeration)."""
        norm, kind = _normalise_login(login)
        if kind == "email" and not getattr(self.sms, "delivers_email", False):
            raise Invalid("this deployment sends sign-in codes by SMS: enter your phone number")
        if kind == "phone" and not getattr(self.sms, "delivers_sms", True) and norm not in self.demo_logins:
            raise Invalid("this deployment sends sign-in codes by email: enter your email address")
        lh = crypto.lookup_hash(norm)
        now = self.clock.now()
        with self.tx() as s:
            recent = s.execute(select(OtpChallenge).where(OtpChallenge.login_hash == lh,
                                                          OtpChallenge.expires_at > now)).scalars().all()
            if len(recent) >= OTP_RESEND_LIMIT:
                raise Conflict("too many codes requested; wait a few minutes")
            demo_code = self.demo_logins.get(norm) if kind == "phone" else None
            code = demo_code or f"{secrets.randbelow(10**6):06d}"
            cid = new_id("otp")
            s.add(OtpChallenge(challenge_id=cid, login_hash=lh, code_hash=self._code_hash(cid, code),
                               expires_at=now + OTP_TTL))
        if demo_code:
            # Demo sign-in for an explicitly configured phone: the code is already known to its owner,
            # so nothing is sent (and the code is never logged). Expiry, attempt limit and one-time use
            # still apply through the challenge above.
            return {"challenge_id": cid, "expires_in": int(OTP_TTL.total_seconds()), "channel": kind}
        # Delivered by SMS for phones; for email the same port stands in for the mailer (mock).
        try:
            self.sms.send(norm, f"SANGAMA code {code}. Valid 5 minutes. Do not share it.", idempotency_key=cid)
        except AdapterError as e:
            # Nothing was delivered: drop the challenge so it does not count against the resend limit,
            # and tell the caller to retry without exposing provider details.
            log.warning("otp delivery failed", extra={"fields": {"challenge_id": cid, "error": str(e)[:200]}})
            with self.tx() as s:
                s.execute(delete(OtpChallenge).where(OtpChallenge.challenge_id == cid))
            raise SmsUnavailable("could not send the code right now; try again in a minute") from None
        return {"challenge_id": cid, "expires_in": int(OTP_TTL.total_seconds()), "channel": kind}

    def _code_hash(self, challenge_id: str, code: str) -> str:
        return hmac.new(self.jwt_secret, f"{challenge_id}:{code}".encode(), hashlib.sha256).hexdigest()

    def verify_otp(self, challenge_id: str, code: str, login: str) -> dict:
        norm, kind = _normalise_login(login)
        lh = crypto.lookup_hash(norm)
        now = self.clock.now()
        with self.tx() as s:
            ch = s.get(OtpChallenge, challenge_id)
            if ch is None or ch.login_hash != lh or ch.used or ch.expires_at <= now:
                raise AuthError("code is invalid or expired")
            if ch.attempts >= OTP_MAX_ATTEMPTS:
                raise AuthError("too many attempts; request a new code")
            ch.attempts += 1
            if not hmac.compare_digest(ch.code_hash, self._code_hash(challenge_id, code.strip())):
                s.commit()  # keep the attempt count even though we refuse
                raise AuthError("code is invalid or expired")
            ch.used = True
            user = s.execute(select(UserRecord).where(UserRecord.login_hash == lh)).scalar_one_or_none()
            if user is None:
                user = self._first_login(s, norm, kind, lh)
            if not user.active:
                raise AuthError("account is disabled")
            return self._issue(s, user).as_dict()

    def _first_login(self, s: Session, norm: str, kind: str, lh: str) -> UserRecord:
        """Makers are matched to their registered phone; buyers self-register by email."""
        if kind == "phone":
            maker = s.execute(select(MakerRecord).where(MakerRecord.phone_hash == lh)).scalar_one_or_none()
            if (maker is None or maker.erased_at) and getattr(self, "buyer_phone_signup", False):
                # Deployments that sign buyers in by SMS: a phone that is no maker's becomes a buyer.
                u = UserRecord(user_id=new_id("buy"), role="buyer", login_hash=lh, login_enc=norm,
                               created_at=self.clock.now())
                s.add(u)
                s.flush()
                return u
            if maker is None or maker.erased_at:
                raise AuthError("this phone is not registered with a cluster coordinator")
            u = UserRecord(user_id=maker.maker_id, role="maker", login_hash=lh, login_enc=norm,
                           maker_id=maker.maker_id, cluster=maker.cluster, created_at=self.clock.now())
        else:
            u = UserRecord(user_id=new_id("buy"), role="buyer", login_hash=lh, login_enc=norm,
                           created_at=self.clock.now())
        s.add(u)
        s.flush()
        return u

    # ---------------------------------------------------------------- tokens
    def _issue(self, s: Session, user: UserRecord, family: str | None = None) -> TokenPair:
        now = self.clock.now()
        claims = {"sub": user.user_id, "role": user.role, "cluster": user.cluster, "maker_id": user.maker_id,
                  "iat": int(now.timestamp()), "exp": int(now.timestamp()) + self.access_ttl_s,
                  "jti": uuid.uuid4().hex, "iss": "sangama"}
        access = jwt.encode(claims, self.jwt_secret, algorithm=JWT_ALG)
        refresh = secrets.token_urlsafe(32)
        s.add(RefreshToken(token_hash=_sha(refresh), user_id=user.user_id, family_id=family or uuid.uuid4().hex,
                           expires_at=now + timedelta(seconds=self.refresh_ttl_s)))
        return TokenPair(access, refresh, self.access_ttl_s, user.role)

    def refresh(self, refresh_token: str) -> dict:
        now = self.clock.now()
        with self.tx() as s:
            rt = s.get(RefreshToken, _sha(refresh_token))
            if rt is None or rt.revoked or rt.expires_at <= now:
                raise AuthError("refresh token invalid")
            if rt.rotated:
                # Reuse of a rotated token: assume theft, revoke the whole family.
                s.execute(update(RefreshToken).where(RefreshToken.family_id == rt.family_id).values(revoked=True))
                s.commit()
                raise AuthError("refresh token reuse detected; please sign in again")
            rt.rotated = True
            user = s.get(UserRecord, rt.user_id)
            if user is None or not user.active:
                raise AuthError("account is disabled")
            return self._issue(s, user, family=rt.family_id).as_dict()

    def logout(self, refresh_token: str) -> dict:
        with self.tx() as s:
            rt = s.get(RefreshToken, _sha(refresh_token))
            if rt is not None:
                s.execute(update(RefreshToken).where(RefreshToken.family_id == rt.family_id).values(revoked=True))
        return {"ok": True}

    def actor_from_token(self, token: str) -> Actor:
        try:
            # Signature, algorithm and issuer by PyJWT; time checks against the service clock
            # (injectable for tests and simulations), with 30 s leeway for clock skew.
            claims = jwt.decode(token, self.jwt_secret, algorithms=[JWT_ALG], issuer="sangama",
                                options={"require": ["exp", "iat", "sub", "role"],
                                         "verify_exp": False, "verify_iat": False})
        except jwt.PyJWTError as exc:
            raise AuthError("access token invalid or expired") from exc
        now = self.clock.now().timestamp()
        if not (claims["iat"] - 30 <= now < claims["exp"] + 30):
            raise AuthError("access token invalid or expired")
        role = Role(claims["role"])
        actor_id = claims.get("maker_id") if role is Role.MAKER else claims["sub"]
        return Actor(role, actor_id, claims.get("cluster"))

    # ---------------------------------------------------------------- staff & OIDC
    def create_staff_user(self, actor: Actor | None, role: str, login: str, cluster: str | None = None,
                          org: str = "") -> dict:
        """Admins create coordinators, admins and system accounts. ``actor=None`` = bootstrap CLI."""
        if actor is not None:
            require(actor, "admin.users")
        if role not in ("coordinator", "admin", "system", "buyer"):
            raise Invalid("staff role must be coordinator, admin, system or buyer")
        if role == "coordinator" and not cluster:
            raise Invalid("a coordinator belongs to one cluster")
        norm, _ = _normalise_login(login)
        lh = crypto.lookup_hash(norm)
        with self.tx() as s:
            if s.execute(select(UserRecord).where(UserRecord.login_hash == lh)).first():
                raise Conflict("login already exists")
            uid = new_id(role[:3])
            s.add(UserRecord(user_id=uid, role=role, login_hash=lh, login_enc=norm, cluster=cluster, org=org,
                             created_at=self.clock.now()))
            return {"user_id": uid, "role": role, "cluster": cluster}

    def oidc_login(self, id_token: str, verifier: Any) -> dict:
        """Buyer SSO: verify the IdP's ID token (signature, iss, aud, exp), then issue our tokens."""
        claims = verifier.verify(id_token)
        email = claims.get("email")
        if not email or not claims.get("email_verified", False):
            raise AuthError("the identity provider did not supply a verified email")
        norm, _ = _normalise_login(email)
        lh = crypto.lookup_hash(norm)
        with self.tx() as s:
            user = s.execute(select(UserRecord).where(UserRecord.login_hash == lh)).scalar_one_or_none()
            if user is None:
                user = UserRecord(user_id=new_id("buy"), role="buyer", login_hash=lh, login_enc=norm,
                                  org=str(claims.get("hd", "")), created_at=self.clock.now())
                s.add(user)
                s.flush()
            if user.role != "buyer":
                # Staff and makers never get their role through a third-party identity provider.
                raise AuthError("this account cannot use Google sign-in; sign in with your phone")
            if not user.active:
                raise AuthError("account is disabled")
            return self._issue(s, user).as_dict()

    def display_for(self, actor: Actor) -> str | None:
        """What to call the signed-in person: a maker's name, otherwise their own login."""
        with self.tx() as s:
            if actor.role is Role.MAKER:
                maker = s.get(MakerRecord, actor.actor_id)
                return maker.display_name if maker and not maker.erased_at else None
            user = s.get(UserRecord, actor.actor_id)
            return user.login_enc if user else None

    def deactivate_user(self, actor: Actor, user_id: str) -> dict:
        require(actor, "admin.users")
        with self.tx() as s:
            u = s.get(UserRecord, user_id)
            if u is None:
                raise NotFound("user not found")
            u.active = False
            s.execute(update(RefreshToken).where(RefreshToken.user_id == user_id).values(revoked=True))
            return {"user_id": user_id, "active": False}


class OidcVerifier:
    """Verifies RS256 ID tokens against an IdP's JWKS (Google Workspace, Azure AD, Okta...)."""

    def __init__(self, issuer: str | tuple[str, ...], audience: str, jwks_url: str | None = None, jwk_client: Any = None):
        self.issuer, self.audience = issuer, audience
        self.client = jwk_client or jwt.PyJWKClient(jwks_url, cache_keys=True, timeout=5)

    def verify(self, token: str) -> dict:
        try:
            key = self.client.get_signing_key_from_jwt(token).key
            return jwt.decode(token, key, algorithms=["RS256", "ES256"], audience=self.audience, issuer=self.issuer,
                              options={"require": ["exp", "iat", "iss", "aud", "sub"]})
        except jwt.PyJWTError as exc:
            raise AuthError("ID token rejected") from exc
