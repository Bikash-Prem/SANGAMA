/** Board model for the coordinator kanban: columns, attention rules, drag transitions, data loading. */
import type { TFunction } from "i18next";
import { call } from "../../api/client";
import { ApiError } from "../../api/errors";
import * as E from "../../api/endpoints";
import * as S from "../../api/schemas";

export type BoardOrder = S.BoardOrder;
export type ColumnId = "pending" | "confirmed" | "production" | "qc" | "dispatched" | "lapsed";

export const COLUMNS: { id: ColumnId; states: string[] }[] = [
  { id: "pending", states: ["REQUESTED", "SOURCING", "QUOTED"] },
  { id: "confirmed", states: ["APPROVED"] },
  { id: "production", states: ["IN_PRODUCTION", "RE_PLANNING"] },
  { id: "qc", states: ["QUALITY_CHECK"] },
  { id: "dispatched", states: ["SETTLED"] },
  { id: "lapsed", states: ["LAPSED"] },
];

export function columnOf(state: string): ColumnId {
  return COLUMNS.find((c) => c.states.includes(state))?.id ?? "pending";
}

/**
 * GET /v1/board accepts limit <= 100 (the shared getBoard asks for 200 and gets a 422), so this
 * follows next_cursor for up to 200 orders. Shared request filed in design/shared-requests.md.
 */
export async function fetchBoard(signal?: AbortSignal): Promise<BoardOrder[]> {
  const out: BoardOrder[] = [];
  let cursor: string | null | undefined;
  for (let page = 0; page < 2; page++) {
    const { data } = await call("GET", `/v1/board?limit=100${cursor ? `&cursor=${encodeURIComponent(cursor)}` : ""}`, { signal });
    const r = S.Page(S.BoardOrder).safeParse(data);
    if (!r.success) throw new ApiError("bad_response", 200, null, "The server sent an unexpected response for the board.");
    out.push(...r.data.items);
    cursor = r.data.next_cursor;
    if (!cursor) break;
  }
  return out;
}

/** Reasons an order needs a coordinator's attention. Empty list = fine. */
export function attentionReasons(o: BoardOrder, t: TFunction): string[] {
  const out: string[] = [];
  if (o.state === "SOURCING" && o.last_refusal) out.push(t("kanban.attn.refused"));
  if (o.state === "RE_PLANNING") out.push(t("kanban.attn.replanning"));
  const missed = Object.keys(o.missed_checkins ?? {}).length;
  if (missed > 0) out.push(t("kanban.attn.missed", { count: missed }));
  if (o.pending_adjustments > 0) out.push(t("kanban.attn.adjustments", { count: o.pending_adjustments }));
  return out;
}

export function needsAttention(o: BoardOrder): boolean {
  return (
    (o.state === "SOURCING" && !!o.last_refusal) ||
    o.state === "RE_PLANNING" ||
    Object.keys(o.missed_checkins ?? {}).length > 0 ||
    o.pending_adjustments > 0
  );
}

/** Active makers who have not reported their final stage (mirrors the server's start-qc rule). */
export function makersWaiting(o: BoardOrder): number {
  const active = new Set(o.lines.map((l) => l.maker_id));
  const delivered = new Set((o.delivered ?? []).map(String));
  return [...active].filter((m) => !delivered.has(m)).length;
}

export type Transition =
  | { ok: true; run: (key: string) => Promise<unknown>; verb: string }
  | { ok: false; reason: string };

/** The only moves with a real endpoint behind them. Everything else is refused with a reason. */
export function transition(o: BoardOrder, to: ColumnId, t: TFunction): Transition {
  const from = columnOf(o.state);
  if (from === to) return { ok: false, reason: t("kanban.move.same") };
  if (to === "lapsed" || from === "lapsed") return { ok: false, reason: t("kanban.move.lapsed") };
  if (from === "confirmed" && to === "production") {
    return { ok: true, verb: t("kanban.actions.startProduction"), run: (k) => E.startProduction(o.order_id, k) };
  }
  if (from === "production" && to === "qc") {
    if (o.state === "RE_PLANNING") return { ok: false, reason: t("kanban.move.replanFirst") };
    const waiting = makersWaiting(o);
    if (waiting > 0) return { ok: false, reason: t("kanban.move.waiting", { count: waiting }) };
    return { ok: true, verb: t("kanban.actions.startQc"), run: (k) => E.startQc(o.order_id, k) };
  }
  if (from === "qc" && to === "dispatched") {
    const active = [...new Set(o.lines.map((l) => l.maker_id))];
    const notPassed = active.filter((m) => o.qc?.[m] !== "PASS").length;
    if (notPassed > 0) return { ok: false, reason: t("kanban.move.notPassed", { count: notPassed }) };
    return { ok: true, verb: t("kanban.actions.settle"), run: (k) => E.settleOrder(o.order_id, k) };
  }
  if (from === "pending" && to === "confirmed") return { ok: false, reason: t("kanban.move.needsApproval") };
  const order = COLUMNS.map((c) => c.id);
  if (order.indexOf(to) < order.indexOf(from)) return { ok: false, reason: t("kanban.move.backwards") };
  if (from === "pending") return { ok: false, reason: t("kanban.move.needsApproval") };
  return { ok: false, reason: t("kanban.move.oneStep") };
}

/** "QUOTE_REFUSED" -> "Quote refused" */
export function humanEvent(type: string): string {
  const s = type.toLowerCase().replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function shortRef(id: string): string {
  return id.replace(/^ord_/, "").slice(0, 8).toUpperCase();
}

/** maker_id -> display_name from the directory. Empty map on failure: callers fall back to the labelled id. */
export async function fetchMakerNames(signal?: AbortSignal): Promise<Record<string, string>> {
  const { data } = await call("GET", "/v1/makers", { signal });
  const items = (data as { items?: { maker_id?: unknown; display_name?: unknown }[] } | null)?.items ?? [];
  const out: Record<string, string> = {};
  for (const m of items) if (typeof m.maker_id === "string" && typeof m.display_name === "string") out[m.maker_id] = m.display_name;
  return out;
}
