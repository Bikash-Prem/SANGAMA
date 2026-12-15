/** Product reviews: schemas and calls. The server computes every average; the UI only draws what it is given. */
import { z } from "zod/mini";
import { API_BASE, authHeaders, call } from "../../api/client";
import { get, parse } from "../../api/endpoints";

const enc = encodeURIComponent;

export const TAGS = ["as_described", "good_packaging", "on_time", "good_value", "well_made"] as const;
export const REPORT_REASONS = ["ABUSIVE", "PERSONAL_DATA", "FAKE", "OFF_TOPIC", "OTHER"] as const;

export const Summary = z.looseObject({
  count: z.number(),
  average: z.nullable(z.number()),
  breakdown: z.record(z.string(), z.number()),
});
export type Summary = z.infer<typeof Summary>;

export const Review = z.looseObject({
  id: z.string(),
  product_id: z.string(),
  stars: z.number(),
  text: z.string(),
  tags: z.array(z.string()),
  photos: z.array(z.string()),
  label: z.string(),
  verified_order: z.boolean(),
  created_at: z.string(),
  edited: z.boolean(),
  reply: z.nullable(z.looseObject({ text: z.string(), at: z.string() })),
  is_demo: z.boolean(),
  demo_label: z.string(),
  demo_label_kn: z.string(),
  // Only on the buyer's own review and on the moderator's copy:
  status: z.optional(z.string()),
  hold_reason: z.optional(z.string()),
  order_id: z.optional(z.string()),
  can_edit: z.optional(z.boolean()),
  edit_until: z.optional(z.string()),
  reports: z.optional(z.number()),
  edits: z.optional(z.number()),
  product_title: z.optional(z.string()),
  report_reasons: z.optional(z.array(z.string())),
});
export type Review = z.infer<typeof Review>;

const Public = z.looseObject({ product_id: z.string(), summary: Summary, min_to_rank: z.number(), items: z.array(Review) });
const Mine = z.looseObject({ can_review: z.boolean(), order_ids: z.array(z.string()), reviews: z.array(Review) });
const Queue = z.looseObject({ items: z.array(Review) });
const History = z.looseObject({
  review: Review,
  edits: z.array(z.looseObject({ stars: z.number(), text: z.string(), tags: z.array(z.string()), edited_at: z.string() })),
});
const Photo = z.looseObject({ photo_id: z.string() });
const Theirs = z.looseObject({ items: z.array(Review) });

export const getReviews = (productId: string, signal?: AbortSignal) => get(`/v1/public/products/${enc(productId)}/reviews`, Public, signal);
export const getMine = (productId: string, signal?: AbortSignal) => get(`/v1/products/${enc(productId)}/my-review`, Mine, signal);
export const getQueue = (signal?: AbortSignal) => get("/v1/reviews/queue", Queue, signal).then((r) => r.items);
export const getHistory = (id: string, signal?: AbortSignal) => get(`/v1/reviews/${enc(id)}/history`, History, signal);
export const getSellerReviews = (signal?: AbortSignal) => get("/v1/seller/reviews", Theirs, signal).then((r) => r.items);

export type NewReview = {
  order_id: string;
  stars: number;
  text: string;
  tags: string[];
  photo_ids: string[];
  photo_consent: boolean;
  show_name: boolean;
};
export const writeReview = (productId: string, body: NewReview, key: string) =>
  call("POST", `/v1/products/${enc(productId)}/reviews`, { body, idempotencyKey: key }).then((r) => parse(Review, r.data, "review"));
export const editReview = (id: string, body: { stars: number; text: string; tags: string[] }, key: string) =>
  call("PATCH", `/v1/reviews/${enc(id)}`, { body, idempotencyKey: key }).then((r) => parse(Review, r.data, "review"));
export const deleteReview = (id: string, key: string) => call("DELETE", `/v1/reviews/${enc(id)}`, { idempotencyKey: key });
export const replyReview = (id: string, text: string, key: string) =>
  call("POST", `/v1/reviews/${enc(id)}/reply`, { body: { text }, idempotencyKey: key });
export const reportReview = (id: string, reason: string, note: string, key: string) =>
  call("POST", `/v1/reviews/${enc(id)}/report`, { body: { reason, note }, idempotencyKey: key });
export const moderate = (id: string, action: "approve" | "hide" | "restore" | "dismiss", note: string, key: string) =>
  call("POST", `/v1/reviews/${enc(id)}/moderate`, { body: { action, note }, idempotencyKey: key });

/** One photo at a time, as the raw file; the server removes EXIF and checks it is a real image. */
export async function uploadPhoto(file: File): Promise<string> {
  const res = await fetch(`${API_BASE}/v1/review-photos`, {
    method: "POST",
    headers: { ...authHeaders(), "Content-Type": file.type },
    body: file,
  });
  if (!res.ok) throw new Error((await res.json().catch(() => ({ detail: "" }))).detail || String(res.status));
  return parse(Photo, await res.json(), "photo").photo_id;
}
