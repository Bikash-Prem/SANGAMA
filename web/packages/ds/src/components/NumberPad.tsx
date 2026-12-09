import { useState } from "react";
import { SpeakButton } from "./SpeakButton";

export type NumberPadProps = {
  label: string;
  /** Spoken back after each key so low-literacy users hear the number they typed. */
  speakPrefix?: string;
  lang?: "kn" | "en";
  max?: number;
  unit?: string;
  confirmLabel: string;
  clearLabel: string;
  onConfirm: (value: number) => void;
};

/** Big keypad for maker screens: 72px keys, the number shown huge and spoken. */
export function NumberPad({
  label,
  speakPrefix = "",
  lang = "kn",
  max = 100000,
  unit,
  confirmLabel,
  clearLabel,
  onConfirm,
}: NumberPadProps) {
  const [value, setValue] = useState("");
  const press = (d: string) => {
    const next = (value + d).replace(/^0+(?=\d)/, "");
    if (Number(next) <= max) setValue(next);
  };
  const n = Number(value || "0");
  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-end justify-between gap-3">
        <div>
          <p className="m-0 text-lg">{label}</p>
          <output aria-live="polite" className="block font-display text-4xl font-bold leading-none">
            {value || "0"}
            {unit ? <span className="ml-2 text-xl font-semibold">{unit}</span> : null}
          </output>
        </div>
        <SpeakButton text={`${speakPrefix} ${n}`} lang={lang} />
      </div>
      <div className="grid grid-cols-3 gap-3" role="group" aria-label={label}>
        {["1", "2", "3", "4", "5", "6", "7", "8", "9"].map((d) => (
          <button
            key={d}
            type="button"
            onClick={() => press(d)}
            className="min-h-[var(--size-touch-maker)] rounded-[var(--radius-control)] bg-white font-display text-3xl font-bold text-navy ring-2 ring-inset ring-navy/30 active:bg-cream-deep"
          >
            {d}
          </button>
        ))}
        <button
          type="button"
          onClick={() => setValue("")}
          aria-label={clearLabel}
          className="min-h-[var(--size-touch-maker)] rounded-[var(--radius-control)] bg-cream-deep text-xl font-semibold text-navy"
        >
          ⌫
        </button>
        <button
          type="button"
          onClick={() => press("0")}
          className="min-h-[var(--size-touch-maker)] rounded-[var(--radius-control)] bg-white font-display text-3xl font-bold text-navy ring-2 ring-inset ring-navy/30"
        >
          0
        </button>
        <button
          type="button"
          disabled={!value}
          onClick={() => onConfirm(n)}
          className="min-h-[var(--size-touch-maker)] rounded-[var(--radius-control)] bg-rust text-xl font-bold text-cream disabled:opacity-50"
        >
          {confirmLabel}
        </button>
      </div>
    </div>
  );
}
