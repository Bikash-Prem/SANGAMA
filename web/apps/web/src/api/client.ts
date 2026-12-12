import { ApiError, errorFromResponse } from "./errors";
import { session } from "../auth/session";
import { waking } from "./waking";

/** Longer than a free server needs to wake, short enough that nothing hangs for ever. */
const TIMEOUT_MS = 90_000;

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
  const timeout = new AbortController();
  const stop = () => timeout.abort();
  const timer = setTimeout(stop, TIMEOUT_MS);
  opts.signal?.addEventListener("abort", stop);
  if (opts.signal?.aborted) stop();
  const settled = waking.track();
  try {
    res = await fetch(API_BASE + path, {
      method,
      headers,
      body: opts.body === undefined ? undefined : JSON.stringify(opts.body),
      signal: timeout.signal,
      credentials: "include",
    });
  } catch (e) {
    if (opts.signal?.aborted) throw e; // the caller gave up; a timeout is a network error
    throw new ApiError("network", 0, null, "The network request did not reach the server.");
  } finally {
    clearTimeout(timer);
    settled();
    opts.signal?.removeEventListener("abort", stop);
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
