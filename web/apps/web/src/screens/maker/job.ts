/** Narrowing for the loose `lines` / `active` items of GET /v1/makers/{id}/pending. */
export type Job = {
  orderId: string;
  designClass: string;
  qty: number;
  deadline: string;
  unitPayPaise: number;
  state: string;
  stages: string[];
  stagesDone: Record<string, number>;
  awaiting: boolean;
};

function str(v: unknown, d = ""): string {
  return typeof v === "string" ? v : d;
}
function n(v: unknown): number {
  return typeof v === "number" && Number.isFinite(v) ? v : 0;
}

export function toJob(raw: Record<string, unknown>, awaiting: boolean): Job | null {
  const orderId = str(raw.order_id);
  if (!orderId) return null;
  const done: Record<string, number> = {};
  if (raw.stages_done && typeof raw.stages_done === "object") {
    for (const [k, v] of Object.entries(raw.stages_done as Record<string, unknown>)) done[k] = n(v);
  }
  return {
    orderId,
    designClass: str(raw.design_class),
    qty: n(raw.qty),
    deadline: str(raw.deadline),
    unitPayPaise: n(raw.unit_pay_paise),
    state: str(raw.state),
    stages: Array.isArray(raw.stages) ? raw.stages.filter((s): s is string => typeof s === "string") : [],
    stagesDone: done,
    awaiting,
  };
}

/** "channapatna-rattle-v1" -> "Channapatna rattle" (not translated: it is a catalogue id). */
export function designName(dc: string): string {
  const s = dc.replace(/-v\d+$/, "").replace(/-/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export const CHECKIN_STATES = ["IN_PRODUCTION", "QUALITY_CHECK", "RE_PLANNING"];

export function lineSegment(orderId: string, makerId: string, kind: "approve" | "decline" | "checkin" | "withdraw"): string {
  return `/v1/orders/${encodeURIComponent(orderId)}/makers/${encodeURIComponent(makerId)}/${kind}`;
}

/** Day-month-year with a space-separated, locale-correct month (kn-IN: "5 ಜನವರಿ 2027"). */
export function day(iso: string | null | undefined, lang = "en"): string {
  if (!iso) return "—";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  if (Number.isNaN(d.getTime())) return iso;
  const parts = new Intl.DateTimeFormat(lang === "kn" ? "kn-IN" : "en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  }).formatToParts(d);
  const g = (t: string) => parts.find((p) => p.type === t)?.value ?? "";
  return `${g("day")} ${g("month")} ${g("year")}`;
}
