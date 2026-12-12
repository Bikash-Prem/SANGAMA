import { useTranslation } from "react-i18next";
import { cn } from "../lib/cn";
import { num } from "../lib/format";
import { useCountUp } from "../lib/motion";
import { useSpring } from "../lib/spring";

export type CapacityBarProps = {
  total: number;
  firm: number;
  sourcing: number;
  size?: "inline" | "hero" | "maker";
  caption?: boolean;
  legend?: boolean;
  className?: string;
  /** Extra text after the caption, e.g. "as of 10:42" when polling. */
  asOf?: string;
};

/** Firm / Being sourced / Unsourced. Widths animate with a spring; numbers count up. */
export function CapacityBar({ total, firm, sourcing, size = "inline", caption = true, legend = false, className, asOf }: CapacityBarProps) {
  const { i18n } = useTranslation();
  const lang = i18n.language;
  const safeTotal = Math.max(total, firm + sourcing, 1);
  const unsourced = Math.max(0, total - firm - sourcing);
  const fw = useSpring((firm / safeTotal) * 100);
  const sw = useSpring((sourcing / safeTotal) * 100);
  const firmN = useCountUp(firm);
  const srcN = useCountUp(sourcing);
  const h = size === "inline" ? "h-3" : "h-4";
  const summary = `Firm ${firm} of ${total} pieces, ${sourcing} being sourced, ${unsourced} unsourced`;
  return (
    <div className={cn("w-full", className)}>
      {caption && (
        <p className={cn("mb-2 tabular-nums text-ink", size === "hero" ? "text-h2 font-semibold" : "text-sm")} aria-hidden>
          <span className="text-data">Firm {num(firmN, lang)}</span>
          {sourcing > 0 && (
            <>
              <span className="text-ink-muted"> · </span>
              <span className="text-data">{num(srcN, lang)}</span> still being sourced
            </>
          )}
          {unsourced > 0 && (
            <>
              <span className="text-ink-muted"> · </span>
              <span className="text-data">{num(unsourced, lang)}</span> unsourced
            </>
          )}
          {asOf && <span className="text-sm font-normal text-ink-muted"> · {asOf}</span>}
        </p>
      )}
      <div
        role="img"
        aria-label={summary}
        className={cn("relative flex w-full gap-0.5 overflow-hidden rounded-full border border-line-strong bg-cap-unsourced", h)}
      >
        {firm > 0 && <div className="h-full rounded-full bg-cap-firm" style={{ width: `${fw}%` }} />}
        {sourcing > 0 && <div className="stripes h-full rounded-full bg-cap-sourcing" style={{ width: `${sw}%` }} />}
      </div>
      {legend && (
        <ul className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-ink-muted">
          <li className="flex items-center gap-2">
            <span aria-hidden className="size-3 rounded-sm bg-cap-firm" />
            Firm <span className="tabular-nums text-ink">{num(firm, lang)}</span>
          </li>
          <li className="flex items-center gap-2">
            <span aria-hidden className="stripes size-3 rounded-sm bg-cap-sourcing" />
            Being sourced <span className="tabular-nums text-ink">{num(sourcing, lang)}</span>
          </li>
          <li className="flex items-center gap-2">
            <span aria-hidden className="size-3 rounded-sm border border-line-strong bg-cap-unsourced" />
            Unsourced <span className="tabular-nums text-ink">{num(unsourced, lang)}</span>
          </li>
        </ul>
      )}
    </div>
  );
}
