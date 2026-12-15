"""/v1 product reviews. Roles and ownership are enforced in the service; the routes only pass things through."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response

from api import schemas as sc
from api.auth import Actor
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(tags=["reviews"], route_class=FastJSONRoute)


@router.get("/v1/public/products/{product_id}/reviews", summary="Average, breakdown and latest reviews (no sign-in)")
def reviews(product_id: str, request: Request, response: Response, limit: int = Query(20, ge=1, le=50),
            offset: int = Query(0, ge=0)):
    response.headers["Cache-Control"] = "public, max-age=15"
    return request.app.state.svc.product_reviews(product_id, limit, offset)


@router.get("/v1/public/review-photos/{photo_id}", summary="A review photo while its review is shown (no sign-in)",
            response_class=Response)
def photo(photo_id: str, request: Request):
    data, ctype = request.app.state.svc.review_photo(photo_id)
    return Response(content=data, media_type=ctype,
                    headers={"Cache-Control": "public, max-age=60", "X-Content-Type-Options": "nosniff"})


@router.get("/v1/seller/reviews", summary="The maker: reviews of the products you sell")
def seller(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.seller_reviews(a)


@router.get("/v1/review-photos/{photo_id}", summary="A review photo before it is public: its buyer or a moderator",
            response_class=Response)
def photo_preview(photo_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    data, ctype = s.review_photo_preview(a, photo_id)
    return Response(content=data, media_type=ctype, headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


@router.get("/v1/products/{product_id}/my-review", summary="Buyer: which delivered orders can review this, and your reviews")
def mine(product_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.my_review_state(a, product_id)


@router.post("/v1/review-photos", status_code=201, summary="Buyer: upload one review photo (raw JPEG, PNG or WebP body)")
async def upload(request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(s.upload_review_photo, a, await request.body())


@router.post("/v1/products/{product_id}/reviews", status_code=201, summary="Buyer: review a product from a delivered order")
def write(product_id: str, body: sc.WriteReview, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.write_review(a, product_id, body.order_id, body.stars, body.text, body.tags, body.photo_ids,
                          body.photo_consent, body.show_name, idem_key=k)


@router.patch("/v1/reviews/{review_id}", summary="Buyer: change your review inside the edit window")
def edit(review_id: str, body: sc.EditReview, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.edit_review(a, review_id, body.stars, body.text, body.tags, idem_key=k)


@router.delete("/v1/reviews/{review_id}", summary="Buyer: delete your review")
def delete(review_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.delete_review(a, review_id, idem_key=k)


@router.post("/v1/reviews/{review_id}/reply", summary="The maker who sells the product: one public reply")
def reply(review_id: str, body: sc.ReviewReply, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.reply_to_review(a, review_id, body.text, idem_key=k)


@router.post("/v1/reviews/{review_id}/report", summary="Report a review for a person to read")
def report(review_id: str, body: sc.ReportReview, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.report_review(a, review_id, body.reason, body.note, idem_key=k)


@router.get("/v1/reviews/queue", summary="Coordinator or admin: held and reported reviews")
def queue(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.review_queue(a)


@router.get("/v1/reviews/{review_id}/history", summary="Coordinator or admin: the review and what it said before each edit")
def history(review_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.review_history(a, review_id)


@router.post("/v1/reviews/{review_id}/moderate", summary="Coordinator or admin: approve, hide, restore or dismiss reports")
def moderate(review_id: str, body: sc.ModerateReview, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.moderate_review(a, review_id, body.action, body.note, idem_key=k)
