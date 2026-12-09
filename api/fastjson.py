"""Fast JSON responses for plain dict/list results.

FastAPI passes every non-Response return value through ``jsonable_encoder`` before serialising it.
On list pages that walk costs more than the query itself (1.6 ms vs 0.03 ms with orjson for a
50-order board page). ``FastJSONRoute`` serialises dict and list results directly with orjson and
keeps everything else FastAPI does: the route's status code, headers and status set on an injected
``Response``, and ``jsonable_encoder`` for any value orjson cannot encode natively. Responses that an
endpoint builds itself (``Response``, ``StreamingResponse``, ...) pass through untouched.
"""

from __future__ import annotations

import asyncio
import functools
import inspect
from typing import Any

import orjson
from fastapi import Response
from fastapi.dependencies.utils import get_typed_signature
from fastapi.encoders import jsonable_encoder
from fastapi.routing import APIRoute

_INJECTED = "_fastjson_response"


def _default(obj: Any) -> Any:
    return jsonable_encoder(obj)


def render(content: Any, status_code: int, sub: Response | None) -> Response:
    body = orjson.dumps(content, default=_default)
    resp = Response(body, status_code=(sub.status_code if sub is not None and sub.status_code else status_code),
                    media_type="application/json")
    if sub is not None:
        for k, v in sub.headers.items():
            if k.lower() not in ("content-length", "content-type"):
                resp.headers.append(k, v)
    return resp


def wrap(endpoint, status_code: int | None):
    sig = get_typed_signature(endpoint)  # annotations resolved in the endpoint's own module
    params = list(sig.parameters.values())
    resp_name = next((p.name for p in params if p.annotation is Response), None)
    if resp_name is None:
        params.append(inspect.Parameter(_INJECTED, inspect.Parameter.KEYWORD_ONLY, annotation=Response))
        resp_name = _INJECTED
    injected = resp_name == _INJECTED
    status = status_code or 200

    def finish(result: Any, sub: Response) -> Any:
        if isinstance(result, (dict, list)):
            return render(result, status, sub)
        return result

    if asyncio.iscoroutinefunction(endpoint):
        @functools.wraps(endpoint)
        async def wrapped(*args, **kwargs):
            sub = kwargs.pop(resp_name) if injected else kwargs[resp_name]
            return finish(await endpoint(*args, **kwargs), sub)
    else:
        @functools.wraps(endpoint)
        def wrapped(*args, **kwargs):
            sub = kwargs.pop(resp_name) if injected else kwargs[resp_name]
            return finish(endpoint(*args, **kwargs), sub)

    wrapped.__signature__ = sig.replace(parameters=params)  # type: ignore[attr-defined]
    del wrapped.__wrapped__  # FastAPI must read the new signature, not the original's
    return wrapped


class FastJSONRoute(APIRoute):
    def __init__(self, path: str, endpoint, **kwargs: Any) -> None:
        super().__init__(path, wrap(endpoint, kwargs.get("status_code")), **kwargs)
