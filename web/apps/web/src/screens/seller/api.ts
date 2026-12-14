/** Seller API: list, create and edit shop products, upload photos, orders for my products. */
import { z } from "zod/mini";
import { API_BASE, authHeaders, call, requestId } from "../../api/client";
import { errorFromResponse } from "../../api/errors";
import { get, parse } from "../../api/endpoints";

export const CATEGORIES = ["toys", "decor", "sarees"] as const;
export type Category = (typeof CATEGORIES)[number];

export const SellerProduct = z.looseObject({
  product_id: z.string(),
  title: z.string(),
  category: z.string(),
  cluster_id: z.string(),
  price_paise: z.number(),
  mrp_paise: z.nullable(z.number()),
  images: z.array(z.string()),
  photo_ids: z.array(z.string()),
  description: z.string(),
  highlights: z.array(z.string()),
  stock: z.number(),
  active: z.boolean(),
  seller_id: z.nullable(z.string()),
});
export type SellerProduct = z.infer<typeof SellerProduct>;
const SellerProductList = z.looseObject({ items: z.array(SellerProduct) });

const SellerOrder = z.looseObject({
  order_id: z.string(),
  status: z.string(),
  created_at: z.string(),
  total_paise: z.number(),
  items: z.array(z.looseObject({ product_id: z.string(), title: z.string(), image: z.string(), qty: z.number(), price_paise: z.number() })),
});
export type SellerOrder = z.infer<typeof SellerOrder>;
const SellerOrderList = z.looseObject({ items: z.array(SellerOrder) });

export type ProductInput = {
  title: string;
  category: Category;
  price_paise: number;
  mrp_paise: number | null;
  stock: number;
  description: string;
  highlights: string[];
  photo_ids: string[];
};

const enc = encodeURIComponent;

export const listMyProducts = (signal?: AbortSignal) => get("/v1/seller/products", SellerProductList, signal);
export const listSellerOrders = (signal?: AbortSignal) => get("/v1/seller/orders", SellerOrderList, signal);
export const createProduct = (body: ProductInput, key: string) =>
  call("POST", "/v1/seller/products", { body, idempotencyKey: key }).then((r) => parse(SellerProduct, r.data, "new product"));
export const updateProduct = (id: string, body: Partial<ProductInput> & { active?: boolean }, key: string) =>
  call("PATCH", `/v1/seller/products/${enc(id)}`, { body, idempotencyKey: key }).then((r) => parse(SellerProduct, r.data, "product"));

const Uploaded = z.looseObject({ photo_id: z.string(), url: z.string() });

/** Raw image body (not JSON), so it goes past `call`; same auth and error handling. */
export async function uploadPhoto(blob: Blob): Promise<z.infer<typeof Uploaded>> {
  const res = await fetch(API_BASE + "/v1/seller/photos", {
    method: "POST",
    headers: { "X-Request-Id": requestId(), "Content-Type": blob.type || "image/jpeg", ...authHeaders() },
    body: blob,
    credentials: "include",
  });
  if (!res.ok) throw await errorFromResponse(res);
  return parse(Uploaded, await res.json(), "photo");
}

/** Phone photos are large: scale to at most 1200 px and re-encode as JPEG before upload. */
export async function shrinkPhoto(file: File, max = 1200): Promise<Blob> {
  const bmp = await createImageBitmap(file);
  const scale = Math.min(1, max / Math.max(bmp.width, bmp.height));
  const w = Math.round(bmp.width * scale);
  const h = Math.round(bmp.height * scale);
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  if (!ctx) return file;
  ctx.fillStyle = "#fff"; // transparent PNGs get a white background, like a product shot
  ctx.fillRect(0, 0, w, h);
  ctx.drawImage(bmp, 0, 0, w, h);
  bmp.close();
  return await new Promise<Blob>((ok) => canvas.toBlob((b) => ok(b ?? file), "image/jpeg", 0.82));
}
