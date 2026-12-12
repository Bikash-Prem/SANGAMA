/**
 * Admin wrappers missing from src/api/endpoints.ts (requested in design/shared-requests.md, "admin").
 * Shapes checked against api/routes/admin.py, api/routes/makers.py and the live API.
 */
import { z } from "zod/mini";
import { call } from "../../api/client";
import { ApiError } from "../../api/errors";

const enc = encodeURIComponent;

function parse<T extends z.ZodMiniType>(schema: T, data: unknown, what: string): z.infer<T> {
  const r = schema.safeParse(data);
  if (!r.success) throw new ApiError("bad_response", 200, null, `The server sent an unexpected ${what} response.`);
  return r.data;
}

export const ClusterBody = z.object({ name: z.string(), craft_id: z.string(), fee_bps: z.number(), max_share_bps: z.number() });
export type ClusterBody = z.infer<typeof ClusterBody>;

export const putCluster = (id: string, body: ClusterBody, key: string) =>
  call("PUT", `/v1/admin/clusters/${enc(id)}`, { body, idempotencyKey: key }).then((r) => r.data);

export type CraftBody = {
  name: string;
  medium: string;
  stages: [string, number][];
  attributes: Record<string, unknown>;
  credential_types: string[];
};
export const putCraft = (id: string, body: CraftBody, key: string) =>
  call("PUT", `/v1/admin/crafts/${enc(id)}`, { body, idempotencyKey: key }).then((r) => r.data);

export const Flag = z.object({ enabled: z.boolean(), rollout_pct: z.number() });
export type Flag = z.infer<typeof Flag>;
export const getFlags = (signal?: AbortSignal) =>
  call("GET", "/v1/admin/flags", { signal }).then((r) => parse(z.record(z.string(), Flag), r.data, "flags"));
export const putFlag = (key: string, body: Flag, idem: string) =>
  call("PUT", `/v1/admin/flags/${enc(key)}`, { body, idempotencyKey: idem }).then((r) => parse(z.looseObject(Flag.shape), r.data, "flag"));

export const DataRequest = z.object({
  request_id: z.string(),
  maker_id: z.string(),
  kind: z.string(),
  status: z.string(),
  created_at: z.string(),
});
export type DataRequest = z.infer<typeof DataRequest>;
export const getDataRequests = (signal?: AbortSignal) =>
  call("GET", "/v1/admin/data-requests", { signal }).then(
    (r) => parse(z.object({ items: z.array(DataRequest) }), r.data, "data requests").items,
  );

export const MakerRow = z.looseObject({
  maker_id: z.string(),
  display_name: z.nullable(z.string()),
  cluster: z.nullable(z.string()),
  active_mandates: z.number(),
  signed_qty: z.number(),
});
export type MakerRow = z.infer<typeof MakerRow>;
export const listMakers = (signal?: AbortSignal) =>
  call("GET", "/v1/makers", { signal }).then((r) => parse(z.object({ items: z.array(MakerRow) }), r.data, "maker directory").items);

export const Consents = z.object({
  maker_id: z.string(),
  consents: z.record(z.string(), z.boolean()),
  purposes: z.record(z.string(), z.string()),
});
export type Consents = z.infer<typeof Consents>;
export const getConsents = (makerId: string, signal?: AbortSignal) =>
  call("GET", `/v1/makers/${enc(makerId)}/consents`, { signal }).then((r) => parse(Consents, r.data, "consents"));

/** GET, but it writes an EXPORT data request, so the UI treats it as an action. */
export const exportMaker = (makerId: string) =>
  call<Record<string, unknown>>("GET", `/v1/makers/${enc(makerId)}/export`).then((r) => r.data);

export const eraseMaker = (makerId: string, key: string) =>
  call("POST", `/v1/makers/${enc(makerId)}/erase`, { idempotencyKey: key }).then((r) =>
    parse(z.looseObject({ maker_id: z.string(), erased: z.boolean() }), r.data, "erase"),
  );

export const exportBuyer = (login: string) =>
  call<Record<string, unknown>>("POST", "/v1/admin/buyers/export", { body: { login } }).then((r) => r.data);

export const eraseBuyer = (login: string, key: string) =>
  call("POST", "/v1/admin/buyers/erase", { body: { login }, idempotencyKey: key }).then((r) =>
    parse(z.looseObject({ user_id: z.string(), erased: z.boolean() }), r.data, "erase buyer"),
  );

export const AuditVerify = z.object({
  ok: z.boolean(),
  checked: z.number(),
  first_bad_seq: z.nullable(z.number()),
  reason: z._default(z.nullable(z.string()), ""),
});
export type AuditVerify = z.infer<typeof AuditVerify>;
export const verifyAudit = (signal?: AbortSignal) =>
  call("GET", "/v1/admin/audit/verify", { signal }).then((r) => parse(AuditVerify, r.data, "audit"));

const MaybeNum = z.nullable(z.number());
export const PilotMetrics = z.looseObject({
  label: z.string(),
  mandate_completion_s: z.object({ median: MaybeNum, n: z.number() }),
  guard_refusal_rate: MaybeNum,
  quote_to_order_rate: MaybeNum,
  on_time_rate: MaybeNum,
  forecast_calibration: z.nullable(z.looseObject({ brier: z.number() })),
  maker_earnings_vs_prior: z.object({ median_ratio: MaybeNum, n: z.number(), basis: z.string() }),
});
export type PilotMetrics = z.infer<typeof PilotMetrics>;
export const getPilotMetrics = (signal?: AbortSignal) =>
  call("GET", "/v1/admin/metrics/pilot", { signal }).then((r) => parse(PilotMetrics, r.data, "pilot metrics"));

export const qk = {
  catalog: ["catalog"] as const,
  flags: ["admin", "flags"] as const,
  dataRequests: ["admin", "data-requests"] as const,
  makers: ["admin", "makers"] as const,
  consents: (id: string) => ["admin", "consents", id] as const,
  audit: ["admin", "audit"] as const,
  pilot: ["admin", "pilot"] as const,
};
