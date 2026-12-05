/**
 * Zod schemas for API responses. OpenAPI declares most responses as untyped JSON, so these are
 * the runtime contract: written from live payloads of the real API (see docs/WIRING.md), with
 * `.passthrough()` so additive server fields never break the UI.
 */
import { z } from "zod";

export const ORDER_STATES = [
  "REQUESTED",
  "SOURCING",
  "QUOTED",
  "APPROVED",
  "IN_PRODUCTION",
  "RE_PLANNING",
  "QUALITY_CHECK",
  "SETTLED",
  "LAPSED",
] as const;
export const OrderState = z.enum(ORDER_STATES);
export type OrderState = z.infer<typeof OrderState>;

export const Meta = z
  .object({
    version: z.string(),
    env: z.string(),
    dev_sign_in: z.boolean(),
    payments: z.string(),
    synthetic_data: z.boolean(),
  })
  .passthrough();
export type Meta = z.infer<typeof Meta>;

export const Craft = z
  .object({
    craft_id: z.string(),
    name: z.string(),
    medium: z.string(),
    stages: z.array(z.tuple([z.string(), z.number()])),
    attributes: z.record(z.object({ required: z.boolean().optional(), enum: z.array(z.string()).optional() }).passthrough()),
    credential_types: z.array(z.string()).default([]),
  })
  .passthrough();
export const ClusterRow = z
  .object({ cluster_id: z.string(), name: z.string(), craft_id: z.string(), fee_bps: z.number(), max_share_bps: z.number() })
  .passthrough();
export const DesignRow = z
  .object({
    design_class: z.string(),
    craft_id: z.string(),
    cluster_id: z.string(),
    name: z.string(),
    attributes: z.record(z.unknown()).default({}),
    labels: z.array(z.unknown()).default([]),
  })
  .passthrough();
export const Catalog = z
  .object({ crafts: z.array(Craft), clusters: z.array(ClusterRow), designs: z.array(DesignRow) })
  .passthrough();
export type Catalog = z.infer<typeof Catalog>;
export type DesignRow = z.infer<typeof DesignRow>;

const StageProgress = z.object({ stage: z.string(), done: z.number(), of: z.number() });
export const TimelineEntry = z.object({ at: z.string(), event: z.string(), text: z.string() }).passthrough();
export type TimelineEntry = z.infer<typeof TimelineEntry>;

export const BuyerQuote = z
  .object({
    price_paise: z.number(),
    qty: z.number(),
    p_on_time: z.number().nullable().optional(),
    p_on_time_note: z.string().optional(),
    maker_count: z.number().optional(),
    buyer_accepted: z.boolean(),
    history_deliveries: z.number().default(0),
    expires_at: z.string().nullable().optional(),
  })
  .passthrough();
export type BuyerQuote = z.infer<typeof BuyerQuote>;

export const BuyerOrder = z
  .object({
    order_id: z.string(),
    state: OrderState,
    design_class: z.string(),
    qty: z.number(),
    deadline: z.string(),
    sourcing_deadline: z.string().nullable().optional(),
    firm_qty: z.number(),
    sourcing_qty: z.number(),
    parent_id: z.string().nullable().optional(),
    children: z.array(z.string()).default([]),
    version: z.number(),
    labels: z.array(z.unknown()).default([]),
    design_name: z.string().optional(),
    progress: z.object({ stages: z.array(StageProgress), finished: z.number() }).passthrough().optional(),
    timeline: z.array(TimelineEntry).default([]),
    status_text: z.string().optional(),
    options: z.array(z.string()).default([]),
    quote: BuyerQuote.optional(),
  })
  .passthrough();
export type BuyerOrder = z.infer<typeof BuyerOrder>;

export const Page = <T extends z.ZodTypeAny>(item: T) =>
  z.object({ items: z.array(item), next_cursor: z.string().nullable().optional() }).passthrough();

/** Result of the deterministic guard (POST /quote, /revise). `reason` is rendered verbatim. */
export const GuardResult = z
  .object({
    ok: z.boolean(),
    decision: z.string(),
    reason: z.string().default(""),
    earliest_full_date: z.string().nullable().optional(),
    order: z.record(z.unknown()).optional(),
  })
  .passthrough();
export type GuardResult = z.infer<typeof GuardResult>;

export const BoardLine = z
  .object({ maker_id: z.string(), mandate_id: z.string(), qty: z.number(), approved: z.boolean() })
  .passthrough();
export const BoardEvent = z
  .object({ seq: z.number(), type: z.string(), actor: z.string(), at: z.string(), hash: z.string() })
  .passthrough();
