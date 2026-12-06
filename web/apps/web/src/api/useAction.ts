import { useCallback, useRef, useState } from "react";
import { useQueryClient, type QueryKey } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { ApiError } from "./errors";
import { backoff, notify } from "./query";
import { homeFor, session } from "../auth/session";

export function newKey(): string {
  return `ui-${crypto.randomUUID()}`;
}

type Options<A, R> = {
  /** Performs the request. Receives the idempotency key for this user action. */
  run: (args: A, idempotencyKey: string) => Promise<R>;
  /** Query keys to refetch after success or after a 409. */
  invalidate?: QueryKey[];
  onSuccess?: (result: R, args: A) => void;
  /** Max attempts for network / 502 / 503 / 504 failures (same key every time). */
  attempts?: number;
  /** 409 handling: "refresh" (default) toasts and refetches; "show" leaves the server reason to the screen (refusals like erase). */
  onConflict?: "refresh" | "show";
};

export type Action<A, R> = {
  run: (args: A) => Promise<R | undefined>;
  pending: boolean;
  error: ApiError | null;
  fieldErrors: Record<string, string>;
  result: R | undefined;
  reset: () => void;
};

/**
 * One user action = one Idempotency-Key, created when the form/control mounts and reused for
 * every retry of that action; rotated only after the server accepted it. Non-reentrant: a second
 * call while pending is ignored. 409 refetches, 401 signs out, 403 goes to the role's home.
 */
export function useAction<A = void, R = unknown>(opts: Options<A, R>): Action<A, R> {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const key = useRef<string>(newKey());
  const busy = useRef(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [result, setResult] = useState<R | undefined>(undefined);
  const optsRef = useRef(opts);
  optsRef.current = opts;

  const run = useCallback(
    async (args: A) => {
      if (busy.current) return undefined;
      busy.current = true;
      setPending(true);
      setError(null);
      const { run: exec, invalidate = [], onSuccess, attempts = 3, onConflict = "refresh" } = optsRef.current;
      try {
        for (let attempt = 0; ; attempt++) {
          try {
            const r = await exec(args, key.current);
            key.current = newKey();
            setResult(r);
            await Promise.all(invalidate.map((k) => qc.invalidateQueries({ queryKey: k })));
            onSuccess?.(r, args);
            return r;
          } catch (e) {
            const err = e instanceof ApiError ? e : new ApiError("other", 0, null, (e as Error)?.message);
            if (err.retryableMutation && attempt + 1 < attempts) {
              await new Promise((res) => setTimeout(res, 300 + backoff(attempt)));
              continue;
            }
            throw err;
          }
        }
      } catch (e) {
        const err = e as ApiError;
        setError(err);
        if (err.kind === "conflict" && onConflict === "show") {
          key.current = newKey();
        } else if (err.kind === "conflict") {
          notify({ tone: "warn", text: `This changed while you were looking: ${err.message} Refreshing to the latest state.` });
          key.current = newKey();
          await Promise.all(invalidate.map((k) => qc.invalidateQueries({ queryKey: k })));
        } else if (err.kind === "auth") {
          session.getState().signOut();
          navigate(`/signin?next=${encodeURIComponent(location.pathname)}`);
        } else if (err.kind === "forbidden") {
          const role = session.getState().provider?.role;
          notify({ tone: "warn", text: `Your role cannot do this: ${err.message}` });
          if (role) navigate(homeFor(role));
        }
        return undefined;
      } finally {
        busy.current = false;
        setPending(false);
      }
    },
    [qc, navigate],
  );

  const reset = useCallback(() => {
    setError(null);
    setResult(undefined);
  }, []);

  return { run, pending, error, fieldErrors: error?.fieldErrors ?? {}, result, reset };
}
