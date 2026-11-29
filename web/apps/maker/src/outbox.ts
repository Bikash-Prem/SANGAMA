/** Offline outbox for maker actions (IndexedDB). Each item keeps its Idempotency-Key,
 *  so replaying after a dropped connection never records the same work twice. */
import { api } from "@sangama/ds";

type Item = { id: string; method: string; path: string; body: unknown; key: string; at: number };
const DB = "sangama-maker";
const STORE = "outbox";

function open(): Promise<IDBDatabase> {
  return new Promise((res, rej) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(STORE, { keyPath: "id" });
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
}

async function tx<T>(mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await open();
  return new Promise((res, rej) => {
    const req = fn(db.transaction(STORE, mode).objectStore(STORE));
    req.onsuccess = () => res(req.result);
    req.onerror = () => rej(req.error);
  });
}

export async function queued(): Promise<number> {
  return tx("readonly", (s) => s.count());
}

/** Try now; if offline, keep it and ask the service worker to sync later. */
export async function send(method: string, path: string, body: unknown): Promise<"sent" | "queued"> {
  const key = crypto.randomUUID();
  try {
    if (!navigator.onLine) throw new Error("offline");
    await api(method, path, { body, idempotencyKey: key });
    return "sent";
  } catch (e) {
    if (navigator.onLine && !(e instanceof TypeError) && (e as Error).message !== "offline") throw e; // a real refusal
    await tx("readwrite", (s) => s.put({ id: key, method, path, body, key, at: Date.now() } satisfies Item));
    const reg = await navigator.serviceWorker?.ready;
    await (reg as any)?.sync?.register("sangama-outbox").catch(() => undefined);
    return "queued";
  }
}

export async function flush(): Promise<number> {
  const items = await tx<Item[]>("readonly", (s) => s.getAll() as IDBRequest<Item[]>);
  let sent = 0;
  for (const it of items.sort((a, b) => a.at - b.at)) {
    try {
      await api(it.method, it.path, { body: it.body, idempotencyKey: it.key });
      await tx("readwrite", (s) => s.delete(it.id));
      sent++;
    } catch (e) {
      if (e instanceof TypeError) break; // still offline: keep the rest in order
      await tx("readwrite", (s) => s.delete(it.id)); // refused by the server: drop, it will not succeed later
    }
  }
  return sent;
}

export function installFlushers(onChange: () => void) {
  window.addEventListener("online", () => flush().then(onChange));
  navigator.serviceWorker?.addEventListener("message", (e) => {
    if (e.data?.type === "flush-outbox") flush().then(onChange);
  });
}
