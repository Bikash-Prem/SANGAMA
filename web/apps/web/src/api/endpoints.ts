/**
 * Every API call the UI makes, typed and validated. Screens use these through TanStack Query
 * (reads) and useAction (writes). The mapping action -> endpoint -> UI lives in docs/WIRING.md.
 */
import { z } from "zod/mini";
import { API_BASE, call } from "./client";
import { ApiError } from "./errors";
import * as S from "./schemas";

function parse<T extends z.ZodMiniType>(schema: T, data: unknown, where: string): z.infer<T> {
  const r = schema.safeParse(data);
  if (!r.success) {
    throw new ApiError("bad_response", 200, null, `The server sent an unexpected response for ${where}.`);
  }
  return r.data;
}

async function get<T extends z.ZodMiniType>(path: string, schema: T, signal?: AbortSignal) {
  const { data } = await call(`GET`, path, { signal });
  return parse(schema, data, path);
}

const enc = encodeURIComponent;

// ---------------------------------------------------------------- public / meta
export const getMeta = (signal?: AbortSignal) => get("/v1/meta", S.Meta, signal);
export const getCatalog = (signal?: AbortSignal) => get("/v1/catalog", S.Catalog, signal);

// ---------------------------------------------------------------- auth
export const requestOtp = (login: string) =>
  call("POST", "/v1/auth/otp", { body: { login } }).then((r) => parse(S.OtpChallenge, r.data, "otp"));
export const verifyOtp = (challenge_id: string, code: string, login: string) =>
  call("POST", "/v1/auth/token", { body: { challenge_id, code, login } }).then((r) => parse(S.TokenPair, r.data, "token"));
export const googleSignIn = (id_token: string) =>
  call("POST", "/v1/auth/oidc", { body: { id_token } }).then((r) => parse(S.TokenPair, r.data, "token"));
export const getMe = (signal?: AbortSignal) => get("/v1/auth/me", S.Me, signal);

// ---------------------------------------------------------------- buyer
export const listBuyerOrders = (signal?: AbortSignal) => get("/v1/orders?limit=100", S.Page(S.BuyerOrder), signal);
export async function getBuyerOrder(id: string, signal?: AbortSignal) {
  const { data, etag } = await call("GET", `/v1/orders/${enc(id)}`, { signal });
  return { order: parse(S.BuyerOrder, data, "order"), etag };
}
export type NewOrder = { design_class: string; qty: number; deadline: string; sourcing_days?: number };
export const requestOrder = (body: NewOrder, key: string) =>
  call("POST", "/v1/orders", { body, idempotencyKey: key }).then((r) => parse(S.BuyerOrder, r.data, "new order"));
export const acceptQuote = (id: string, etag: string | null, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/accept`, { idempotencyKey: key, ifMatch: etag ?? undefined }).then(
    (r) => r.data as Record<string, unknown>,
  );
export type Revision = { qty?: number; deadline?: string; split?: boolean };
export const reviseOrder = (id: string, body: Revision, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/revise`, { body, idempotencyKey: key }).then((r) => r.data as Record<string, unknown>);

// ---------------------------------------------------------------- coordinator
export const getBoard = (state?: string, signal?: AbortSignal) =>
  get(`/v1/board?limit=200${state ? `&state=${enc(state)}` : ""}`, S.Page(S.BoardOrder), signal);
export const getBoardSummary = (signal?: AbortSignal) => get("/v1/board/summary", S.BoardSummary, signal);
export const getBoardOrder = (id: string, signal?: AbortSignal) => get(`/v1/board/${enc(id)}`, S.BoardOrder, signal);
export const quoteOrder = (id: string, price_paise: number, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/quote`, { body: { price_paise }, idempotencyKey: key }).then((r) =>
    parse(S.GuardResult, r.data, "quote"),
  );
export const startProduction = (id: string, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/start-production`, { idempotencyKey: key }).then((r) => r.data as Record<string, unknown>);
export const replanOrder = (id: string, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/replan`, { idempotencyKey: key }).then((r) => r.data as Record<string, unknown>);
export const startQc = (id: string, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/start-qc`, { idempotencyKey: key }).then((r) => r.data as Record<string, unknown>);
export const recordQuality = (id: string, makerId: string, result: "PASS" | "REWORK" | "REPLACE", notes: string, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/makers/${enc(makerId)}/quality`, { body: { result, notes }, idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );
export const settleOrder = (id: string, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/settle`, { idempotencyKey: key }).then((r) => r.data as Record<string, unknown>);
export const issuePassport = (id: string, key: string) =>
  call("POST", `/v1/orders/${enc(id)}/passport`, { idempotencyKey: key }).then((r) => r.data as Record<string, unknown>);
export const getQualityQueue = (signal?: AbortSignal) => get("/v1/quality/queue", S.Page(z.record(z.string(), z.unknown())), signal);

// ---------------------------------------------------------------- maker
export const getMakerPending = (makerId: string, signal?: AbortSignal) => get(`/v1/makers/${enc(makerId)}/pending`, S.MakerPending, signal);
export const getMakerMandates = (makerId: string, signal?: AbortSignal) =>
  get(`/v1/makers/${enc(makerId)}/mandates`, S.Page(S.Mandate), signal);
