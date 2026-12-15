import "./strings";
import { useTranslation } from "react-i18next";
import { Stars } from "./Stars";

export type RatingSummary = { count: number; average: number | null };

/** Under the product title: stars and the count, or plainly "No reviews yet" (no stars, no number). */
export function RatingLine({
  summary,
  href,
  hideEmpty = false,
}: {
  summary: RatingSummary | undefined;
  href?: string;
  hideEmpty?: boolean;
}) {
  const { t, i18n } = useTranslation();
  if (!summary) return null;
  if (summary.count === 0 || summary.average == null)
    return hideEmpty ? null : <p className="mt-1 text-sm text-ink-muted">{t("reviews.none")}</p>;
  const inner = (
    <>
      <Stars value={summary.average} size="sm" />
      <span className="tabular-nums text-ink">
        {summary.average.toLocaleString(i18n.language === "kn" ? "kn-IN" : "en-IN", { minimumFractionDigits: 1 })}
      </span>
      <span className="text-ink-muted">({t("reviews.count", { count: summary.count })})</span>
    </>
  );
  return href ? (
    <a href={href} className="mt-1 inline-flex min-h-6 items-center gap-1.5 text-sm hover:underline">
      {inner}
    </a>
  ) : (
    <p className="mt-1 inline-flex items-center gap-1.5 text-sm">{inner}</p>
  );
}
