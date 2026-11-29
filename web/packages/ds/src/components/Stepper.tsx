/** For real sequences only (the buyer request wizard). Numbers mean order here. */
export function Stepper({ steps, current, label }: { steps: string[]; current: number; label: string }) {
  return (
    <nav aria-label={label}>
      <ol className="m-0 flex list-none flex-wrap gap-x-6 gap-y-2 p-0">
        {steps.map((s, i) => {
          const state = i < current ? "done" : i === current ? "current" : "todo";
          return (
            <li key={s} aria-current={state === "current" ? "step" : undefined} className="flex items-center gap-2">
              <span
                className={`inline-flex h-8 w-8 items-center justify-center rounded-full font-display font-bold ${
                  state === "current" ? "bg-rust text-cream" : state === "done" ? "bg-mint text-navy" : "ring-2 ring-inset ring-navy/40"
                }`}
              >
                {i + 1}
              </span>
              <span className={state === "current" ? "font-semibold" : ""}>{s}</span>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

export function LanguageToggle({
  lang,
  onChange,
  labels,
}: {
  lang: "kn" | "en";
  onChange: (l: "kn" | "en") => void;
  labels: { kn: string; en: string; group: string };
}) {
  return (
    <div role="group" aria-label={labels.group} className="inline-flex rounded-[var(--radius-pill)] ring-2 ring-navy">
      {(["kn", "en"] as const).map((l) => (
        <button
          key={l}
          type="button"
          aria-pressed={lang === l}
          onClick={() => onChange(l)}
          className={`min-h-[var(--size-touch)] min-w-[var(--size-touch)] rounded-[var(--radius-pill)] px-4 font-semibold ${lang === l ? "bg-navy text-cream" : "text-navy"}`}
        >
          {labels[l]}
        </button>
      ))}
    </div>
  );
}
