/**
 * Zod schemas for API responses. OpenAPI declares most responses as untyped JSON, so these are
 * the runtime contract: written from live payloads of the real API (see docs/WIRING.md), with
 * `z.looseObject(.shape)` so additive server fields never break the UI.
 */
import { z } from "zod/mini";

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

export const Meta = z.looseObject({
  version: z.string(),
  env: z.string(),
  dev_sign_in: z.boolean(),
  payments: z.string(),
  synthetic_data: z.boolean(),
  sign_in: z.optional(z.array(z.string())),
  google_client_id: z.optional(z.nullable(z.string())),
  test_codes: z.optional(z.boolean()),
});
export type Meta = z.infer<typeof Meta>;

export const Craft = z.looseObject({
  craft_id: z.string(),
  name: z.string(),
  medium: z.string(),
  stages: z.array(z.tuple([z.string(), z.number()])),
  attributes: z.record(z.string(), z.looseObject({ required: z.optional(z.boolean()), enum: z.optional(z.array(z.string())) })),
  credential_types: z._default(z.array(z.string()), []),
});
export const ClusterRow = z.looseObject({
  cluster_id: z.string(),
  name: z.string(),
  craft_id: z.string(),
  fee_bps: z.number(),
  max_share_bps: z.number(),
});
export const DesignRow = z.looseObject({
  design_class: z.string(),
  craft_id: z.string(),
  cluster_id: z.string(),
  name: z.string(),
  attributes: z._default(z.record(z.string(), z.unknown()), {}),
  labels: z._default(z.array(z.unknown()), []),
});
export const Catalog = z.looseObject({ crafts: z.array(Craft), clusters: z.array(ClusterRow), designs: z.array(DesignRow) });
export type Catalog = z.infer<typeof Catalog>;
export type DesignRow = z.infer<typeof DesignRow>;

const StageProgress = z.object({ stage: z.string(), done: z.number(), of: z.number() });
export const TimelineEntry = z.looseObject({ at: z.string(), event: z.string(), text: z.string() });
export type TimelineEntry = z.infer<typeof TimelineEntry>;

export const BuyerQuote = z.looseObject({
  price_paise: z.number(),
  qty: z.number(),
  p_on_time: z.optional(z.nullable(z.number())),
  p_on_time_note: z.optional(z.string()),
  maker_count: z.optional(z.number()),
  buyer_accepted: z.boolean(),
  history_deliveries: z._default(z.number(), 0),
  expires_at: z.optional(z.nullable(z.string())),
});
export type BuyerQuote = z.infer<typeof BuyerQuote>;

export const BuyerOrder = z.looseObject({
  order_id: z.string(),
  state: OrderState,
  design_class: z.string(),
  qty: z.number(),
  deadline: z.string(),
  sourcing_deadline: z.optional(z.nullable(z.string())),
  firm_qty: z.number(),
  sourcing_qty: z.number(),
  parent_id: z.optional(z.nullable(z.string())),
  children: z._default(z.array(z.string()), []),
  version: z.number(),
  labels: z._default(z.array(z.unknown()), []),
  design_name: z.optional(z.string()),
  progress: z.optional(z.looseObject({ stages: z.array(StageProgress), finished: z.number() })),
  timeline: z._default(z.array(TimelineEntry), []),
  status_text: z.optional(z.string()),
  options: z._default(z.array(z.string()), []),
  quote: z.optional(BuyerQuote),
});
export type BuyerOrder = z.infer<typeof BuyerOrder>;

export const Page = <T extends z.ZodMiniType>(item: T) =>
  z.looseObject({ items: z.array(item), next_cursor: z.optional(z.nullable(z.string())) });

/** Result of the deterministic guard (POST /quote, /revise). `reason` is rendered verbatim. */
export const GuardResult = z.looseObject({
  ok: z.boolean(),
  decision: z.string(),
  reason: z._default(z.string(), ""),
  earliest_full_date: z.optional(z.nullable(z.string())),
  order: z.optional(z.record(z.string(), z.unknown())),
});
export type GuardResult = z.infer<typeof GuardResult>;

export const BoardLine = z.looseObject({ maker_id: z.string(), mandate_id: z.string(), qty: z.number(), approved: z.boolean() });
export const BoardEvent = z.looseObject({ seq: z.number(), type: z.string(), actor: z.string(), at: z.string(), hash: z.string() });
export const BoardOrder = z.looseObject({
  order_id: z.string(),
  state: OrderState,
  design_class: z.string(),
  qty: z.number(),
  design_name: z.optional(z.string()),
  price_paise: z.nullable(z.number()),
  deadline: z.string(),
  version: z.number(),
  firm_qty: z.number(),
  gap_qty: z.number(),
  last_refusal: z._default(z.string(), ""),
  buyer_accepted: z.boolean(),
  p_on_time: z.nullable(z.number()),
  lines: z.array(BoardLine),
  stages_done: z._default(z.record(z.string(), z.unknown()), {}),
  delivered: z._default(z.array(z.unknown()), []),
  missed_checkins: z._default(z.record(z.string(), z.unknown()), {}),
  withdrawn: z._default(z.array(z.unknown()), []),
  qc: z._default(z.record(z.string(), z.unknown()), {}),
  pending_adjustments: z._default(z.number(), 0),
  events: z.optional(z.array(BoardEvent)),
});
export type BoardOrder = z.infer<typeof BoardOrder>;

