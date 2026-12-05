/**
 * Maker offline queue. Only check-in and line approval/decline may be queued; each keeps the
 * Idempotency-Key it was created with, so a replay can never double-apply. Withdraw and anything
 * touching money are never queued (the UI disables them offline with the reason).
 */
import { createStore, del, entries, set } from "idb-keyval";
import { call } from "./client";
import { ApiError } from "./errors";

export type QueuedAction = {
  key: string; // Idempotency-Key, reused on replay
  kind: "checkin" | "approve" | "decline";
  path: string;
  body?: unknown;
  queuedAt: string;
};

const QUEUEABLE = /^\/v1\/orders\/[^/]+\/makers\/[^/]+\/(checkin|approve|decline)$/;
const store = typeof indexedDB === "undefined" ? undefined : createStore("sangama-maker", "outbox");

export function canQueue(path: string): boolean {
  return QUEUEABLE.test(path);
}

export async function enqueue(a: QueuedAction): Promise<void> {
  if (!canQueue(a.path)) throw new Error(`refusing to queue ${a.path}`);
  if (!store) throw new Error("offline storage unavailable");
  await set(a.key, a, store);
}

export async function pending(): Promise<QueuedAction[]> {
  if (!store) return [];
  return (await entries<string, QueuedAction>(store)).map(([, v]) => v).sort((a, b) => a.queuedAt.localeCompare(b.queuedAt));
}

/** Replays in order. Drops an item once the server answered (2xx or a definitive 4xx). */
export async function flush(): Promise<{ sent: number; failed: number; rejected: { action: QueuedAction; reason: string }[] }> {
  let sent = 0;
  let failed = 0;
  const rejected: { action: QueuedAction; reason: string }[] = [];
  for (const a of await pending()) {
    try {
      await call("POST", a.path, { body: a.body, idempotencyKey: a.key });
      await del(a.key, store);
      sent++;
    } catch (e) {
      if (e instanceof ApiError && !e.retryableMutation) {
        await del(a.key, store);
        rejected.push({ action: a, reason: e.message });
      } else {
        failed++;
        break; // still offline: keep order, try later
      }
    }
  }
  return { sent, failed, rejected };
}
