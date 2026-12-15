/** Order mandates: the maker's signed share of an order. Every call is the server's answer; the UI never computes a term. */
import { z } from "zod/mini";
import { API_BASE, authHeaders, call } from "../../api/client";
import { get, parse } from "../../api/endpoints";

const enc = encodeURIComponent;

export const Summary = z.looseObject({
  id: z.string(),
  order_id: z.string(),
  version: z.number(),
  status: z.string(),
  product: z.string(),
  qty: z.number(),
  of: z.number(),
  ready_by: z.string(),
  deliver_by: z.string(),
  expires_at: z.string(),
  signed_at: z.nullable(z.string()),
  status_note: z.optional(z.nullable(z.string())),
  maker_id: z.optional(z.string()),
});
export type Summary = z.infer<typeof Summary>;

const Line = z.looseObject({ line_id: z.string(), qty: z.number(), unit_pay_paise: z.optional(z.number()) });

export const Terms = z.looseObject({
  order: z.looseObject({
    order_id: z.string(),
    product: z.string(),
    spec: z.record(z.string(), z.string()),
    notes: z.string(),
    order_qty: z.number(),
    buyer: z.looseObject({ first_name: z.string(), place: z.string() }),
  }),
  share: z.looseObject({ qty: z.number(), of: z.number(), lines: z.array(Line) }),
  // Staff and the buyer get no money and no capacity: the server leaves these out for them.
  money: z.optional(
    z.looseObject({
      total_paise: z.number(),
      unit_min_paise: z.number(),
      unit_max_paise: z.number(),
      at_or_above_minimum: z.boolean(),
      test_money: z.boolean(),
    }),
  ),
  capacity: z.optional(z.looseObject({ signed_qty: z.number(), this_share: z.number(), remaining_after: z.number() })),
  fee: z.looseObject({ fee_bps: z.number(), paid_by: z.string(), taken_from_maker_price: z.optional(z.boolean()) }),
  time: z.looseObject({ ready_by: z.string(), deliver_by: z.string(), start_by: z.string() }),
  payment: z.looseObject({ when: z.string(), if_withdrawn: z.optional(z.string()) }),
  quality: z.array(z.string()),
  packaging: z.string(),
  contact: z.string(),
  demo: z.looseObject({ signature: z.string(), simulated: z.boolean() }),
});
export type Terms = z.infer<typeof Terms>;

export const Detail = z.looseObject({
  ...Summary.shape,
  terms: Terms,
  terms_hash: z.string(),
  signature_method: z.nullable(z.string()),
  signature_label: z.string(),
  signature_label_kn: z.string(),
  declined_reason: z.nullable(z.string()),
  read_back_heard: z.boolean(),
});
export type Detail = z.infer<typeof Detail>;

const List = z.looseObject({ items: z.array(Summary) });
const ReadBack = z.looseObject({ text: z.string(), label: z.string(), lang: z.string() });
export const Check = z.looseObject({
  ok: z.boolean(),
  reasons: z.array(z.looseObject({ code: z.string(), en: z.string(), kn: z.string() })),
});
export const Verify = z.looseObject({ ok: z.boolean(), terms_unchanged: z.boolean(), message: z.string() });
export type Verify = z.infer<typeof Verify>;

const BuyerCounts = z.looseObject({
  order_id: z.string(),
  makers: z.number(),
  signed: z.number(),
  waiting: z.number(),
  deliver_by: z.nullable(z.string()),
});

export const DECLINE_REASONS = ["PRICE", "QTY", "DATE", "BUSY", "OTHER"] as const;

export const listMine = (signal?: AbortSignal) => get("/v1/order-mandates", List, signal).then((r) => r.items);
export const getOne = (id: string, signal?: AbortSignal) => get(`/v1/order-mandates/${enc(id)}`, Detail, signal);
export const getVerify = (id: string, signal?: AbortSignal) => get(`/v1/order-mandates/${enc(id)}/verify`, Verify, signal);
export const getOfOrder = (orderId: string, signal?: AbortSignal) =>
  get(`/v1/orders/${enc(orderId)}/order-mandates`, List, signal).then((r) => r.items);
export const getBuyerCounts = (orderId: string, signal?: AbortSignal) =>
  get(`/v1/orders/${enc(orderId)}/order-mandates`, BuyerCounts, signal);

export const readBack = (id: string, lang: "kn" | "en", key: string) =>
  call("POST", `/v1/order-mandates/${enc(id)}/read-back`, { body: { lang }, idempotencyKey: key }).then((r) =>
    parse(ReadBack, r.data, "read-back"),
  );
export const sign = (id: string, code: string, key: string) =>
  call("POST", `/v1/order-mandates/${enc(id)}/sign`, { body: { code }, idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );
export const decline = (id: string, reason: string, key: string) =>
  call("POST", `/v1/order-mandates/${enc(id)}/decline`, { body: { reason }, idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );
export const ask = (id: string, text: string, key: string) =>
  call("POST", `/v1/order-mandates/${enc(id)}/question`, { body: { text }, idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );
export const withdraw = (id: string, key: string) =>
  call("POST", `/v1/order-mandates/${enc(id)}/withdraw`, { idempotencyKey: key }).then((r) => r.data as Record<string, unknown>);
export const issue = (orderId: string, makerId: string, key: string) =>
  call("POST", `/v1/orders/${enc(orderId)}/order-mandates/issue`, { body: { maker_id: makerId }, idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );

/** The PDF is made on the server from the stored terms; this only fetches it with the signed-in headers. */
export async function fetchPdf(id: string): Promise<Blob> {
  const res = await fetch(`${API_BASE}/v1/order-mandates/${enc(id)}/pdf`, { headers: authHeaders() });
  if (!res.ok) throw new Error(String(res.status));
  return res.blob();
}
