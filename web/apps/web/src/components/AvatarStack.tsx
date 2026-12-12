import { useState } from "react";
import { cn } from "../lib/cn";

export type Person = { first_name: string; village?: string | null; initials?: string };
const FILLS = ["bg-brand-soft", "bg-data-soft", "bg-accent-soft", "bg-live-soft"];

export function AvatarStack({ people, max = 5, className }: { people: Person[]; max?: number; className?: string }) {
  const [open, setOpen] = useState(false);
  if (!people.length) return <p className="text-sm text-ink-muted">Makers appear here when they sign.</p>;
  const label = `Makers on this order: ${people.map((p) => (p.village ? `${p.first_name} (${p.village})` : p.first_name)).join(", ")}`;
  const shown = people.slice(0, max);
  const extra = people.length - shown.length;
  return (
    <div className={className}>
      <ul aria-label={label} className="flex items-center">
        {shown.map((p, i) => (
          <li
            key={i}
            title={p.village ? `${p.first_name}, ${p.village}` : p.first_name}
            className={cn(
              "-ml-2 grid size-10 place-items-center rounded-full text-xs font-semibold text-ink ring-2 ring-surface first:ml-0",
              FILLS[i % 4],
            )}
          >
            <span aria-hidden>{p.initials ?? p.first_name.slice(0, 2).toUpperCase()}</span>
          </li>
        ))}
        {extra > 0 && (
          <li className="-ml-2">
            <button
              type="button"
              aria-expanded={open}
              onClick={() => setOpen((o) => !o)}
              className="grid size-10 place-items-center rounded-full bg-surface-sunken text-xs font-semibold text-ink-muted ring-2 ring-surface"
            >
              +{extra}
            </button>
          </li>
        )}
      </ul>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        className="mt-2 text-sm text-brand underline-offset-4 hover:underline"
      >
        {open ? "Hide names" : "Show names"}
      </button>
      {open && (
        <ul className="mt-2 space-y-1 text-sm text-ink">
          {people.map((p, i) => (
            <li key={i}>
              {p.first_name}
              {p.village && <span className="text-ink-muted"> · {p.village}</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
