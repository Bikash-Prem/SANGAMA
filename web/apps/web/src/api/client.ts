import createClient, { type Middleware } from "openapi-fetch";
import type { paths } from "./schema";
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

const authMiddleware: Middleware = {
  onRequest({ request }) {
    for (const [k, v] of Object.entries(authHeaders())) request.headers.set(k, v);
    if (!request.headers.has("X-Request-Id")) request.headers.set("X-Request-Id", requestId());
    return request;
  },
};

/** Typed client generated from docs/openapi.json (`npm run gen:api`). */
export const api = createClient<paths>({ baseUrl: API_BASE });
api.use(authMiddleware);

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
  try {
    res = await fetch(API_BASE + path, {
      method,
      headers,
      body: opts.body === undefined ? undefined : JSON.stringify(opts.body),
      signal: opts.signal,
      credentials: "include",
    });
  } catch (e) {
    if ((e as Error)?.name === "AbortError") throw e;
    throw new ApiError("network", 0, null, "The network request did not reach the server.");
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
