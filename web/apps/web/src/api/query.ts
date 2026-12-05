import { QueryClient } from "@tanstack/react-query";
import { ApiError } from "./errors";

/** Exponential backoff with full jitter: 0..min(8s, 500ms * 2^n). */
export function backoff(attempt: number): number {
  return Math.random() * Math.min(8000, 500 * 2 ** attempt);
}

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5_000,
      refetchOnWindowFocus: true,
      retry: (failureCount, error) => failureCount < 3 && error instanceof ApiError && error.retryableQuery,
      retryDelay: (attempt) => backoff(attempt),
    },
    // Mutations are retried inside useAction (same idempotency key), never by the query layer.
    mutations: { retry: false },
  },
});

/** Tiny event bus for app-wide notices (toasts, banners). Not state: nothing is stored here. */
export type Notice = { tone: "info" | "success" | "warn" | "danger"; text: string; id?: string };
type Listener = (n: Notice) => void;
const listeners = new Set<Listener>();
export function notify(n: Notice) {
  for (const l of listeners) l(n);
}
export function onNotice(l: Listener) {
  listeners.add(l);
  return () => {
    listeners.delete(l);
  };
}
