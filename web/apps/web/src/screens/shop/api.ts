/**
 * Shop API: schemas and calls. Kept out of src/api so the shop code ships in the shop chunk,
 * not in the shared endpoints chunk the maker and coordinator screens load.
 */
import { z } from "zod/mini";
import { call } from "../../api/client";
import { get, parse } from "../../api/endpoints";

const enc = encodeURIComponent;

export const Product = z.looseObject({
  product_id: z.string(),
  title: z.string(),
  category: z.string(),
  craft_id: z.string(),
  cluster_id: z.string(),
  price_paise: z.number(),
  mrp_paise: z.nullable(z.number()),
  images: z.array(z.string()),
  description: z.string(),
  highlights: z.array(z.string()),
  in_stock: z.boolean(),
  stock_left: z.number(),
  rating: z.optional(z.looseObject({ count: z.number(), average: z.nullable(z.number()) })),
});
export type Product = z.infer<typeof Product>;
export const ProductList = z.looseObject({ items: z.array(Product) });

export const SHOP_STATUSES = ["PLACED", "PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"] as const;
export const ShopStatus = z.enum(SHOP_STATUSES);
export type ShopStatus = z.infer<typeof ShopStatus>;

export const ShopAddress = z.looseObject({
  name: z.string(),
  phone: z.string(),
  line1: z.string(),
  line2: z.optional(z.string()),
  city: z.string(),
  state: z.optional(z.string()),
  pincode: z.string(),
});
export type ShopAddress = z.infer<typeof ShopAddress>;

export const ShopOrder = z.looseObject({
  order_id: z.string(),
  status: ShopStatus,
  payment: z.string(),
  items: z.array(z.looseObject({ product_id: z.string(), title: z.string(), image: z.string(), qty: z.number(), price_paise: z.number() })),
  total_paise: z.number(),
  history: z.array(z.looseObject({ status: ShopStatus, at: z.string() })),
  created_at: z.string(),
  expected_by: z.string(),
  cancellable: z.boolean(),
  address: z.optional(ShopAddress),
});
export type ShopOrder = z.infer<typeof ShopOrder>;
export const ShopOrderList = z.looseObject({ items: z.array(ShopOrder) });

export const listProducts = (params: { q?: string; category?: string } = {}, signal?: AbortSignal) => {
  const qs = new URLSearchParams();
  if (params.q) qs.set("q", params.q);
  if (params.category) qs.set("category", params.category);
  const tail = qs.toString();
  return get(`/v1/public/products${tail ? `?${tail}` : ""}`, ProductList, signal);
};
export const getProduct = (id: string, signal?: AbortSignal) => get(`/v1/public/products/${enc(id)}`, Product, signal);
export type NewShopOrder = { items: { product_id: string; qty: number }[]; address: ShopAddress; payment: "cod" };
export const placeShopOrder = (body: NewShopOrder, key: string) =>
  call("POST", "/v1/shop/orders", { body, idempotencyKey: key }).then((r) => parse(ShopOrder, r.data, "shop order"));
export const listShopOrders = (signal?: AbortSignal) => get("/v1/shop/orders", ShopOrderList, signal);
export const getShopOrder = (id: string, signal?: AbortSignal) => get(`/v1/shop/orders/${enc(id)}`, ShopOrder, signal);
export const cancelShopOrder = (id: string, key: string) =>
  call("POST", `/v1/shop/orders/${enc(id)}/cancel`, { idempotencyKey: key }).then((r) => parse(ShopOrder, r.data, "cancel"));
export const advanceShopOrder = (id: string, to: string, key: string) =>
  call("POST", `/v1/shop/orders/${enc(id)}/advance`, { body: { to }, idempotencyKey: key }).then((r) =>
    parse(ShopOrder, r.data, "advance"),
  );
