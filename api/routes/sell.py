"""/v1 Sell on SANGAMA: maker onboarding, coordinator verification, listings with signed capacity."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response

from api import schemas as sc
from api.auth import Actor
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(tags=["sell"], route_class=FastJSONRoute)


# ---- the applicant
@router.get("/v1/sell/me", summary="Your application (or none yet) and the clusters and crafts to choose from")
def me(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.my_sell_profile(a)


@router.put("/v1/sell/profile", summary="Save your answers (any step; resume later)")
def save(body: sc.SellProfile, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    d = body.model_dump(exclude_unset=True)
    return s.save_sell_profile(a, {k: v for k, v in d.items() if k != "step"}, d.get("step", 1))


@router.put("/v1/sell/consents", summary="Set your consents (each one separately; change them any time)")
def consents(body: sc.SellConsents, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.set_sell_consents(a, {k: v for k, v in body.model_dump().items() if v is not None})


@router.post("/v1/sell/submit", summary="Send your application for verification")
def submit(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.submit_sell_profile(a)


@router.post("/v1/sell/proof", status_code=201, summary="Upload one proof photo (raw JPEG, PNG or WebP body): kind WORK or ID")
async def upload_proof(request: Request, kind: str = Query("WORK", pattern="^(WORK|ID)$"), a: Actor = Depends(actor),
                       s: Sangama = Depends(svc)):
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(s.upload_proof, a, kind, await request.body())


@router.delete("/v1/sell/proof/{proof_id}", summary="Remove one of your proof photos (before you send)")
def delete_proof(proof_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.delete_proof(a, proof_id)


@router.get("/v1/sell/proof/{proof_id}/view", summary="Coordinator: look at a proof photo (audited; ID is deleted after the decision)",
            response_class=Response)
def view_proof(proof_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    data, ctype = s.view_proof(a, proof_id)
    return Response(content=data, media_type=ctype, headers={"Cache-Control": "private, no-store",
                                                              "X-Content-Type-Options": "nosniff"})


# ---- coordinator / admin
@router.get("/v1/sell/queue", summary="Makers and listings waiting for a decision")
def queue(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.sell_queue(a)


@router.post("/v1/sell/makers/{profile_id}/decide", summary="Verify, reject (with reason) or ask for changes")
def decide(profile_id: str, body: sc.MakerDecision, a: Actor = Depends(actor), k: str = Depends(idem),
           s: Sangama = Depends(svc)):
    checklist = {"verified_in_person": body.verified_in_person, "craft_matches_cluster": body.craft_matches_cluster,
                 "proof_checked": body.proof_checked, "photos_consented": body.photos_consented}
    return s.decide_maker(a, profile_id, body.decision, checklist, body.note, idem_key=k)


@router.post("/v1/sell/makers/{profile_id}/suspend", summary="Admin: suspend a maker")
def suspend(profile_id: str, body: sc.Reason, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.suspend_maker(a, profile_id, body.reason, idem_key=k)


@router.post("/v1/sell/makers/{profile_id}/reinstate", summary="Admin: reinstate a suspended maker")
def reinstate(profile_id: str, body: sc.Reason, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.reinstate_maker(a, profile_id, body.reason, idem_key=k)


@router.get("/v1/sell/admin/makers", summary="Admin: every applicant and maker")
def admin_makers(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.admin_makers(a)


@router.get("/v1/sell/admin/listings", summary="Admin: every listing")
def admin_listings(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.admin_listings(a)


@router.get("/v1/sell/admin/makers/{profile_id}/export", summary="Admin: export what we hold about a maker")
def export(profile_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.export_maker(a, profile_id)


# ---- listings (a verified maker)
@router.get("/v1/listings", summary="My shop: my listings with signed, reserved and remaining capacity")
def my_shop(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.my_shop(a)


@router.post("/v1/listings", status_code=201, summary="Create a listing and sign its capacity")
def create(body: sc.ListingBody, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.create_listing(a, body.model_dump(), k)


@router.post("/v1/listings/{listing_id}/capacity", summary="Sign a new capacity version (the old one is never edited)")
def capacity(listing_id: str, body: sc.CapacityBody, a: Actor = Depends(actor), k: str = Depends(idem),
             s: Sangama = Depends(svc)):
    return s.new_capacity_version(a, listing_id, body.model_dump(), k)


@router.post("/v1/listings/{listing_id}/pause", summary="I'm full: hide the listing from buyers")
def pause(listing_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.listing_action(a, listing_id, "pause")


@router.post("/v1/listings/{listing_id}/resume", summary="Show the listing to buyers again")
def resume(listing_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.listing_action(a, listing_id, "resume")


@router.post("/v1/listings/{listing_id}/archive", summary="Close the listing")
def archive(listing_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.listing_action(a, listing_id, "archive")


@router.post("/v1/listings/photos", status_code=201, summary="Upload one photo (raw JPEG, PNG or WebP body)")
async def upload(request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(s.upload_listing_photo, a, await request.body())


@router.post("/v1/listings/{listing_id}/review", summary="Coordinator: approve or reject a listing")
def review(listing_id: str, body: sc.ListingReview, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.review_listing(a, listing_id, body.approve, body.reason)


@router.get("/v1/listings/photos/{photo_id}/preview", summary="A photo before it is public (its maker or a reviewer)",
            response_class=Response)
def preview(photo_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    data, ctype = s.photo_preview(a, photo_id)
    return Response(content=data, media_type=ctype, headers={"Cache-Control": "private, no-store",
                                                              "X-Content-Type-Options": "nosniff"})


@router.post("/v1/listings/photos/{photo_id}/decide", summary="Coordinator: approve or reject a photo")
def decide_photo(photo_id: str, body: sc.PhotoDecision, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.decide_photo(a, photo_id, body.approve, body.reason)


@router.get("/v1/public/listing-photos/{photo_id}", summary="An approved listing photo (no sign-in)", response_class=Response)
def photo(photo_id: str, request: Request):
    data, ctype = request.app.state.svc.listing_photo(photo_id)
    return Response(content=data, media_type=ctype, headers={"Cache-Control": "public, max-age=3600",
                                                              "X-Content-Type-Options": "nosniff"})


# ---- in-app messages (WhatsApp and calls stay simulated)
@router.get("/v1/notifications", summary="My messages")
def notifications(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.notifications(a)


@router.post("/v1/notifications/read", summary="Mark all my messages read")
def read(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.read_notifications(a)
