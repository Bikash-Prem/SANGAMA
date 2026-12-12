"""/v1/auth: OTP login, OIDC SSO, rotating refresh tokens (body or httpOnly cookie + CSRF)."""

from __future__ import annotations

import hmac
import secrets

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response

from api import schemas as sc
from api.deps import actor, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(prefix="/v1/auth", tags=["auth"], route_class=FastJSONRoute)
RT_COOKIE, CSRF_COOKIE = "sangama_rt", "sangama_csrf"


def _set_cookies(request: Request, response: Response, tokens: dict) -> None:
    secure = request.app.state.settings.is_hosted or request.url.scheme == "https"
    csrf = secrets.token_urlsafe(24)
    response.set_cookie(RT_COOKIE, tokens["refresh_token"], httponly=True, secure=secure, samesite="strict",
                        path="/v1/auth", max_age=request.app.state.svc.refresh_ttl_s)
    response.set_cookie(CSRF_COOKIE, csrf, httponly=False, secure=secure, samesite="strict", path="/",
                        max_age=request.app.state.svc.refresh_ttl_s)


@router.post("/otp", summary="Send a one-time code by SMS (phone) or email")
def request_otp(body: sc.OtpRequest, s: Sangama = Depends(svc)):
    return s.request_otp(body.login)


@router.post("/token", summary="Exchange a one-time code for tokens")
def verify_otp(body: sc.OtpVerify, request: Request, response: Response, s: Sangama = Depends(svc)):
    tokens = s.verify_otp(body.challenge_id, body.code, body.login)
    _set_cookies(request, response, tokens)
    return tokens


@router.post("/oidc", summary="Buyer single sign-on with an OIDC ID token")
def oidc(body: sc.OidcBody, request: Request, response: Response, s: Sangama = Depends(svc)):
    verifier = getattr(request.app.state, "oidc", None)
    if verifier is None:
        raise HTTPException(404, "SSO is not configured for this deployment")
    tokens = s.oidc_login(body.id_token, verifier)
    _set_cookies(request, response, tokens)
    return tokens


@router.post("/refresh", summary="Rotate the refresh token")
def refresh(request: Request, response: Response, body: sc.RefreshBody | None = None,
            rt_cookie: str | None = Cookie(None, alias=RT_COOKIE),
            csrf_cookie: str | None = Cookie(None, alias=CSRF_COOKIE),
            x_csrf_token: str | None = Header(None), s: Sangama = Depends(svc)):
    token = body.refresh_token if body and body.refresh_token else None
    if token is None:
        # Cookie flow (browsers): double-submit CSRF token is mandatory.
        if not rt_cookie or not csrf_cookie or not x_csrf_token or not hmac.compare_digest(csrf_cookie, x_csrf_token):
            raise HTTPException(403, "CSRF check failed")
        token = rt_cookie
    tokens = s.refresh(token)
    _set_cookies(request, response, tokens)
    return tokens


@router.post("/logout")
def logout(response: Response, body: sc.RefreshBody | None = None,
           rt_cookie: str | None = Cookie(None, alias=RT_COOKIE), s: Sangama = Depends(svc)):
    token = (body.refresh_token if body else None) or rt_cookie
    if token:
        s.logout(token)
    response.delete_cookie(RT_COOKIE, path="/v1/auth")
    response.delete_cookie(CSRF_COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(a=Depends(actor), s: Sangama = Depends(svc)):
    return {"role": a.role.value, "actor_id": a.actor_id, "cluster": a.cluster, "display": s.display_for(a)}
