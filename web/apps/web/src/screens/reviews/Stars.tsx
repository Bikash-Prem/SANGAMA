import { useId } from "react";
import { Star } from "lucide-react";
import { useTranslation } from "react-i18next";
import { cn } from "../../lib/cn";

/** Five stars for a value from 0 to 5. The number is spoken too ("4.5 out of 5 stars"); the drawing is decoration. */
export function Stars({ value, size = "md", className }: { value: number; size?: "sm" | "md" | "lg"; className?: string }) {
  const { t } = useTranslation();
  const px = size === "lg" ? "size-6" : size === "sm" ? "size-4" : "size-5";
  const pct = Math.max(0, Math.min(100, (value / 5) * 100));
  return (
    <span
      className={cn("relative inline-flex", className)}
      role="img"
      aria-label={t("reviews.starsOf", { value: String(Math.round(value * 10) / 10) })}
    >
      <span aria-hidden className="flex text-line-strong">
        {[0, 1, 2, 3, 4].map((i) => (
          <Star key={i} className={px} />
        ))}
      </span>
      <span aria-hidden className="absolute inset-y-0 left-0 flex overflow-hidden text-brand" style={{ width: `${pct}%` }}>
        {[0, 1, 2, 3, 4].map((i) => (
          <Star key={i} className={cn(px, "shrink-0 fill-current")} />
        ))}
      </span>
    </span>
  );
}

/** Pick 1 to 5 stars. Real radio buttons: arrow keys, a group label and a visible focus ring for free. */
export function StarInput({ value, onChange, label }: { value: number; onChange: (n: number) => void; label: string }) {
  const { t } = useTranslation();
  const name = useId();
  return (
    <fieldset>
      <legend className="text-sm font-semibold text-ink">{label}</legend>
      <div className="mt-1 flex gap-1">
        {[1, 2, 3, 4, 5].map((n) => (
          <label key={n} className="relative cursor-pointer">
            <input
              type="radio"
              name={name}
              value={n}
              checked={value === n}
              onChange={() => onChange(n)}
              className="peer sr-only"
              aria-label={t("reviews.starsPick", { count: n })}
            />
            <Star
              aria-hidden
              className={cn(
                "size-10 p-1 text-line-strong peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-brand",
                n <= value && "fill-current text-brand",
              )}
            />
          </label>
        ))}
      </div>
    </fieldset>
  );
}