export const BoardSummary = z.looseObject({
  by_state: z.record(z.string(), z.number()),
  open_orders: z.number(),
  pieces_to_source: z.number(),
  missed_checkins: z.number(),
  maker_approvals_pending: z.number(),
  quality_queue: z.number(),
  total_orders: z.number(),
});
export type BoardSummary = z.infer<typeof BoardSummary>;

export const Mandate = z.looseObject({
  mandate_id: z.string(),
  design_class: z.string(),
  qty: z.number(),
  committed_qty: z.number(),
  ready_by: z.string(),
  floor_paise: z.number(),
  expires_at: z.string(),
  revoked: z.boolean(),
});
export type Mandate = z.infer<typeof Mandate>;

const Loose = z.record(z.string(), z.unknown());
export const MakerPending = z.looseObject({
  maker_id: z.string(),
  lines: z.array(Loose),
  active: z.array(Loose),
  adjustments: z.array(Loose),
});
export type MakerPending = z.infer<typeof MakerPending>;

export const Me = z.looseObject({
  role: z.string(),
  actor_id: z.string(),
  cluster: z.optional(z.nullable(z.string())),
  display: z.optional(z.nullable(z.string())),
});
export const OtpChallenge = z.looseObject({ challenge_id: z.string(), expires_in: z.number(), channel: z.string() });
export const TokenPair = z.looseObject({
  access_token: z.string(),
  refresh_token: z.string(),
  token_type: z.string(),
  expires_in: z.number(),
  role: z.string(),
});
export type TokenPair = z.infer<typeof TokenPair>;

// ---------------------------------------------------------------- frontend gap routes (G1-G12)
export const PublicCapacity = z.looseObject({
  cluster: z.string(),
  firm_qty: z.number(),
  sourcing_qty: z.number(),
  open_orders: z.number(),
  as_of: z.string(),
  synthetic: z.optional(z.boolean()),
});
export type PublicCapacity = z.infer<typeof PublicCapacity>;
export const PublicVillage = z.looseObject({ name: z.string(), lat: z.number(), lon: z.number(), active_mandates: z.nullable(z.number()) });
export const PublicCluster = z.looseObject({
  id: z.string(),
  name: z.string(),
  district: z.string(),
  lat: z.number(),
  lon: z.number(),
  villages: z.array(PublicVillage),
  active_mandates: z.nullable(z.number()),
});
export type PublicCluster = z.infer<typeof PublicCluster>;

export const Earnings = z.looseObject({
  maker_id: z.string(),
  currency: z.string(),
  paid_paise: z.number(),
  pending_paise: z.number(),
  orders: z.array(
    z.looseObject({
      order_id: z.string(),
      design_class: z.string(),
      state: z.string(),
      qty: z.number(),
      paid_paise: z.number(),
      pending_paise: z.number(),
    }),
  ),
  note: z.optional(z.string()),
});
export type Earnings = z.infer<typeof Earnings>;
export const Contact = z.looseObject({ name: z.string(), phone_masked: z.string(), tel: z.string(), cluster: z.optional(z.string()) });
export type Contact = z.infer<typeof Contact>;
export const PassportRef = z.looseObject({ passport_id: z.string(), url: z.string() });
export const PublicMaker = z.looseObject({ first_name: z.string(), initials: z.string(), village: z.optional(z.nullable(z.string())) });
export type PublicMaker = z.infer<typeof PublicMaker>;

export const DEMO_STEPS = [
  "request_300",
  "fifth_maker_signs",
  "quote",
  "buyer_accept",
  "maker_approvals",
  "withdrawal",
  "replan",
  "quality",
  "settle",
  "passport",
] as const;
export type DemoStep = (typeof DEMO_STEPS)[number];
export const DemoReset = z.looseObject({ seeded: z.record(z.string(), z.unknown()), synthetic: z.boolean() });
export const DemoStepResult = z.looseObject({
  step: z.string(),
  ok: z.boolean(),
  result: z.record(z.string(), z.unknown()),
  order_id: z.optional(z.nullable(z.string())),
  idempotent_replay: z.optional(z.boolean()),
});
export type DemoStepResult = z.infer<typeof DemoStepResult>;
export const OtpOutbox = z.looseObject({ phone_masked: z.string(), code: z.string(), message: z.string(), synthetic: z.boolean() });

// ---------------------------------------------------------------- shop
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
  items: z.array(
    z.looseObject({ product_id: z.string(), title: z.string(), image: z.string(), qty: z.number(), price_paise: z.number() }),
  ),
  total_paise: z.number(),
  history: z.array(z.looseObject({ status: ShopStatus, at: z.string() })),
  created_at: z.string(),
  expected_by: z.string(),
  cancellable: z.boolean(),
  address: z.optional(ShopAddress),
});
export type ShopOrder = z.infer<typeof ShopOrder>;
export const ShopOrderList = z.looseObject({ items: z.array(ShopOrder) });
