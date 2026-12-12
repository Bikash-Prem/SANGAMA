import * as P from "@radix-ui/react-popover";
import { useEffect, useId, useMemo, useRef, useState } from "react";
import { Calendar, ChevronLeft, ChevronRight } from "lucide-react";
import { cn } from "../lib/cn";
import { controlClass, Field } from "./Field";

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const parseIso = (s: string) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null;
};
const fmt = (d: Date) => new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" }).format(d);
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function parseTyped(s: string): Date | null {
  const t = s.trim();
  const a = parseIso(t);
  if (a) return a;
  const m = /^(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})$/.exec(t);
  if (m) {
    const mi = MONTHS.findIndex((x) => x.toLowerCase() === m[2].toLowerCase());
    if (mi >= 0) return new Date(+m[3], mi, +m[1]);
  }
  return null;
}

/** Typed date (e.g. "14 Feb 2027") plus a keyboard-operable calendar. Value is ISO yyyy-mm-dd. */
export function DateField({
  label,
  value,
  onChange,
  min,
  helper,
  error,
  required,
}: {
  label: string;
  value: string;
  onChange: (iso: string) => void;
  min?: string;
  helper?: React.ReactNode;
  error?: string | null;
  required?: boolean;
}) {
  const id = useId();
  const selected = parseIso(value);
  const minD = min ? parseIso(min) : null;
  const [text, setText] = useState(selected ? fmt(selected) : "");
  const [open, setOpen] = useState(false);
  const [focus, setFocus] = useState<Date>(selected ?? minD ?? new Date());
  const grid = useRef<HTMLDivElement>(null);
  useEffect(() => setText(selected ? fmt(selected) : ""), [value]); // eslint-disable-line react-hooks/exhaustive-deps

  const days = useMemo(() => {
    const first = new Date(focus.getFullYear(), focus.getMonth(), 1);
    const start = new Date(first);
    start.setDate(1 - ((first.getDay() + 6) % 7));
    return Array.from({ length: 42 }, (_, i) => new Date(start.getFullYear(), start.getMonth(), start.getDate() + i));
  }, [focus]);

  useEffect(() => {
    if (open) requestAnimationFrame(() => grid.current?.querySelector<HTMLButtonElement>('[data-focus="true"]')?.focus());
  }, [open, focus]);

  const move = (n: number, unit: "d" | "m") => {
    const d = new Date(focus);
    if (unit === "d") d.setDate(d.getDate() + n);
    else d.setMonth(d.getMonth() + n);
    setFocus(d);
  };
  const pick = (d: Date) => {
    if (minD && d < minD) return;
    onChange(iso(d));
    setOpen(false);
  };
  const before = (d: Date) => !!minD && d < minD;

  return (
    <Field id={id} label={label} helper={helper} error={error} required={required}>
      <div className="relative">
        <input
          id={id}
          value={text}
          placeholder="dd mmm yyyy"
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-err` : helper ? `${id}-help` : undefined}
          className={cn(controlClass, "pr-14 tabular-nums")}
          onChange={(e) => setText(e.target.value)}
          onBlur={() => {
            const d = parseTyped(text);
            if (d) onChange(iso(d));
            else if (!text) onChange("");
          }}
        />
        <P.Root open={open} onOpenChange={setOpen}>
          <P.Trigger
            aria-label="Open calendar"
            className="absolute inset-y-0 right-0 grid w-11 place-items-center rounded-r-sm text-ink-muted hover:text-ink"
          >
            <Calendar aria-hidden className="size-5" />
          </P.Trigger>
          <P.Portal>
            <P.Content align="end" sideOffset={6} className="z-50 w-[328px] rounded-md border border-line bg-surface-raised p-3 shadow-md">
              <div className="mb-2 flex items-center justify-between">
                <button
                  type="button"
                  aria-label="Previous month"
                  onClick={() => move(-1, "m")}
                  className="grid size-11 place-items-center rounded-md hover:bg-surface-sunken"
                >
                  <ChevronLeft aria-hidden className="size-4" />
                </button>
                <p className="text-sm font-semibold text-ink" aria-live="polite">
                  {MONTHS[focus.getMonth()]} {focus.getFullYear()}
                </p>
                <button
                  type="button"
                  aria-label="Next month"
                  onClick={() => move(1, "m")}
                  className="grid size-11 place-items-center rounded-md hover:bg-surface-sunken"
                >
                  <ChevronRight aria-hidden className="size-4" />
                </button>
              </div>
              <div
                ref={grid}
                role="grid"
                tabIndex={-1}
                aria-label={`${MONTHS[focus.getMonth()]} ${focus.getFullYear()}`}
                className="grid grid-cols-7 gap-0.5 text-center"
                onKeyDown={(e) => {
                  const k: Record<string, () => void> = {
                    ArrowLeft: () => move(-1, "d"),
                    ArrowRight: () => move(1, "d"),
                    ArrowUp: () => move(-7, "d"),
                    ArrowDown: () => move(7, "d"),
                    PageUp: () => move(-1, "m"),
                    PageDown: () => move(1, "m"),
                    Home: () => move(-((focus.getDay() + 6) % 7), "d"),
                    End: () => move(6 - ((focus.getDay() + 6) % 7), "d"),
                  };
                  if (k[e.key]) {
                    e.preventDefault();
                    k[e.key]();
                  }
                }}
              >
                {["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"].map((d) => (
                  <span key={d} role="columnheader" className="py-1 text-xs text-ink-muted">
                    {d}
                  </span>
                ))}
                {days.map((d) => {
                  const inMonth = d.getMonth() === focus.getMonth();
                  const isSel = selected && iso(d) === iso(selected);
                  const isFocus = iso(d) === iso(focus);
                  const dis = before(d);
                  return (
                    <button
                      key={iso(d)}
                      type="button"
                      role="gridcell"
                      tabIndex={isFocus ? 0 : -1}
                      data-focus={isFocus}
                      aria-selected={!!isSel}
                      aria-disabled={dis || undefined}
                      title={dis && minD ? `Earliest likely: ${fmt(minD)}` : undefined}
                      onClick={() => pick(d)}
                      className={cn(
                        "h-11 rounded-sm text-sm tabular-nums",
                        inMonth ? "text-ink" : "text-ink-muted",
                        dis && "cursor-not-allowed text-ink-disabled",
                        isSel ? "bg-brand text-on-brand" : !dis && "hover:bg-surface-sunken",
                      )}
                    >
                      {d.getDate()}
                    </button>
                  );
                })}
              </div>
            </P.Content>
          </P.Portal>
        </P.Root>
      </div>
    </Field>
  );
}