export const approveLine = (orderId: string, makerId: string, key: string) =>
  call("POST", `/v1/orders/${enc(orderId)}/makers/${enc(makerId)}/approve`, { idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );
export const declineLine = (orderId: string, makerId: string, key: string) =>
  call("POST", `/v1/orders/${enc(orderId)}/makers/${enc(makerId)}/decline`, { idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );
export const checkIn = (orderId: string, makerId: string, stages: Record<string, number>, key: string) =>
  call("POST", `/v1/orders/${enc(orderId)}/makers/${enc(makerId)}/checkin`, { body: { stages }, idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );
export const withdrawLine = (orderId: string, makerId: string, key: string) =>
  call("POST", `/v1/orders/${enc(orderId)}/makers/${enc(makerId)}/withdraw`, { idempotencyKey: key }).then(
    (r) => r.data as Record<string, unknown>,
  );

// ---------------------------------------------------------------- admin
export const getFlags = (signal?: AbortSignal) => call("GET", "/v1/admin/flags", { signal }).then((r) => r.data as Record<string, unknown>);
export const getDataRequests = (signal?: AbortSignal) =>
  call("GET", "/v1/admin/data-requests", { signal }).then((r) => r.data as Record<string, unknown>);
export const verifyAudit = (signal?: AbortSignal) =>
  call("GET", "/v1/admin/audit/verify", { signal }).then((r) => r.data as Record<string, unknown>);

// ---------------------------------------------------------------- gap routes (design/api-gaps.md)
export const getPublicCapacity = (signal?: AbortSignal) => get("/v1/public/capacity", S.PublicCapacity, signal);
export const getPublicClusters = (signal?: AbortSignal) => get("/v1/public/clusters", z.array(S.PublicCluster), signal);
export const getEarnings = (makerId: string, signal?: AbortSignal) => get(`/v1/makers/${enc(makerId)}/earnings`, S.Earnings, signal);
export const getContact = (makerId: string, signal?: AbortSignal) => get(`/v1/makers/${enc(makerId)}/contact`, S.Contact, signal);
export const getOrderPassport = (orderId: string, signal?: AbortSignal) =>
  get(`/v1/orders/${enc(orderId)}/passport`, S.PassportRef, signal);
export const getOrderMakers = (orderId: string, signal?: AbortSignal) =>
  get(`/v1/orders/${enc(orderId)}/makers`, z.array(S.PublicMaker), signal);
export const demoReset = (key: string, makers = 4) =>
  call("POST", `/v1/dev/demo/reset?makers=${makers}`, { idempotencyKey: key }).then((r) => parse(S.DemoReset, r.data, "demo reset"));
export const demoStep = (name: S.DemoStep, key: string) =>
  call("POST", `/v1/dev/demo/step/${enc(name)}`, { idempotencyKey: key }).then((r) => parse(S.DemoStepResult, r.data, `demo step ${name}`));
export const getOtpOutbox = (phone: string, signal?: AbortSignal) => get(`/v1/dev/otp-outbox?phone=${enc(phone)}`, S.OtpOutbox, signal);
/** Public passport JSON (served by the API outside /v1). */
export const getPassport = (pid: string, signal?: AbortSignal) =>
  call("GET", `/p/${enc(pid)}.json`, { signal }).then((r) => r.data as Record<string, unknown>);
export const passportQrUrl = (pid: string) => `${API_BASE}/p/${enc(pid)}/qr.svg`;
export const passportVoiceUrl = (pid: string, n: number) => `${API_BASE}/p/${enc(pid)}/voice/${n}`;

// ---------------------------------------------------------------- shop
export const listProducts = (params: { q?: string; category?: string } = {}, signal?: AbortSignal) => {
  const qs = new URLSearchParams();
  if (params.q) qs.set("q", params.q);
  if (params.category) qs.set("category", params.category);
  const tail = qs.toString();
  return get(`/v1/public/products${tail ? `?${tail}` : ""}`, S.ProductList, signal);
};
export const getProduct = (id: string, signal?: AbortSignal) => get(`/v1/public/products/${enc(id)}`, S.Product, signal);
export type NewShopOrder = { items: { product_id: string; qty: number }[]; address: S.ShopAddress; payment: "cod" };
export const placeShopOrder = (body: NewShopOrder, key: string) =>
  call("POST", "/v1/shop/orders", { body, idempotencyKey: key }).then((r) => parse(S.ShopOrder, r.data, "shop order"));
export const listShopOrders = (signal?: AbortSignal) => get("/v1/shop/orders", S.ShopOrderList, signal);
export const getShopOrder = (id: string, signal?: AbortSignal) => get(`/v1/shop/orders/${enc(id)}`, S.ShopOrder, signal);
export const cancelShopOrder = (id: string, key: string) =>
  call("POST", `/v1/shop/orders/${enc(id)}/cancel`, { idempotencyKey: key }).then((r) => parse(S.ShopOrder, r.data, "cancel"));
export const advanceShopOrder = (id: string, to: string, key: string) =>
  call("POST", `/v1/shop/orders/${enc(id)}/advance`, { body: { to }, idempotencyKey: key }).then((r) =>
    parse(S.ShopOrder, r.data, "advance"),
  );
