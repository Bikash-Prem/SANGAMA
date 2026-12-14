/** Mandate signing from the app: the same draft + confirm ("1") the phone call uses. */
import { z } from "zod/mini";
import { call, requestId } from "../../api/client";
import { get, parse } from "../../api/endpoints";

const enc = encodeURIComponent;

const Draft = z.looseObject({ draft_id: z.string() });
const Confirmed = z.looseObject({ draft_id: z.string(), status: z.string(), mandate_id: z.optional(z.string()) });

export const Signals = z.looseObject({
  design_class: z.string(),
  headroom: z.string(),
  price_range: z.nullable(z.looseObject({ low_paise: z.number(), high_paise: z.number() })),
  my_floor_paise: z.optional(z.nullable(z.number())),
});
export type Signals = z.infer<typeof Signals>;

export type Terms = { maker_id: string; design_class: string; qty: number; ready_by: string; floor_paise: number; valid_days: number };

export const getSignals = (designClass: string, signal?: AbortSignal) => get(`/v1/signals/${enc(designClass)}`, Signals, signal);

/** Draft the terms, then confirm them with "1": the in-app equivalent of pressing 1 on the call. */
export async function signMandate(terms: Terms, key: string): Promise<z.infer<typeof Confirmed>> {
  const d = await call("POST", "/v1/mandates/drafts", { body: terms, idempotencyKey: `${key}-draft` });
  const draft = parse(Draft, d.data, "mandate draft");
  const c = await call("POST", `/v1/mandates/drafts/${enc(draft.draft_id)}/confirm`, {
    body: { digit: "1", call_ref: `app:${requestId()}` },
    idempotencyKey: `${key}-confirm`,
  });
  return parse(Confirmed, c.data, "mandate confirm");
}

export const revokeMandate = (mandateId: string, key: string) =>
  call("POST", `/v1/mandates/${enc(mandateId)}/revoke`, { body: { reason: "withdrawn by the maker in the app" }, idempotencyKey: key });
