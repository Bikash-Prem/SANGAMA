import "./strings";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { SearchX } from "lucide-react";
import { listProducts } from "./api";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { cn } from "../../lib/cn";
import { CATEGORIES, ShopShell } from "./ShopShell";
import { CardSkeletons, GRID, ProductCard, off } from "./ProductCard";

type Sort = "relevance" | "low" | "high" | "discount";

export default function ShopSearch() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const category = params.get("category") ?? "";
  const deals = params.get("deals") === "1";
  const sort = (params.get("sort") ?? "relevance") as Sort;
  const res = useQuery({
    queryKey: ["shop", "products", { q, category }],
    queryFn: ({ signal }) => listProducts({ q, category }, signal),
  });
  let items = res.data?.items ?? [];
  if (deals) items = items.filter((p) => off(p) > 0);
  items = [...items].sort((a, b) =>
    sort === "low"
      ? a.price_paise - b.price_paise
      : sort === "high"
        ? b.price_paise - a.price_paise
        : sort === "discount"
          ? off(b) - off(a)
          : 0,
  );
  const set = (k: string, v: string) => {
    const next = new URLSearchParams(params);
    if (v) next.set(k, v);
    else next.delete(k);
    setParams(next, { replace: true });
  };
  const heading = q
    ? t("shop.search.resultsFor", { q })
    : category
      ? t(`shop.cat.${category}`)
      : deals
        ? t("shop.cat.deals")
        : t("shop.cat.all");

  return (
    <ShopShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-h2 font-semibold text-ink">{heading}</h1>
          {res.isSuccess && (
            <p className="text-sm text-ink-muted" aria-live="polite">
              {t("shop.search.count", { count: items.length })}
            </p>
          )}
        </div>
        <label className="flex items-center gap-2 text-sm text-ink">
          {t("shop.search.sortBy")}
          <select
            value={sort}
            onChange={(e) => set("sort", e.target.value === "relevance" ? "" : e.target.value)}
            className="h-10 rounded-md border border-line-strong bg-surface px-2"
          >
            <option value="relevance">{t("shop.search.sort.relevance")}</option>
            <option value="low">{t("shop.search.sort.low")}</option>
            <option value="high">{t("shop.search.sort.high")}</option>
            <option value="discount">{t("shop.search.sort.discount")}</option>
          </select>
        </label>
      </div>
      <ul className="mt-3 flex gap-2 overflow-x-auto pb-1 [scrollbar-width:none]" aria-label={t("shop.nav.categories")}>
        {[{ id: "" }, ...CATEGORIES].map((c) => (
          <li key={c.id || "all"}>
            <button
              type="button"
              aria-pressed={category === c.id}
              onClick={() => set("category", c.id)}
              className={cn(
                "h-9 whitespace-nowrap rounded-full border px-4 text-sm font-medium",
                category === c.id
                  ? "border-brand bg-brand text-on-brand"
                  : "border-line-strong bg-surface text-ink hover:bg-surface-sunken",
              )}
            >
              {c.id ? t(`shop.cat.${c.id}`) : t("shop.cat.all")}
            </button>
          </li>
        ))}
        <li>
          <button
            type="button"
            aria-pressed={deals}
            onClick={() => set("deals", deals ? "" : "1")}
            className={cn(
              "h-9 whitespace-nowrap rounded-full border px-4 text-sm font-medium",
              deals ? "border-brand bg-brand text-on-brand" : "border-line-strong bg-surface text-ink hover:bg-surface-sunken",
            )}
          >
            {t("shop.cat.deals")}
          </button>
        </li>
      </ul>
      <div className="mt-4">
        {res.isError ? (
          <ErrorState error={res.error} onRetry={() => void res.refetch()} title={t("shop.home.errorTitle")} />
        ) : res.isPending ? (
          <ul className={GRID} aria-busy>
            <CardSkeletons />
          </ul>
        ) : items.length === 0 ? (
          <EmptyState
            icon={<SearchX aria-hidden />}
            title={t("shop.search.emptyTitle")}
            body={t("shop.search.emptyBody")}
            action={
              <Link to="/custom" className="inline-flex h-11 items-center rounded-md bg-brand px-4 font-semibold text-on-brand">
                {t("shop.custom.cta")}
              </Link>
            }
          />
        ) : (
          <ul className={GRID}>
            {items.map((p) => (
              <ProductCard key={p.product_id} p={p} />
            ))}
          </ul>
        )}
      </div>
    </ShopShell>
  );
}
