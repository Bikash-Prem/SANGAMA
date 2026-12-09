"""Craft passport: public pages (no auth) plus story management and issuing."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import Field

from api.auth import Actor
from api.deps import actor, svc
from api.fastjson import FastJSONRoute
from api.schemas import Strict
from passport.service import create_passport, passport, qr_svg, render_html, set_story, voice_clip
from services import Sangama

router = APIRouter(tags=["passport"], route_class=FastJSONRoute)


class StoryIn(Strict):
    text: str = Field(min_length=1, max_length=2000)


@router.post("/v1/makers/{maker_id}/story", summary="Her story in her words (shown only with consent)")
def story(maker_id: str, body: StoryIn, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return set_story(s, s.adapters.storage, a, maker_id, text=body.text)


@router.post("/v1/makers/{maker_id}/story/audio", summary="Voice clip of her story (raw audio body)")
async def story_audio(maker_id: str, request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(set_story, s, s.adapters.storage, a, maker_id, None, await request.body())


@router.post("/v1/orders/{order_id}/passport", status_code=201)
def issue(order_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return create_passport(s, a, order_id)


@router.get("/p/{passport_id}.json", summary="Public craft passport (JSON)")
def passport_json(passport_id: str, response: Response, s: Sangama = Depends(svc)):
    response.headers["Cache-Control"] = "public, max-age=300"
    return passport(s, passport_id)


@router.get("/p/{passport_id}", response_class=HTMLResponse, summary="Public craft passport page")
def passport_page(passport_id: str, request: Request, s: Sangama = Depends(svc)):
    doc = passport(s, passport_id)
    return HTMLResponse(render_html(doc, request.app.state.settings.public_base_url),
                        headers={"Cache-Control": "public, max-age=300"})


@router.get("/p/{passport_id}/qr.svg", summary="QR code for the printed tag")
def passport_qr(passport_id: str, request: Request, s: Sangama = Depends(svc)):
    passport(s, passport_id)  # 404 if unknown
    url = f"{request.app.state.settings.public_base_url.rstrip('/')}/p/{passport_id}"
    return Response(qr_svg(url), media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})


@router.get("/p/{passport_id}/voice/{n}", summary="Consented voice clip")
def passport_voice(passport_id: str, n: int, s: Sangama = Depends(svc)):
    return Response(voice_clip(s, s.adapters.storage, passport_id, n), media_type="audio/ogg",
                    headers={"Cache-Control": "no-store"})
