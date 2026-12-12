import type { ReactNode } from "react";
import { cn } from "../lib/cn";
import { useCountUp } from "../lib/motion";
import { num } from "../lib/format";

export function Stat({
  label,
  value,
  unit,
  format,
  className,
}: {
  label: ReactNode;
  value: number | null;
  unit?: ReactNode;
  format?: (n: number) => string;
  className?: string;
}) {
  const shown = useCountUp(value ?? 0);
  const f = format ?? ((n: number) => num(n));
  return (
    <div className={cn("min-w-0", className)}>
      <dt className="text-sm text-ink-muted">{label}</dt>
      <dd className="mt-1 flex items-baseline gap-2">
        {value == null ? (
          <span className="text-h1 font-semibold text-ink-muted">—</span>
        ) : (
          <data value={value} className="text-h1 font-semibold tabular-nums text-data">
            <span className="sr-only">{f(value)}</span>
            <span aria-hidden>{f(shown)}</span>
          </data>
        )}
        {unit && <span className="text-sm text-ink-muted">{unit}</span>}
      </dd>
    </div>
  );
}
