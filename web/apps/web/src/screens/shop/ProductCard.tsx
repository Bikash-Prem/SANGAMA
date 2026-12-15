import "./strings";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import type { Product } from "./api";
import { rupees } from "../../lib/format";
import { cn } from "../../lib/cn";
import { Skeleton } from "../../components/Skeleton";
import { mediaUrl } from "../../lib/media";
import { RatingLine } from "../reviews/Rating";

export function off(p: { price_paise: number; mrp_paise: number | null }): number {
  return p.mrp_paise && p.mrp_paise > p.price_paise ? Math.round(((p.mrp_paise - p.price_paise) * 100) / p.mrp_paise) : 0;
}

export function Price({ p, size = "md" }: { p: Product; size?: "md" | "lg" }) {
  const { t, i18n } = useTranslation();
  const pct = off(p);
  return (
    <div className="flex flex-wrap items-baseline gap-x-2">
      {pct > 0 && <span className={cn("font-medium text-danger", size === "lg" ? "text-h3" : "text-sm")}>-{pct}%</span>}
      <span className={cn("font-semibold text-ink", size === "lg" ? "text-[28px] leading-tight" : "text-[19px]")}>
        {rupees(p.price_paise, i18n.language)}
      </span>
      {pct > 0 && (
        <span className="text-sm text-ink-muted">
          {t("shop.mrp")} <s>{rupees(p.mrp_paise, i18n.language)}</s>
        </span>
      )}
    </div>
  );
}

export function ProductCard({ p, compact = false }: { p: Product; compact?: boolean }) {
  const { t } = useTranslation();
  return (
    <li
      className={cn(
        "group relative flex flex-col overflow-hidden rounded-lg border border-line bg-surface",
        compact ? "w-40 shrink-0 sm:w-48" : "",
      )}
    >
      <div className="aspect-square overflow-hidden bg-surface-sunken">
        <img
          src={mediaUrl(p.images[0])}
          alt=""
          loading="lazy"
          decoding="async"
          width={400}
          height={400}
          className="size-full object-cover transition-transform duration-300 group-hover:scale-[1.03] motion-reduce:group-hover:scale-100"
        />
      </div>
      <div className="flex flex-1 flex-col gap-1 p-3">
        <h3 className="line-clamp-2 text-sm font-medium text-ink">
          <Link
            to={`/item/${encodeURIComponent(p.product_id)}`}
            className="after:absolute after:inset-0 after:content-[''] hover:text-brand"
          >
            {p.title}
          </Link>
        </h3>
        <Price p={p} />
        <RatingLine summary={p.rating} hideEmpty />
        {!compact && <p className="text-xs text-ink-muted">{t("shop.card.cod")}</p>}
        {p.in_stock ? (
          p.stock_left <= 5 && <p className="text-xs font-medium text-danger">{t("shop.card.onlyLeft", { count: p.stock_left })}</p>
        ) : (
          <p className="text-xs font-medium text-danger">{t("shop.card.out")}</p>
        )}
      </div>
    </li>
  );
}

export function CardSkeletons({ n = 8 }: { n?: number }) {
  return (
    <>
      {Array.from({ length: n }, (_, i) => (
        <li key={i} className="overflow-hidden rounded-lg border border-line bg-surface">
          <Skeleton className="aspect-square w-full rounded-none" />
          <div className="space-y-2 p-3">
            <Skeleton className="w-full" />
            <Skeleton className="w-1/2" />
          </div>
        </li>
      ))}
    </>
  );
}

export const GRID = "grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5";
