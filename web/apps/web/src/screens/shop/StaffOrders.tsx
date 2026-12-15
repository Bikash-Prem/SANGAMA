import "./strings";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Package } from "lucide-react";
import { advanceShopOrder, listShopOrders } from "./api";
import type { ShopOrder } from "./api";
import { useAction } from "../../api/useAction";
import { AppShell } from "../../components/AppShell";
import { Button } from "../../components/Button";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { CardSkeleton } from "../../components/Skeleton";
import { day, rupees } from "../../lib/format";
import { cn } from "../../lib/cn";
import { FLOW } from "./OrderDetail";
import { statusTone } from "./Orders";

const KEY = ["shop", "staff-orders"];

function Row({ o }: { o: ShopOrder }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const i = FLOW.indexOf(o.status as (typeof FLOW)[number]);
  const next = i >= 0 && i < FLOW.length - 1 ? FLOW[i + 1] : null;
  const act = useAction({ run: (_: void, k: string) => advanceShopOrder(o.order_id, next ?? "", k), invalidate: [KEY] });
  return (
    <li className="grid gap-3 rounded-lg border border-line bg-surface p-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center">
      <div className="min-w-0">
        <p className={cn("font-semibold", statusTone(o.status))}>{t(`shop.status.${o.status}`)}</p>
        <p className="line-clamp-1 text-sm text-ink">{o.items.map((x) => `${x.qty} × ${x.title}`).join(", ")}</p>
        <p className="text-xs text-ink-muted">
          {o.order_id} · {day(o.created_at, lang)} · {rupees(o.total_paise, lang)} · {t("shop.checkout.cod")}
          {o.address && ` · ${o.address.city} ${o.address.pincode}`}
        </p>
      </div>
      {next && (
        <Button size="sm" pending={act.pending} onClick={() => void act.run()}>
          {t(`shop.staff.to.${next}`)}
        </Button>
      )}
    </li>
  );
}

/** Cluster staff: shop orders to pack and dispatch, one step at a time. */
export default function StaffOrders() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: KEY, queryFn: ({ signal }) => listShopOrders(signal), refetchInterval: 20_000 });
  return (
    <AppShell
      nav={[
        { to: "/coordinator", label: t("kanban.nav"), end: true },
        { to: "/coordinator/shop", label: t("shop.staff.nav") },
        { to: "/sell", label: t("kanban.productsNav") },
        { to: "/coordinator/sellers", label: t("kanban.sellersNav") },
        { to: "/coordinator/reviews", label: t("kanban.reviewsNav") },
      ]}
    >
      <h1 className="font-display text-h1 font-semibold text-brand">{t("shop.staff.title")}</h1>
      <div className="mt-4">
        {q.isPending ? (
          <CardSkeleton lines={4} />
        ) : q.isError ? (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("shop.orders.errorTitle")} />
        ) : !q.data.items.length ? (
          <EmptyState icon={<Package aria-hidden />} title={t("shop.staff.emptyTitle")} body={t("shop.staff.emptyBody")} />
        ) : (
          <ul className="space-y-3">
            {q.data.items.map((o) => (
              <Row key={o.order_id} o={o} />
            ))}
          </ul>
        )}
      </div>
    </AppShell>
  );
}
