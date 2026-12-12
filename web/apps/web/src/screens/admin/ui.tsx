import * as D from "@radix-ui/react-dialog";
import { useId, type ReactNode } from "react";
import { X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { cn } from "../../lib/cn";
import { Loading, Skeleton } from "../../components/Skeleton";

/** Basis points shown as a percentage: 1000 -> "10%", 1250 -> "12.5%". */
export function bpsPct(bps: number): string {
  const p = bps / 100;
  return `${Number.isInteger(p) ? p : p.toFixed(2).replace(/0$/, "")}%`;
}

export function PageHeader({ title, sub, action }: { title: ReactNode; sub?: ReactNode; action?: ReactNode }) {
  const { t } = useTranslation();
  return (
    <header className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0 max-w-2xl">
        <p className="text-xs font-semibold tracking-[0.08em] text-ink-muted uppercase">{t("admin.eyebrow")}</p>
        <h1 className="mt-1 font-display text-h1 font-semibold text-brand">{title}</h1>
        {sub && <p className="mt-2 text-ink-muted">{sub}</p>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </header>
  );
}

export function SectionTitle({ children, sub, id }: { children: ReactNode; sub?: ReactNode; id?: string }) {
  return (
    <div className="mb-4">
      <h2 id={id} className="font-display text-h2 font-semibold text-ink">
        {children}
      </h2>
      {sub && <p className="mt-1 max-w-2xl text-sm text-ink-muted">{sub}</p>}
    </div>
  );
}

/** Ledger-style table frame: horizontal scroll inside the card, never the page. */
export function Ledger({
  label,
  children,
  className,
  minW = "min-w-[560px]",
}: {
  label: string;
  children: ReactNode;
  className?: string;
  minW?: string;
}) {
  return (
    <div className={cn("overflow-hidden rounded-lg border border-line bg-surface shadow-sm", className)}>
      <div className="overflow-x-auto">
        <table aria-label={label} className={cn("w-full border-collapse text-left text-sm", minW)}>
          {children}
        </table>
      </div>
    </div>
  );
}

export const th = "border-b border-line bg-surface-sunken px-4 py-3 text-xs font-semibold tracking-[0.06em] text-ink-muted uppercase";
export const td = "border-b border-line px-4 py-3 align-middle text-ink";

export function TableSkeleton({ label, cols, rows = 3 }: { label: string; cols: number; rows?: number }) {
  return (
    <Loading label={label}>
      <div className="overflow-hidden rounded-lg border border-line bg-surface shadow-sm">
        <div className="flex gap-6 border-b border-line bg-surface-sunken px-4 py-3">
          {Array.from({ length: cols }, (_, i) => (
            <Skeleton key={i} className="h-3 w-20" />
          ))}
        </div>
        {Array.from({ length: rows }, (_, r) => (
          <div key={r} className="flex items-center gap-6 border-b border-line px-4 py-4 last:border-b-0">
            {Array.from({ length: cols }, (_, i) => (
              <Skeleton key={i} className={i === 0 ? "w-40" : "w-16"} />
            ))}
          </div>
        ))}
      </div>
    </Loading>
  );
}

/** Accessible on/off switch (role="switch"). */
export function Switch({
  checked,
  onChange,
  label,
  disabled,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  label: string;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      aria-disabled={disabled || undefined}
      onClick={() => !disabled && onChange(!checked)}
      className={cn("relative inline-flex h-11 w-14 shrink-0 items-center rounded-full", disabled && "cursor-progress")}
    >
      <span
        className={cn(
          "absolute inset-x-0 top-1/2 h-7 -translate-y-1/2 rounded-full border transition-colors duration-150",
          checked ? "border-data bg-data" : "border-line-strong bg-surface-sunken",
        )}
      />
      <span
        className={cn(
          "relative size-5 rounded-full bg-surface shadow-sm transition-transform duration-150 motion-reduce:transition-none",
          checked ? "translate-x-8" : "translate-x-1",
        )}
      />
    </button>
  );
}

/** Proportional bar of stage weights (basis points summing to 10000). */
const STAGE_FILL = ["bg-chart-1", "bg-chart-2", "bg-chart-3", "bg-chart-4", "bg-chart-5"];
export function StageBar({ stages, className }: { stages: [string, number][]; className?: string }) {
  const total = stages.reduce((s, [, w]) => s + w, 0) || 1;
  const id = useId();
  return (
    <figure className={className} aria-labelledby={id}>
      <figcaption id={id} className="sr-only">
        {stages.map(([n, w]) => `${n} ${bpsPct(w)}`).join(", ")}
      </figcaption>
      <div aria-hidden className="flex h-3 w-full overflow-hidden rounded-full bg-surface-sunken">
        {stages.map(([n, w], i) => (
          <span
            key={`${n}-${i}`}
            className={cn("h-full border-r-2 border-surface last:border-r-0", STAGE_FILL[i % STAGE_FILL.length])}
            style={{ width: `${(w / total) * 100}%` }}
          />
        ))}
      </div>
      <ul aria-hidden className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-muted">
        {stages.map(([n, w], i) => (
          <li key={`${n}-${i}`} className="inline-flex items-center gap-1.5">
            <span className={cn("size-2 rounded-full", STAGE_FILL[i % STAGE_FILL.length])} />
            <span className="text-ink">{n}</span>
            <span className="tabular text-data">{bpsPct(w)}</span>
          </li>
        ))}
      </ul>
    </figure>
  );
}

/** Centred modal for confirmations (shared Dialog requested in design/shared-requests.md). */
export function Dialog({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
}: {
  open: boolean;
  onOpenChange: (o: boolean) => void;
  title: ReactNode;
  description: ReactNode;
  children?: ReactNode;
  footer: ReactNode;
}) {
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="fixed inset-0 z-40 bg-[rgb(30_27_46/.32)]" />
        <D.Content className="fixed top-1/2 left-1/2 z-50 w-[calc(100%-32px)] max-w-[480px] -translate-x-1/2 -translate-y-1/2 rounded-lg bg-surface-raised shadow-lg outline-none">
          <div className="flex items-start justify-between gap-4 px-6 pt-5">
            <D.Title className="font-display text-h2 font-semibold text-ink">{title}</D.Title>
            <D.Close
              aria-label="Close"
              className="-mr-2 grid size-11 shrink-0 place-items-center rounded-md text-ink hover:bg-surface-sunken"
            >
              <X aria-hidden className="size-5" />
            </D.Close>
          </div>
          <D.Description asChild>
            <div className="px-6 pt-2 text-sm text-ink-muted">{description}</div>
          </D.Description>
          {children && <div className="px-6 pt-4">{children}</div>}
          <div className="mt-6 flex flex-col-reverse gap-2 border-t border-line px-6 py-4 sm:flex-row sm:justify-end">{footer}</div>
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}

/** Inline action error (useAction.error) shown verbatim. */
export function ActionError({ message }: { message?: string | null }) {
  if (!message) return null;
  return (
    <p role="alert" className="rounded-md bg-danger-soft px-3 py-2 text-sm text-danger">
      {message}
    </p>
  );
}
