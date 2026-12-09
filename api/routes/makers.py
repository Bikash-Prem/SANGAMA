"""/v1 makers, mandates, consent, data-principal rights, market signals."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from api import schemas as sc
from api.auth import Actor
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(prefix="/v1", tags=["makers"], route_class=FastJSONRoute)


@router.post("/makers", status_code=201)
def register_maker(body: sc.RegisterMaker, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.register_maker(a, body.maker_id, body.display_name, body.cluster, body.language,
                            body.consents.model_dump(), body.phone, body.evidence, body.prior_unit_income_paise,
                            idem_key=k, village=body.village)


@router.get("/makers")
def directory(cluster: str | None = Query(None, max_length=64), a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return {"items": s.directory(a, cluster or a.cluster)}


@router.get("/makers/{maker_id}")
def profile(maker_id: str, purpose: str = Query("coordination", max_length=80), a: Actor = Depends(actor),
            s: Sangama = Depends(svc)):
    return s.maker_profile(a, maker_id, purpose)


@router.get("/makers/{maker_id}/consents")
def consents(maker_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.consent_status(a, maker_id)


@router.post("/makers/{maker_id}/consents")
def change_consent(maker_id: str, body: sc.ConsentChange, a: Actor = Depends(actor), k: str = Depends(idem),
                   s: Sangama = Depends(svc)):
    return s.set_consent(a, maker_id, body.item, body.granted, body.evidence, idem_key=k)


@router.get("/makers/{maker_id}/export", summary="DPDP right to information: everything held about her")
def export(maker_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.export_my_data(a, maker_id)


@router.post("/makers/{maker_id}/erase", summary="DPDP right to erasure")
def erase(maker_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.erase_my_data(a, maker_id, idem_key=k)


@router.get("/makers/{maker_id}/mandates")
def my_mandates(maker_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return {"items": s.my_mandates(a, maker_id)}


@router.get("/makers/{maker_id}/pending")
def pending(maker_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.maker_pending(a, maker_id)


@router.post("/mandates/drafts", status_code=201)
def draft(body: sc.DraftMandate, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.draft_mandate(a, body.maker_id, body.design_class, body.qty, body.ready_by, body.floor_paise,
                           body.valid_days, idem_key=k)


@router.post("/mandates/drafts/{draft_id}/confirm")
def confirm(draft_id: str, body: sc.ConfirmMandate, a: Actor = Depends(actor), k: str = Depends(idem),
            s: Sangama = Depends(svc)):
    return s.confirm_mandate(a, draft_id, body.digit, body.call_ref, idem_key=k)


@router.post("/mandates/{mandate_id}/revoke")
def revoke(mandate_id: str, body: sc.Revoke, a: Actor = Depends(actor), k: str = Depends(idem),
           s: Sangama = Depends(svc)):
    return s.revoke_mandate(a, mandate_id, body.reason, idem_key=k)


@router.get("/signals/{design_class}", summary="Market signals: settled only, k>=5, rounded, delayed")
def signals(design_class: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.market_signals(a, design_class)


@router.get("/catalog")
def catalog(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.catalog(a)
