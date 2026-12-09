"""/v1/agent: buyer dialogue (AI proposes, guard decides) and coordinator discovery."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import Field

from agents.buyer_dialogue import BuyerDialogueAgent
from agents.discovery import suggest_makers
from api.auth import Actor, Role, require
from api.deps import actor, svc
from api.fastjson import FastJSONRoute
from api.schemas import Strict
from services import Sangama

router = APIRouter(prefix="/v1/agent", tags=["agents"], route_class=FastJSONRoute)


class DialogueIn(Strict):
    message: str = Field(min_length=1, max_length=4000)
    language: str = Field(default="en", pattern="^(en|kn)$")


@router.post("/orders/{order_id}/dialogue", summary="Talk to the quoting assistant; replies come from the guard")
def dialogue(order_id: str, body: DialogueIn, request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    require(a, "agent.dialogue")
    if a.role is Role.BUYER:
        s.buyer_view(a, order_id)  # 404 unless it is her order
    llm = getattr(getattr(s, "adapters", None), "llm", None)
    if llm is None:
        from adapters.llm import MockLLM

        llm = MockLLM()
    r = BuyerDialogueAgent(s, llm, body.language).run(order_id, body.message)
    return {"reply": r.reply, "proposals": len(r.proposals), "handoff": r.handoff}


@router.get("/orders/{order_id}/discovery", summary="Who to call to close a sourcing gap (suggestions only)")
def discovery(order_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return suggest_makers(s, a, order_id)
