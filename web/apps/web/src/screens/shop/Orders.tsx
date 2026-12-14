import "./strings";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ChevronRight, Package, Sparkles } from "lucide-react";
import { listBuyerOrders } from "../../api/endpoints";
import { listShopOrders } from "./api";
import type { ShopOrder } from "./api";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { CardSkeleton } from "../../components/Skeleton";
import { StatusPill } from "../../components/StatusPill";
import { day, num, rupees } from "../../lib/format";
import { cn } from "../../lib/cn";
import { ShopShell } from "./ShopShell";
import { mediaUrl } from "../../lib/media";

export const SHOP_ORDERS_KEY = ["shop", "orders"] as const;

export function statusTone(s: string): string {
  if (s === "DELIVERED") return "text-live-ink";
  if (s === "CANCELLED") return "text-danger";
  return "text-data";
}

function ShopOrderCard({ o }: { o: ShopOrder }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  return (
    <li className="relative overflow-hidden rounded-lg border border-line bg-surface">
      <div className="flex flex-wrap justify-between gap-2 bg-surface-sunken px-4 py-2 text-xs text-ink-muted">
        <span>
          {t("shop.orders.placed")} <span className="text-ink">{day(o.created_at, lang)}</span>
        </span>
        <span>
          {t("shop.orders.total")} <span className="font-semibold text-ink">{rupees(o.total_paise, lang)}</span>
        </span>
      </div>
      <div className="flex items-center gap-3 p-4">
        <img src={mediaUrl(o.items[0]?.image)} alt="" className="size-16 rounded-md object-cover" />
        <div className="min-w-0 flex-1">
          <p className={cn("font-semibold", statusTone(o.status))}>
            {t(`shop.status.${o.status}`)}
            {o.status !== "DELIVERED" && o.status !== "CANCELLED" && (
              <span className="font-normal text-ink-muted"> · {t("shop.orders.arriving", { date: day(o.expected_by, lang) })}</span>
            )}
          </p>
          <Link
            to={`/orders/${encodeURIComponent(o.order_id)}`}
            className="line-clamp-1 text-sm text-ink after:absolute after:inset-0 after:content-[''] hover:text-brand"
          >
            {o.items.map((i) => i.title).join(", ")}
          </Link>
        </div>
        <ChevronRight aria-hidden className="size-5 text-ink-muted" />
      </div>
    </li>
  );
}

function ShopList() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: SHOP_ORDERS_KEY, queryFn: ({ signal }) => listShopOrders(signal) });
  if (q.isPending) return <CardSkeleton lines={3} />;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("shop.orders.errorTitle")} />;
  if (!q.data.items.length)
    return (
      <EmptyState
        icon={<Package aria-hidden />}
        title={t("shop.orders.emptyTitle")}
        body={t("shop.orders.emptyBody")}
        action={
          <Link to="/" className="inline-flex h-11 items-center rounded-md bg-brand px-5 font-semibold text-on-brand">
            {t("shop.cart.continue")}
          </Link>
        }
      />
    );
  return (
    <ul className="space-y-3">
      {q.data.items.map((o) => (
        <ShopOrderCard key={o.order_id} o={o} />
      ))}
    </ul>
  );
}

function CustomList() {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: ["buyer", "orders"], queryFn: ({ signal }) => listBuyerOrders(signal) });
  if (q.isPending) return <CardSkeleton lines={3} />;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("shop.orders.errorTitle")} />;
  if (!q.data.items.length)
    return (
      <EmptyState
        icon={<Sparkles aria-hidden />}
        title={t("shop.orders.customEmptyTitle")}
        body={t("shop.custom.body")}
        action={
          <Link to="/custom/new" className="inline-flex h-11 items-center rounded-md bg-brand px-5 font-semibold text-on-brand">
            {t("shop.custom.cta")}
          </Link>
        }
      />
    );
  return (
    <ul className="space-y-3">
      {q.data.items.map((o) => (
        <li key={o.order_id} className="relative flex items-center gap-3 rounded-lg border border-line bg-surface p-4">
          <div className="min-w-0 flex-1">
            <StatusPill state={o.state} />
            <Link
              to={`/buyer/orders/${encodeURIComponent(o.order_id)}`}
              className="mt-1 block font-medium text-ink after:absolute after:inset-0 after:content-[''] hover:text-brand"
            >
              {o.design_name ?? o.design_class}
            </Link>
            <p className="text-sm text-ink-muted">
              {t("shop.orders.pieces", { n: num(o.qty, i18n.language) })} ·{" "}
              {t("shop.orders.neededBy", { date: day(o.deadline, i18n.language) })}
            </p>
          </div>
          <ChevronRight aria-hidden className="size-5 text-ink-muted" />
        </li>
      ))}
    </ul>
  );
}

export default function Orders() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") === "custom" ? "custom" : "shop";
  return (
    <ShopShell bare>
      <h1 className="text-h2 font-semibold text-ink">{t("shop.orders.title")}</h1>
      <div role="tablist" aria-label={t("shop.orders.title")} className="mt-3 flex gap-1 border-b border-line">
        {(["shop", "custom"] as const).map((k) => (
          <button
            key={k}
            role="tab"
            type="button"
            aria-selected={tab === k}
            onClick={() => setParams(k === "custom" ? { tab: "custom" } : {}, { replace: true })}
            className={cn(
              "h-11 border-b-2 px-4 text-sm font-semibold",
              tab === k ? "border-brand text-brand" : "border-transparent text-ink-muted hover:text-ink",
            )}
          >
            {t(`shop.orders.tab.${k}`)}
          </button>
        ))}
      </div>
      <div role="tabpanel" className="mt-4">
        {tab === "shop" ? <ShopList /> : <CustomList />}
      </div>
    </ShopShell>
  );
}
