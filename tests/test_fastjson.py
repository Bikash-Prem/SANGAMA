"""FastJSONRoute must produce exactly what FastAPI's own encoding produces, only faster."""

from __future__ import annotations

import enum
import json
from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, FastAPI, Response
from fastapi.encoders import jsonable_encoder
from fastapi.testclient import TestClient

from api.fastjson import FastJSONRoute


class Colour(enum.Enum):
    RED = "red"


SAMPLE = {"at": datetime(2026, 12, 9, 17, 5, 3, 123456, tzinfo=timezone.utc), "on": date(2026, 12, 31),
          "colour": Colour.RED, "price": Decimal("12.50"), "items": [1, 2.5, None, True, "x"], "nested": {"t": (1, 2)}}


def make_app() -> FastAPI:
    r = APIRouter(route_class=FastJSONRoute)

    @r.get("/plain")
    def plain():
        return SAMPLE

    @r.post("/created", status_code=201)
    def created(response: Response):
        response.headers["ETag"] = '"v1"'
        return {"ok": True}

    @r.get("/async-list")
    async def async_list():
        return [{"n": 1}]

    @r.get("/own")
    def own():
        return Response("raw", media_type="text/plain")

    app = FastAPI()
    app.include_router(r)
    return app


def test_output_matches_fastapi_encoding_and_keeps_status_and_headers():
    c = TestClient(make_app())
    r = c.get("/plain")
    assert r.status_code == 200 and r.headers["content-type"] == "application/json"
    assert r.json() == json.loads(json.dumps(jsonable_encoder(SAMPLE)))
    r = c.post("/created")
    assert r.status_code == 201 and r.headers["etag"] == '"v1"' and r.json() == {"ok": True}
    assert c.get("/async-list").json() == [{"n": 1}]
    r = c.get("/own")
    assert r.text == "raw" and r.headers["content-type"].startswith("text/plain")
