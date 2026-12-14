"""/v1 seller: makers (and cluster staff) list shop products, upload photos, see orders for them."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response

from api import schemas as sc
from api.auth import Actor
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(tags=["seller"], route_class=FastJSONRoute)


@router.get("/v1/seller/products", summary="Products you sell (coordinator: your cluster; admin: all)")
def my_products(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.seller_products(a)


@router.post("/v1/seller/products", status_code=201, summary="List a new product in the shop")
def create(body: sc.SellerProduct, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.create_product(a, body.model_dump(), idem_key=k)


@router.patch("/v1/seller/products/{product_id}", summary="Change price, stock, details, or hide a product")
def update(product_id: str, body: sc.SellerProductPatch, a: Actor = Depends(actor), k: str = Depends(idem),
           s: Sangama = Depends(svc)):
    return s.update_product(a, product_id, body.model_dump(exclude_unset=True), idem_key=k)


@router.post("/v1/seller/photos", status_code=201, summary="Upload one product photo (raw JPEG, PNG or WebP body)")
async def upload(request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    from starlette.concurrency import run_in_threadpool

    data = await request.body()
    return await run_in_threadpool(s.upload_product_photo, a, data)


@router.get("/v1/seller/orders", summary="Shop orders that include your products")
def orders(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.seller_orders(a)


@router.get("/v1/public/product-photos/{photo_id}", summary="A seller's product photo (no sign-in)",
            response_class=Response)
def photo(photo_id: str, request: Request):
    data, ctype = request.app.state.svc.product_photo(photo_id)
    # Photos never change once uploaded (a new photo gets a new id).
    return Response(content=data, media_type=ctype, headers={"Cache-Control": "public, max-age=31536000, immutable",
                                                              "X-Content-Type-Options": "nosniff"})
