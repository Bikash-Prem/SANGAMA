import { ApiError, errorFromResponse } from "./errors";
import { session } from "../auth/session";

export const API_BASE: string = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";

export function requestId(): string {
  return crypto.randomUUID().replace(/-/g, "");
}

/** Auth headers come from the active AuthProvider (dev headers or a bearer token). */
export function authHeaders(): Record<string, string> {
  return session.getState().provider?.headers() ?? {};
}

// Requests go through `call` below (one place for auth, request ids, idempotency and errors).
// The OpenAPI types in ./schema.d.ts are generated with `npm run gen:api` and checked in CI.

/**
 * A request with no answer after this long fails as a network error, so the query layer retries it
 * with backoff instead of the screen spinning forever (a sleeping free-tier host can hold a request).
 */
export const REQUEST_TIMEOUT_MS = 20_000;

/** The caller's signal plus a timeout. AbortSignal.any is missing in older Android WebViews. */
export function withTimeout(outer?: AbortSignal, ms: number = REQUEST_TIMEOUT_MS) {
  const ac = new AbortController();
  let timedOut = false;
  const onAbort = () => ac.abort();
  if (outer?.aborted) ac.abort();
  else outer?.addEventListener("abort", onAbort, { once: true });
  const timer = setTimeout(() => {
    timedOut = true;
    ac.abort();
  }, ms);
  return {
    signal: ac.signal,
    timedOut: () => timedOut,
    clear: () => {
      clearTimeout(timer);
      outer?.removeEventListener("abort", onAbort);
    },
  };
}

type RawOpts = {
  body?: unknown;
  idempotencyKey?: string;
  ifMatch?: string;
  signal?: AbortSignal;
  headers?: Record<string, string>;
};

/**
 * Untyped escape hatch used by the typed wrappers in ./endpoints.ts. Throws ApiError for every
 * non-2xx and for network failure, so callers never see a half-successful response.
 */
export async function call<T = unknown>(method: string, path: string, opts: RawOpts = {}): Promise<{ data: T; etag: string | null }> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-Request-Id": requestId(),
    ...authHeaders(),
    ...(opts.headers ?? {}),
  };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  if (opts.idempotencyKey) headers["Idempotency-Key"] = opts.idempotencyKey;
  if (opts.ifMatch) headers["If-Match"] = opts.ifMatch;
  let res: Response;
  const timed = withTimeout(opts.signal);
  try {
    res = await fetch(API_BASE + path, {
      method,
      headers,
      body: opts.body === undefined ? undefined : JSON.stringify(opts.body),
      signal: timed.signal,
      credentials: "include",
    });
  } catch (e) {
    if (timed.timedOut()) throw new ApiError("network", 0, null, "The server took too long to answer.");
    if ((e as Error)?.name === "AbortError") throw e;
    throw new ApiError("network", 0, null, "The network request did not reach the server.");
  } finally {
    timed.clear();
  }
  if (res.status === 401 && !opts.headers?.["X-Retry-Auth"]) {
    const provider = session.getState().provider;
    if (provider && (await provider.refresh())) {
      return call<T>(method, path, { ...opts, headers: { ...(opts.headers ?? {}), "X-Retry-Auth": "1" } });
    }
  }
  if (!res.ok) throw await errorFromResponse(res);
  const text = res.status === 204 ? "" : await res.text();
  return { data: (text ? JSON.parse(text) : null) as T, etag: res.headers.get("ETag") };
}
