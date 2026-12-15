"""/v1/radio: the weekly bulletin. Read only; roles are checked in the service."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from api.auth import Actor
from api.deps import actor, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(tags=["radio"], route_class=FastJSONRoute)


@router.get("/v1/radio/weekly", summary="This week's radio bulletin for a cluster (maker: hers; admin: pick one)")
def weekly(cluster: str | None = Query(None, max_length=40), a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.weekly_radio(a, cluster)
