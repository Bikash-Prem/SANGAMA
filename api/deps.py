"""FastAPI dependencies: the service, the authenticated actor, idempotency keys, ETags."""

from __future__ import annotations

from fastapi import Header, HTTPException, Request, Response

from api.auth import Actor, Forbidden, actor_from_headers
from services import Sangama


def svc(request: Request) -> Sangama:
    return request.app.state.svc


def actor(request: Request, authorization: str | None = Header(None),
          x_role: str | None = Header(None), x_actor_id: str | None = Header(None)) -> Actor:
    s: Sangama = request.app.state.svc
    if authorization and authorization.lower().startswith("bearer "):
        return s.actor_from_token(authorization[7:].strip())
    if request.app.state.settings.dev_header_auth and x_role and x_actor_id:
        # Dev/test only; Settings.validate() refuses this flag in staging/prod.
        return actor_from_headers(x_role, x_actor_id)
    from services.identity import AuthError

    raise AuthError("sign in required")


def optional_actor(request: Request, authorization: str | None = Header(None),
                   x_role: str | None = Header(None), x_actor_id: str | None = Header(None)) -> Actor | None:
    try:
        return actor(request, authorization, x_role, x_actor_id)
    except Forbidden:
        return None


def idem(idempotency_key: str | None = Header(None)) -> str:
    if not idempotency_key:
        raise HTTPException(400, "Idempotency-Key header is required on every mutating call")
    if len(idempotency_key) > 120 or not all(c.isalnum() or c in "-_:." for c in idempotency_key):
        raise HTTPException(400, "Idempotency-Key must be <=120 chars of [A-Za-z0-9-_:.]")
    return idempotency_key


def etag_response(response: Response, etag: str, if_none_match: str | None) -> bool:
    """Sets ETag; returns True if the client's copy is current (caller returns 304)."""
    response.headers["ETag"] = etag
    return bool(if_none_match) and if_none_match.strip() == etag