export const BoardOrder = z
  .object({
    order_id: z.string(),
    state: OrderState,
    design_class: z.string(),
    qty: z.number(),
    design_name: z.string().optional(),
    price_paise: z.number().nullable(),
    deadline: z.string(),
    version: z.number(),
    firm_qty: z.number(),
    gap_qty: z.number(),
    last_refusal: z.string().default(""),
    buyer_accepted: z.boolean(),
    p_on_time: z.number().nullable(),
    lines: z.array(BoardLine),
    stages_done: z.record(z.unknown()).default({}),
    delivered: z.array(z.unknown()).default([]),
    missed_checkins: z.record(z.unknown()).default({}),
    withdrawn: z.array(z.unknown()).default([]),
    qc: z.record(z.unknown()).default({}),
    pending_adjustments: z.number().default(0),
    events: z.array(BoardEvent).optional(),
  })
  .passthrough();
export type BoardOrder = z.infer<typeof BoardOrder>;

export const BoardSummary = z
  .object({
    by_state: z.record(z.number()),
    open_orders: z.number(),
    pieces_to_source: z.number(),
    missed_checkins: z.number(),
    maker_approvals_pending: z.number(),
    quality_queue: z.number(),
    total_orders: z.number(),
  })
  .passthrough();
export type BoardSummary = z.infer<typeof BoardSummary>;

export const Mandate = z
  .object({
    mandate_id: z.string(),
    design_class: z.string(),
    qty: z.number(),
    committed_qty: z.number(),
    ready_by: z.string(),
    floor_paise: z.number(),
    expires_at: z.string(),
    revoked: z.boolean(),
  })
  .passthrough();
export type Mandate = z.infer<typeof Mandate>;

const Loose = z.record(z.unknown());
export const MakerPending = z
  .object({ maker_id: z.string(), lines: z.array(Loose), active: z.array(Loose), adjustments: z.array(Loose) })
  .passthrough();
export type MakerPending = z.infer<typeof MakerPending>;

export const Me = z.object({ role: z.string(), actor_id: z.string(), cluster: z.string().nullable().optional() }).passthrough();
export const OtpChallenge = z.object({ challenge_id: z.string(), expires_in: z.number(), channel: z.string() }).passthrough();
export const TokenPair = z
  .object({ access_token: z.string(), refresh_token: z.string(), token_type: z.string(), expires_in: z.number(), role: z.string() })
  .passthrough();
export type TokenPair = z.infer<typeof TokenPair>;

// ---------------------------------------------------------------- frontend gap routes (G1-G12)
export const PublicCapacity = z
  .object({ cluster: z.string(), firm_qty: z.number(), sourcing_qty: z.number(), open_orders: z.number(), as_of: z.string(), synthetic: z.boolean().optional() })
  .passthrough();
export type PublicCapacity = z.infer<typeof PublicCapacity>;
export const PublicVillage = z.object({ name: z.string(), lat: z.number(), lon: z.number(), active_mandates: z.number().nullable() }).passthrough();
export const PublicCluster = z
  .object({ id: z.string(), name: z.string(), district: z.string(), lat: z.number(), lon: z.number(), villages: z.array(PublicVillage), active_mandates: z.number().nullable() })
  .passthrough();
export type PublicCluster = z.infer<typeof PublicCluster>;

export const Earnings = z
  .object({
    maker_id: z.string(),
    currency: z.string(),
    paid_paise: z.number(),
    pending_paise: z.number(),
    orders: z.array(z.object({ order_id: z.string(), design_class: z.string(), state: z.string(), qty: z.number(), paid_paise: z.number(), pending_paise: z.number() }).passthrough()),
    note: z.string().optional(),
  })
  .passthrough();
export type Earnings = z.infer<typeof Earnings>;
export const Contact = z.object({ name: z.string(), phone_masked: z.string(), tel: z.string(), cluster: z.string().optional() }).passthrough();
export type Contact = z.infer<typeof Contact>;
export const PassportRef = z.object({ passport_id: z.string(), url: z.string() }).passthrough();
export const PublicMaker = z.object({ first_name: z.string(), initials: z.string(), village: z.string().nullable().optional() }).passthrough();
export type PublicMaker = z.infer<typeof PublicMaker>;

export const DEMO_STEPS = ["request_300", "fifth_maker_signs", "quote", "buyer_accept", "maker_approvals", "withdrawal", "replan", "quality", "settle", "passport"] as const;
export type DemoStep = (typeof DEMO_STEPS)[number];
export const DemoReset = z.object({ seeded: z.record(z.unknown()), synthetic: z.boolean() }).passthrough();
export const DemoStepResult = z
  .object({ step: z.string(), ok: z.boolean(), result: z.record(z.unknown()), order_id: z.string().nullable().optional(), idempotent_replay: z.boolean().optional() })
  .passthrough();
export type DemoStepResult = z.infer<typeof DemoStepResult>;
export const OtpOutbox = z.object({ phone_masked: z.string(), code: z.string(), message: z.string(), synthetic: z.boolean() }).passthrough();
