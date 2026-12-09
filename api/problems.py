"""RFC 9457 problem details for every error response."""

from __future__ import annotations

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.auth import Forbidden
from api.observability import trace_id_var
from services.errors import ServiceError

BASE = "https://sangama.example/problems/"  # stable, documented problem type URIs (docs/API.md)


def problem(status: int, title: str, detail: str, code: str, request: Request | None = None,
            extra: dict | None = None, headers: dict | None = None) -> JSONResponse:
    body = {"type": BASE + code, "title": title, "status": status, "detail": detail, "code": code,
            "trace_id": trace_id_var.get() or None}
    if request is not None:
        body["instance"] = str(request.url.path)
    if extra:
        body.update(extra)
    return JSONResponse(body, status_code=status, media_type="application/problem+json", headers=headers)


def install(app) -> None:
    @app.exception_handler(ServiceError)
    async def _service(request: Request, exc: ServiceError):
        return problem(exc.status, exc.__class__.__name__, str(exc), exc.code, request)

    @app.exception_handler(Forbidden)
    async def _forbidden(request: Request, exc: Forbidden):
        from services.identity import AuthError

        if isinstance(exc, AuthError):
            return problem(401, "Unauthorized", str(exc), "unauthorized", request,
                           headers={"WWW-Authenticate": "Bearer"})
        return problem(403, "Forbidden", str(exc), "forbidden", request)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        errors = [{"loc": list(e.get("loc", [])), "msg": e.get("msg"), "type": e.get("type")} for e in exc.errors()]
        return problem(422, "Validation failed", "request did not match the schema", "validation", request,
                       {"errors": errors})

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException):
        code = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found", 405: "method_not_allowed",
                412: "precondition_failed", 413: "payload_too_large", 429: "rate_limited"}.get(exc.status_code, "http_error")
        return problem(exc.status_code, code.replace("_", " ").title(), str(exc.detail), code, request,
                       headers=getattr(exc, "headers", None))

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):  # never leak internals
        from api.observability import log

        log.exception("unhandled error", extra={"fields": {"path": request.url.path}})
        return problem(500, "Internal error", "something went wrong; quote the trace id to support", "internal",
                       request)
