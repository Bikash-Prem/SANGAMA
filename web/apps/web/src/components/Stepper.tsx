import { Check, CheckCircle2, RefreshCcw, XCircle } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "../lib/cn";

/** Buyer wizard: horizontal on desktop, "Step 2 of 4" + bar on mobile. Steps ahead are not clickable. */
export function WizardStepper({ steps, current, className }: { steps: string[]; current: number; className?: string }) {
  return (
    <nav aria-label="Progress" className={className}>
      <p className="text-sm text-ink-muted md:hidden">
        Step {current + 1} of {steps.length} · <span className="font-semibold text-ink">{steps[current]}</span>
      </p>
      <div aria-hidden className="mt-2 h-1 rounded-full bg-surface-sunken md:hidden">
        <div
          className="h-full rounded-full bg-brand transition-[width] duration-300"
          style={{ width: `${((current + 1) / steps.length) * 100}%` }}
        />
      </div>
      <ol className="hidden items-center md:flex">
        {steps.map((s, i) => {
          const done = i < current;
          const cur = i === current;
          return (
            <li key={s} aria-current={cur ? "step" : undefined} className="flex flex-1 items-center gap-3 last:flex-none">
              <span
                className={cn(
                  "grid size-6 shrink-0 place-items-center rounded-full text-xs font-semibold tabular-nums",
                  done && "bg-brand text-on-brand",
                  cur && "text-brand ring-2 ring-brand",
                  !done && !cur && "text-ink-muted ring-1 ring-line-strong",
                )}
              >
                {done ? <Check aria-hidden className="size-3.5" /> : i + 1}
              </span>
              <span className={cn("text-sm whitespace-nowrap", cur ? "font-semibold text-ink" : "text-ink-muted")}>
                {s}
                <span className="sr-only">{done ? ", done" : cur ? ", current" : ", upcoming"}</span>
              </span>
              {i < steps.length - 1 && <span aria-hidden className={cn("mx-3 h-0.5 flex-1 rounded-full", done ? "bg-brand" : "bg-line")} />}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

export type TrackStep = {
  label: string;
  status: "done" | "current" | "upcoming" | "blocked" | "error";
  sub?: ReactNode;
  extra?: ReactNode;
};

export function TrackerStepper({ steps, className }: { steps: TrackStep[]; className?: string }) {
  return (
    <ol className={cn("relative", className)}>
      {steps.map((s, i) => (
        <li key={s.label} aria-current={s.status === "current" ? "step" : undefined} className="relative flex gap-4 pb-6 last:pb-0">
          {i < steps.length - 1 && (
            <span
              aria-hidden
              className={cn("absolute top-8 left-[15px] h-[calc(100%-32px)] w-0.5", s.status === "done" ? "bg-live-ink" : "bg-line")}
            />
          )}
          <span
            aria-hidden
            className={cn(
              "relative grid size-8 shrink-0 place-items-center rounded-full bg-surface",
              s.status === "done" && "text-live-ink",
              s.status === "current" && "ring-2 ring-brand",
              s.status === "upcoming" && "ring-1 ring-line-strong",
              s.status === "blocked" && "bg-warn-soft text-warn",
              s.status === "error" && "text-danger",
            )}
          >
            {s.status === "done" && <CheckCircle2 className="size-7" />}
            {s.status === "current" && <span className="size-2.5 rounded-full bg-brand" />}
            {s.status === "blocked" && <RefreshCcw className="size-4" />}
            {s.status === "error" && <XCircle className="size-7" />}
          </span>
          <div className="min-w-0 pt-1">
            <p className={cn("text-h3 font-semibold", s.status === "upcoming" ? "text-ink-muted" : "text-ink")}>
              {s.label}
              <span className="sr-only">
                ,{" "}
                {s.status === "done"
                  ? "done"
                  : s.status === "current"
                    ? "in progress"
                    : s.status === "blocked"
                      ? "needs re-planning"
                      : s.status}
              </span>
            </p>
            {s.sub && <p className={cn("text-sm", s.status === "blocked" ? "text-warn-ink" : "text-ink-muted")}>{s.sub}</p>}
            {s.extra}
          </div>
        </li>
      ))}
    </ol>
  );
}
