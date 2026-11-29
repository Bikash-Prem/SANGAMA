import { useEffect, useState, type ReactNode } from "react";
import { Button } from "./Button";

/** Empty screens are an invitation to act: say what to do next. */
export function EmptyState({ title, body, action }: { title: string; body?: string; action?: ReactNode }) {
  return (
    <section className="flex flex-col items-start gap-3 border-l-4 border-orange py-4 pl-4">
      <h2 className="m-0 font-display text-xl">{title}</h2>
      {body ? <p className="m-0 max-w-prose">{body}</p> : null}
      {action}
    </section>
  );
}

/** Errors say what happened and how to fix it. They do not apologise. */
export function ErrorState({
  title,
  detail,
  traceId,
  onRetry,
  retryLabel = "Try again",
}: {
  title: string;
  detail?: string;
  traceId?: string | null;
  onRetry?: () => void;
  retryLabel?: string;
}) {
  return (
    <section role="alert" className="flex flex-col items-start gap-3 border-l-4 border-rust py-4 pl-4">
      <h2 className="m-0 font-display text-xl text-rust">{title}</h2>
      {detail ? <p className="m-0 max-w-prose">{detail}</p> : null}
      {traceId ? <p className="m-0 text-sm text-navy-soft">Reference {traceId}</p> : null}
      {onRetry ? (
        <Button variant="secondary" onClick={onRetry}>
          {retryLabel}
        </Button>
      ) : null}
    </section>
  );
}

export function Loading({ label, lines = 3 }: { label: string; lines?: number }) {
  return (
    <div role="status" aria-live="polite" className="flex flex-col gap-2 py-2">
      <span className="sr-only">{label}</span>
      {Array.from({ length: lines }).map((_, i) => (
        <span key={i} aria-hidden="true" className="block h-4 animate-pulse rounded bg-cream-deep" style={{ width: `${90 - i * 18}%` }} />
      ))}
    </div>
  );
}

export function useOnline(): boolean {
  const [online, setOnline] = useState(typeof navigator === "undefined" ? true : navigator.onLine);
  useEffect(() => {
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);
  return online;
}

/** Shown while offline: what still works and what will be sent later. */
export function OfflineBanner({ message, queued }: { message: string; queued?: number }) {
  const online = useOnline();
  if (online && !queued) return null;
  return (
    <div role="status" className="bg-navy px-4 py-3 text-cream">
      {online ? `${queued} ↑` : message}
    </div>
  );
}
