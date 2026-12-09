import { Icon } from "./Icon";

const STEPS = ["Requested", "Quoted", "Approved", "In production", "Quality check", "Delivered"] as const;
const INDEX: Record<string, number> = {
  REQUESTED: 0,
  SOURCING: 0,
  QUOTED: 1,
  APPROVED: 2,
  IN_PRODUCTION: 3,
  RE_PLANNING: 3,
  QUALITY_CHECK: 4,
  SETTLED: 5,
  LAPSED: -1,
};

/** Where an order is in its life. A real sequence, so numbers and connectors carry meaning. */
export function LifecycleStepper({ state, labels = STEPS as unknown as string[] }: { state: string; labels?: string[] }) {
  const at = INDEX[state] ?? 0;
  if (at < 0) return <p className="m-0 font-semibold text-navy-soft">This request lapsed before it was confirmed.</p>;
  return (
    <ol className="m-0 grid list-none grid-cols-3 gap-y-4 p-0 sm:grid-cols-6" aria-label="Order progress">
      {labels.map((l, i) => {
        const done = i < at || state === "SETTLED";
        const cur = i === at && state !== "SETTLED";
        return (
          <li key={l} className="relative flex flex-col items-start gap-2 pr-2" aria-current={cur ? "step" : undefined}>
            <div className="flex w-full items-center">
              <span
                className={`z-10 flex h-8 w-8 items-center justify-center rounded-full text-sm font-bold ${done ? "bg-navy text-cream" : cur ? "bg-rust text-cream ring-4 ring-rust/20" : "bg-white text-navy-soft ring-2 ring-inset ring-navy/20"}`}
              >
                {done ? <Icon name="check" size={16} /> : i + 1}
              </span>
              {i < labels.length - 1 ? <span aria-hidden="true" className={`h-0.5 flex-1 ${done ? "bg-navy" : "bg-navy/15"}`} /> : null}
            </div>
            <span className={`text-sm ${cur ? "font-semibold" : "text-navy-soft"}`}>{l}</span>
          </li>
        );
      })}
    </ol>
  );
}

export type TimelineItem = { at: string; text: string; event?: string };

export function Timeline({ items, lang = "en" }: { items: TimelineItem[]; lang?: string }) {
  const fmt = new Intl.DateTimeFormat(lang === "kn" ? "kn-IN" : "en-IN", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
  return (
    <ol className="m-0 list-none p-0">
      {[...items].reverse().map((t, i) => (
        <li key={`${t.at}-${i}`} className="relative flex gap-4 pb-5 last:pb-0">
          <span aria-hidden="true" className="relative flex w-3 justify-center">
            <span className={`mt-1.5 h-3 w-3 rounded-full ${i === 0 ? "bg-rust" : "bg-navy/25"}`} />
            {i < items.length - 1 ? <span className="absolute top-5 bottom-0 w-px bg-navy/15" /> : null}
          </span>
          <div>
            <p className={`m-0 ${i === 0 ? "font-semibold" : ""}`}>{t.text}</p>
            <time className="text-sm text-navy-soft" dateTime={t.at}>
              {fmt.format(new Date(t.at))}
            </time>
          </div>
        </li>
      ))}
    </ol>
  );
}
