import type { ReactNode } from "react";
import { Icon, type IconName } from "./Icon";

/** A surface. Containers are barely rounded; hierarchy comes from spacing and borders, not shadows. */
export function Card({
  children,
  className = "",
  as: Tag = "section",
  ...rest
}: {
  children: ReactNode;
  className?: string;
  as?: "section" | "div" | "article" | "aside";
  [k: string]: unknown;
}) {
  return (
    <Tag className={`rounded-[var(--radius-panel)] border border-line bg-white ${className}`} {...rest}>
      {children}
    </Tag>
  );
}

export function CardHeader({ title, action, subtitle }: { title: ReactNode; action?: ReactNode; subtitle?: ReactNode }) {
  return (
    <header className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
      <div>
        <h2 className="m-0 font-display text-lg font-bold">{title}</h2>
        {subtitle ? <p className="m-0 mt-0.5 text-sm text-navy-soft">{subtitle}</p> : null}
      </div>
      {action}
    </header>
  );
}

export function PageHeader({
  title,
  subtitle,
  actions,
  eyebrow,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  eyebrow?: ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        {eyebrow ? <div className="mb-1 text-sm text-navy-soft">{eyebrow}</div> : null}
        <h1 className="m-0 font-display text-3xl font-bold leading-tight">{title}</h1>
        {subtitle ? <p className="m-0 mt-1 max-w-2xl text-navy-soft">{subtitle}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-3">{actions}</div> : null}
    </header>
  );
}

/** A number that matters, with the label underneath and an optional hint. */
export function Stat({
  label,
  value,
  hint,
  tone = "plain",
  icon,
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  tone?: "plain" | "attention" | "good";
  icon?: IconName;
}) {
  const bar = tone === "attention" ? "bg-orange" : tone === "good" ? "bg-mint" : "bg-navy/15";
  return (
    <div className="relative overflow-hidden rounded-[var(--radius-panel)] border border-line bg-white px-5 py-4">
      <span aria-hidden="true" className={`absolute inset-y-0 left-0 w-1 ${bar}`} />
      <div className="flex items-center gap-2 text-sm text-navy-soft">
        {icon ? <Icon name={icon} size={16} /> : null}
        <span>{label}</span>
      </div>
      <div className="mt-1 font-display text-3xl font-bold leading-none tabular-nums">{value}</div>
      {hint ? <div className="mt-1 text-sm text-navy-soft">{hint}</div> : null}
    </div>
  );
}

export function Badge({ children, tone = "plain" }: { children: ReactNode; tone?: "plain" | "attention" | "good" | "dark" }) {
  const t = {
    plain: "bg-cream-deep text-navy",
    attention:
      "bg-cream-deep text-navy before:mr-1.5 before:inline-block before:h-2 before:w-2 before:rounded-full before:bg-orange before:content-['']",
    good: "bg-mint text-navy",
    dark: "bg-navy text-cream",
  }[tone];
  return (
    <span className={`inline-flex items-center rounded-[var(--radius-pill)] px-2.5 py-0.5 text-xs font-semibold ${t}`}>{children}</span>
  );
}

/** Thin progress bar with its numbers stated in text. */
export function Meter({ value, of, label }: { value: number; of: number; label: string }) {
  const pct = of ? Math.min(100, Math.round((value / of) * 100)) : 0;
  return (
    <div>
      <div className="mb-1 flex justify-between text-sm">
        <span className="capitalize">{label}</span>
        <span className="tabular-nums text-navy-soft">
          {value} / {of}
        </span>
      </div>
      <div
        className="h-2 overflow-hidden rounded-full bg-cream-deep"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={of}
        aria-valuenow={value}
        aria-label={label}
      >
        <div className="h-full rounded-full bg-rust transition-[width] duration-[var(--duration-settle)]" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
