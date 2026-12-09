import type { ReactNode } from "react";

export type OrderState =
  "REQUESTED" | "SOURCING" | "QUOTED" | "APPROVED" | "IN_PRODUCTION" | "QUALITY_CHECK" | "SETTLED" | "LAPSED" | "RE_PLANNING";

const fill: Record<OrderState, string> = {
  REQUESTED: "bg-cream-deep",
  SOURCING: "bg-cream-deep before:mr-2 before:inline-block before:h-3 before:w-3 before:rounded-full before:bg-orange before:content-['']",
  QUOTED: "bg-cream-deep ring-2 ring-inset ring-navy",
  APPROVED: "bg-mint",
  IN_PRODUCTION: "bg-mint",
  QUALITY_CHECK: "bg-cream-deep ring-2 ring-inset ring-rust",
  SETTLED: "bg-navy !text-cream",
  LAPSED: "bg-cream-deep line-through",
  RE_PLANNING:
    "bg-cream-deep before:mr-2 before:inline-block before:h-3 before:w-3 before:rounded-full before:bg-orange before:content-['']",
};

/** State shown in words (from the i18n dictionary) on a fill. Colour is never the only signal. */
export function StatusPill({ state, children }: { state: OrderState; children: ReactNode }) {
  return (
    <span className={`inline-flex min-h-8 items-center rounded-[var(--radius-pill)] px-3 text-sm font-semibold text-navy ${fill[state]}`}>
      {children}
    </span>
  );
}

export type Proof = "maker-stated" | "ledger-recorded" | "photo-checked" | "credential-verified";
const strength: Record<Proof, number> = { "maker-stated": 1, "ledger-recorded": 2, "photo-checked": 3, "credential-verified": 4 };

/** How a claim is known. Four dots fill up with the strength of the evidence. */
export function ProofBadge({ proof, label }: { proof: Proof; label: string }) {
  const n = strength[proof];
  return (
    <span className="inline-flex items-center gap-2 text-sm text-navy" title={label}>
      <span aria-hidden="true" className="inline-flex gap-[3px]">
        {[1, 2, 3, 4].map((i) => (
          <span key={i} className={`h-2.5 w-2.5 rounded-full ${i <= n ? "bg-rust" : "bg-transparent ring-1 ring-rust"}`} />
        ))}
      </span>
      <span>{label}</span>
    </span>
  );
}

/** On-time chance in plain words, never as a promise. */
export function OnTimeChance({ p, words, assumed }: { p: number | null | undefined; words: (pct: number) => string; assumed: string }) {
  if (p == null) return null;
  const pct = Math.round(p * 100);
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-3">
        <meter min={0} max={100} value={pct} aria-label={words(pct)} className="h-3 w-40" />
        <span className="font-display text-xl font-bold">{pct}%</span>
      </div>
      <p className="m-0">{words(pct)}</p>
      <p className="m-0 text-sm text-navy-soft">{assumed}</p>
    </div>
  );
}
