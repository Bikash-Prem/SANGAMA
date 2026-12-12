import type { ReactNode } from "react";
import { AlertTriangle, CalendarX, IndianRupee, ShieldQuestion } from "lucide-react";
import { cn } from "../lib/cn";
import { Loading, Skeleton } from "./Skeleton";

const REFUSAL: Record<string, { title: string; Icon: typeof AlertTriangle }> = {
  SHORT: { title: "Not enough signed capacity", Icon: AlertTriangle },
  DATE_TOO_EARLY: { title: "Date earlier than makers signed for", Icon: CalendarX },
  PRICE_TOO_LOW: { title: "Price below what makers accept", Icon: IndianRupee },
};

/** The seal draws only when this mounts with an approved result from the API. */
export function GuardSeal({ className }: { className?: string }) {
  return (
    <svg aria-hidden viewBox="0 0 48 48" className={cn("size-12 shrink-0", className)}>
      <circle cx="24" cy="24" r="24" className="fill-live" />
      <circle cx="24" cy="24" r="19" fill="none" className="stroke-on-live" strokeOpacity=".25" strokeWidth="1" />
      <path
        d="M15 24.5l6 6 12-13"
        fill="none"
        className="stroke-on-live animate-seal-draw"
        strokeWidth="3.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        pathLength={1}
        strokeDasharray="1"
      />
    </svg>
  );
}

export type GuardView =
  | { status: "pending"; label?: string }
  | { status: "approved"; title?: string; body?: ReactNode }
  | { status: "refused"; decision: string; reason: string; body?: ReactNode };

export function GuardResultCard({
  view,
  actions,
  className,
  headingLevel = 3,
}: {
  view: GuardView;
  actions?: ReactNode;
  className?: string;
  headingLevel?: 2 | 3;
}) {
  const H = headingLevel === 2 ? "h2" : "h3";
  if (view.status === "pending") {
    return (
      <Loading
        label={view.label ?? "Checking with the guard"}
        className={cn("rounded-lg border border-line bg-surface p-6 shadow-sm", className)}
      >
        <div className="flex items-center gap-4">
          <Skeleton shape="circle" className="size-12" />
          <div className="flex-1 space-y-2">
            <Skeleton shape="title" />
            <Skeleton className="w-2/3" />
          </div>
        </div>
        <p className="mt-4 text-sm text-ink-muted">{view.label ?? "Checking with the guard…"}</p>
      </Loading>
    );
  }
  if (view.status === "approved") {
    return (
      <section role="status" aria-live="polite" className={cn("rounded-lg border border-live-ink bg-surface p-6 shadow-sm", className)}>
        <div className="flex items-start gap-4">
          <GuardSeal />
          <div className="min-w-0 flex-1">
            <H className="text-h3 font-semibold text-ink">{view.title ?? "Approved quote"}</H>
            <div className="mt-2 text-ink">{view.body}</div>
          </div>
        </div>
        {actions && <div className="mt-5 flex flex-wrap gap-3">{actions}</div>}
      </section>
    );
  }
  const r = REFUSAL[view.decision] ?? { title: "The guard did not approve this", Icon: ShieldQuestion };
  return (
    <section
      role="status"
      aria-live="polite"
      className={cn("overflow-hidden rounded-lg border border-line bg-surface shadow-sm", className)}
    >
      <div className="flex items-center gap-3 bg-warn-soft px-6 py-3">
        <r.Icon aria-hidden className="size-5 text-warn" />
        <H className="text-h3 font-semibold text-ink">{r.title}</H>
        <span className="ml-auto font-mono text-xs text-warn-ink">{view.decision}</span>
      </div>
      <div className="p-6">
        <p className="text-sm text-ink-muted">Guard says:</p>
        <blockquote className="mt-1 border-l-[3px] border-line-strong pl-3 text-body text-ink">{view.reason}</blockquote>
        {view.body && <div className="mt-4">{view.body}</div>}
        {actions && <div className="mt-5 flex flex-wrap gap-3">{actions}</div>}
      </div>
    </section>
  );
}
