import { stripe } from "../tokens";

export type Segment = { label: string; qty: number; confirmed?: boolean };

export type CapacityBandProps = {
  total: number;
  segments: Segment[];
  /** Accessible summary, e.g. "Firm 240 of 300; 60 still being sourced". Always shown as text too. */
  summary: string;
  size?: "default" | "hero";
};

/**
 * The signature element: an order drawn as the lacquer bands of a lathe-turned
 * Channapatna toy. Each maker's signed share is one band; unsigned pieces are a
 * hatched band, so "firm 240, 60 being sourced" is visible at a glance.
 * Bands are separated by cream gaps (non-text contrast) and the numbers are
 * always repeated as text: colour is never the only carrier of meaning.
 */
export function CapacityBand({ total, segments, summary, size = "default" }: CapacityBandProps) {
  const firm = segments.reduce((s, x) => s + x.qty, 0);
  const gap = Math.max(0, total - firm);
  const h = size === "hero" ? "h-14" : "h-7";
  return (
    <figure className="m-0">
      <div
        role="img"
        aria-label={summary}
        className={`flex w-full overflow-hidden rounded-[var(--radius-pill)] ${h} gap-[3px] bg-cream ring-2 ring-navy`}
      >
        {segments.map((s, i) => (
          <span
            key={`${s.label}-${i}`}
            title={`${s.label}: ${s.qty}`}
            style={{ flexGrow: s.qty, background: stripe[i % stripe.length], opacity: s.confirmed === false ? 0.55 : 1 }}
            className="block min-w-[3px] transition-[flex-grow] duration-[var(--duration-settle)] ease-[var(--ease-turn)]"
          />
        ))}
        {gap > 0 ? (
          <span
            title={`not yet signed: ${gap}`}
            style={{
              flexGrow: gap,
              backgroundImage: "repeating-linear-gradient(135deg, #2B2A7E 0 2px, transparent 2px 9px)",
            }}
            className="block min-w-[3px]"
          />
        ) : null}
      </div>
      <figcaption className={`mt-2 font-display ${size === "hero" ? "text-2xl" : "text-base"} font-semibold`}>{summary}</figcaption>
    </figure>
  );
}
