/** Shared API client for the portal and maker apps. Same-origin `/v1` (proxied in dev). */

export class ApiError extends Error {
  constructor(
    public status: number,
    public title: string,
    public detail: string,
    public traceId: string | null,
    public code: string,
  ) {
    super(detail || title);
  }
}

export type Identity =
  { kind: "token"; accessToken: string; refreshToken: string; role: string } | { kind: "dev"; role: string; actorId: string };

const KEY = "sangama.identity";

export function getIdentity(): Identity | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Identity) : null;
  } catch {
    return null;
  }
}

export function setIdentity(id: Identity | null) {
  if (id) sessionStorage.setItem(KEY, JSON.stringify(id));
  else sessionStorage.removeItem(KEY);
}

function authHeaders(): Record<string, string> {
  const id = getIdentity();
  if (!id) return {};
  return id.kind === "token" ? { Authorization: `Bearer ${id.accessToken}` } : { "X-Role": id.role, "X-Actor-Id": id.actorId };
}

function uuid(): string {
  return typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

async function refresh(): Promise<boolean> {
  const id = getIdentity();
  if (!id || id.kind !== "token") return false;
  const r = await fetch("/v1/auth/refresh", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: id.refreshToken }),
  });
  if (!r.ok) {
    setIdentity(null);
    return false;
  }
  const t = await r.json();
  setIdentity({ kind: "token", accessToken: t.access_token, refreshToken: t.refresh_token, role: t.role });
  return true;
}

export type Opts = { body?: unknown; idempotencyKey?: string; ifMatch?: string; raw?: BodyInit; contentType?: string };

/** Mutations always carry an Idempotency-Key, so a retry on a weak network never doubles an action. */
export async function api<T = any>(method: string, path: string, opts: Opts = {}, retried = false): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json", ...authHeaders() };
  if (method !== "GET") headers["Idempotency-Key"] = opts.idempotencyKey ?? uuid();
  if (opts.ifMatch) headers["If-Match"] = opts.ifMatch;
  let body: BodyInit | undefined;
  if (opts.raw !== undefined) {
    body = opts.raw;
    headers["Content-Type"] = opts.contentType ?? "application/octet-stream";
  } else if (opts.body !== undefined) {
    body = JSON.stringify(opts.body);
    headers["Content-Type"] = "application/json";
  }
  const r = await fetch(path, { method, headers, body });
  if (r.status === 401 && !retried && (await refresh())) return api<T>(method, path, opts, true);
  if (!r.ok) {
    let p: any = {};
    try {
      p = await r.json();
    } catch {
      /* not JSON */
    }
    throw new ApiError(r.status, p.title ?? r.statusText, p.detail ?? "", p.trace_id ?? r.headers.get("X-Trace-Id"), p.code ?? "error");
  }
  return (r.status === 204 ? undefined : await r.json()) as T;
}

export async function getWithEtag<T = any>(path: string): Promise<{ data: T; etag: string | null }> {
  const r = await fetch(path, { headers: { Accept: "application/json", ...authHeaders() } });
  if (!r.ok) {
    const p: any = await r.json().catch(() => ({}));
    throw new ApiError(r.status, p.title ?? r.statusText, p.detail ?? "", p.trace_id ?? null, p.code ?? "error");
  }
  return { data: (await r.json()) as T, etag: r.headers.get("ETag") };
}

/** Server-Sent Events over fetch (EventSource cannot send an Authorization header). */
export function stream(path: string, onEvent: (data: any) => void): () => void {
  const ctrl = new AbortController();
  (async () => {
    let backoff = 1000;
    while (!ctrl.signal.aborted) {
      try {
        const r = await fetch(path, { headers: { Accept: "text/event-stream", ...authHeaders() }, signal: ctrl.signal });
        if (!r.ok || !r.body) throw new Error(String(r.status));
        backoff = 1000;
        const reader = r.body.getReader();
        const dec = new TextDecoder();
        let buf = "";
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          let i;
          while ((i = buf.indexOf("\n\n")) >= 0) {
            const chunk = buf.slice(0, i);
            buf = buf.slice(i + 2);
            const data = chunk.split("\n").find((l) => l.startsWith("data: "));
            if (data) onEvent(JSON.parse(data.slice(6)));
          }
        }
      } catch {
        if (ctrl.signal.aborted) return;
      }
      await new Promise((res) => setTimeout(res, backoff));
      backoff = Math.min(backoff * 2, 30000);
    }
  })();
  return () => ctrl.abort();
}
