/** RFC 9457 problem+json, normalised into one error type the UI can branch on. */

export type ErrorKind =
  | "validation" // 422: show field errors
  | "conflict" // 409 / 412: state changed, refetch
  | "auth" // 401: sign in again
  | "forbidden" // 403: wrong role
  | "not_found" // 404
  | "rate_limited" // 429
  | "server" // 5xx
  | "network" // fetch failed / offline
  | "bad_response" // response did not match the expected shape
  | "other";

export type Problem = {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  code?: string;
  trace_id?: string;
  instance?: string;
  errors?: { loc: (string | number)[]; msg: string; type?: string }[];
  [k: string]: unknown;
};

export class ApiError extends Error {
  readonly kind: ErrorKind;
  readonly status: number;
  readonly problem: Problem | null;
  readonly traceId: string | null;
  readonly fieldErrors: Record<string, string>;

  constructor(kind: ErrorKind, status: number, problem: Problem | null, message?: string) {
    super(message ?? problem?.detail ?? problem?.title ?? `Request failed (${status})`);
    this.name = "ApiError";
    this.kind = kind;
    this.status = status;
    this.problem = problem;
    this.traceId = (problem?.trace_id as string | undefined) ?? null;
    this.fieldErrors = {};
    for (const e of problem?.errors ?? []) {
      const field = e.loc.filter((p) => p !== "body").join(".");
      if (field && !this.fieldErrors[field]) this.fieldErrors[field] = e.msg;
    }
  }

  /** Mutations retry only when the request may not have reached the server, or the gateway failed. */
  get retryableMutation(): boolean {
    return this.kind === "network" || [502, 503, 504].includes(this.status);
  }

  get retryableQuery(): boolean {
    return this.kind === "network" || this.kind === "rate_limited" || this.status >= 500;
  }
}

export function kindFor(status: number): ErrorKind {
  if (status === 422 || status === 400) return "validation";
  if (status === 409 || status === 412) return "conflict";
  if (status === 401) return "auth";
  if (status === 403) return "forbidden";
  if (status === 404) return "not_found";
  if (status === 429) return "rate_limited";
  if (status >= 500) return "server";
  return "other";
}

export async function errorFromResponse(res: Response): Promise<ApiError> {
  let problem: Problem | null = null;
  try {
    const text = await res.text();
    problem = text ? (JSON.parse(text) as Problem) : null;
  } catch {
    problem = null;
  }
  return new ApiError(kindFor(res.status), res.status, problem);
}

export function isApiError(e: unknown): e is ApiError {
  return e instanceof ApiError;
}

/** Human sentence for any thrown value: what happened. Screens add what to do. */
export function describe(e: unknown): string {
  if (e instanceof ApiError) return e.message;
  if (e instanceof Error) return e.message;
  return String(e);
}
