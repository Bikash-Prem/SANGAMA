import "./strings";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Check, CheckCircle2, PackageX } from "lucide-react";
import { cancelShopOrder, getShopOrder } from "./api";
import type { ShopOrder } from "./api";
import { useAction } from "../../api/useAction";
import { Banner } from "../../components/Banner";
import { Button } from "../../components/Button";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { CardSkeleton } from "../../components/Skeleton";
import { day, rupees, time } from "../../lib/format";
import { cn } from "../../lib/cn";
import { ShopShell } from "./ShopShell";
import { statusTone } from "./Orders";
import { mediaUrl } from "../../lib/media";

export const FLOW = ["PLACED", "PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED"] as const;

/** Delivery progress with the date each step happened (no map). */
export function DeliverySteps({ o }: { o: ShopOrder }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const when = new Map(o.history.map((h) => [h.status, h.at]));
  if (o.status === "CANCELLED") {
    return (
      <p className="font-semibold text-danger">
        {t("shop.status.CANCELLED")} · {day(when.get("CANCELLED"), lang)}
      </p>
    );
  }
  const current = FLOW.indexOf(o.status as (typeof FLOW)[number]);
  return (
    <ol className="relative space-y-0">
      {FLOW.map((s, i) => {
        const done = i <= current;
        const at = when.get(s);
        return (
          <li key={s} className="relative flex gap-3 pb-5 last:pb-0" aria-current={i === current ? "step" : undefined}>
            {i < FLOW.length - 1 && (
              <span
                aria-hidden
                className={cn("absolute left-[11px] top-6 h-[calc(100%-1.25rem)] w-0.5", i < current ? "bg-live" : "bg-line")}
              />
            )}
            <span
              aria-hidden
              className={cn(
                "relative z-10 grid size-6 shrink-0 place-items-center rounded-full border-2",
                done ? "border-live bg-live text-ink" : "border-line-strong bg-surface",
              )}
            >
              {done && <Check className="size-3.5" />}
            </span>
            <div className="-mt-0.5">
              <p className={cn("font-medium", done ? "text-ink" : "text-ink-muted")}>{t(`shop.status.${s}`)}</p>
              <p className="text-sm text-ink-muted">
                {at
                  ? `${day(at, lang)}, ${time(at, lang)}`
                  : s === "DELIVERED"
                    ? t("shop.orders.expected", { date: day(o.expected_by, lang) })
                    : t("shop.orders.pending")}
              </p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}

export default function OrderDetail() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { orderId = "" } = useParams();
  const [params] = useSearchParams();
  const key = ["shop", "order", orderId];
  const q = useQuery({ queryKey: key, queryFn: ({ signal }) => getShopOrder(orderId, signal), refetchInterval: 30_000 });
  const cancel = useAction({
    run: (_: void, k: string) => cancelShopOrder(orderId, k),
    invalidate: [["shop"]],
    onConflict: "show",
  });

  if (q.isError) {
    const missing = (q.error as { kind?: string }).kind === "not_found";
    return (
      <ShopShell bare>
        {missing ? (
          <EmptyState icon={<PackageX aria-hidden />} title={t("shop.orders.notFound")} body="" />
        ) : (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("shop.orders.errorTitle")} />
        )}
      </ShopShell>
    );
  }
  const o = q.data;
  return (
    <ShopShell bare>
      <Link to="/orders" className="text-sm text-data hover:underline">
        ‹ {t("shop.orders.title")}
      </Link>
      {params.get("placed") === "1" && (
        <div className="mt-3 flex items-start gap-3 rounded-lg border border-live bg-live-soft p-4 text-live-ink" role="status">
          <CheckCircle2 aria-hidden className="mt-0.5 size-6 shrink-0" />
          <div>
            <p className="font-semibold">{t("shop.orders.thanks")}</p>
            <p className="text-sm">{o ? t("shop.orders.thanksBody", { date: day(o.expected_by, lang) }) : null}</p>
          </div>
        </div>
      )}
      {!o ? (
        <div className="mt-4">
          <CardSkeleton lines={5} />
        </div>
      ) : (
        <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1fr)_340px]">
          <div className="space-y-4">
            <section className="rounded-lg border border-line bg-surface p-4">
              <h1 className={cn("text-h2 font-semibold", statusTone(o.status))}>{t(`shop.status.${o.status}`)}</h1>
              <p className="text-sm text-ink-muted">
                {t("shop.orders.orderNo")} {o.order_id} · {t("shop.orders.placed")} {day(o.created_at, lang)}
              </p>
              <div className="mt-4">
                <DeliverySteps o={o} />
              </div>
            </section>
            <section className="rounded-lg border border-line bg-surface p-4">
              <h2 className="text-h3 font-semibold text-ink">{t("shop.orders.items")}</h2>
              <ul className="mt-2 divide-y divide-line">
                {o.items.map((i) => (
                  <li key={i.product_id} className="flex items-center gap-3 py-2">
                    <img src={mediaUrl(i.image)} alt="" className="size-16 rounded-md object-cover" />
                    <span className="min-w-0 flex-1">
                      <Link to={`/item/${encodeURIComponent(i.product_id)}`} className="line-clamp-2 text-sm text-ink hover:text-brand">
                        {i.title}
                      </Link>
                      <span className="text-sm text-ink-muted">{t("shop.checkout.qty", { n: i.qty })}</span>
                    </span>
                    <span className="text-sm font-semibold">{rupees(i.qty * i.price_paise, lang)}</span>
                  </li>
                ))}
              </ul>
            </section>
          </div>
          <aside className="h-fit space-y-4">
            <section className="rounded-lg border border-line bg-surface p-4 text-sm">
              <h2 className="font-semibold text-ink">{t("shop.orders.payment")}</h2>
              <p className="text-ink">{t("shop.checkout.cod")}</p>
              <p className="mt-2 flex justify-between font-semibold text-ink">
                <span>{t("shop.checkout.total")}</span>
                {rupees(o.total_paise, lang)}
              </p>
            </section>
            {o.address && (
              <section className="rounded-lg border border-line bg-surface p-4 text-sm text-ink">
                <h2 className="font-semibold">{t("shop.orders.shipTo")}</h2>
                <p>{o.address.name}</p>
                <p>{o.address.line1}</p>
                {o.address.line2 && <p>{o.address.line2}</p>}
                <p>
                  {o.address.city}, {o.address.state} {o.address.pincode}
                </p>
                <p>{o.address.phone}</p>
              </section>
            )}
            {o.cancellable && (
              <div className="space-y-2">
                {cancel.error && <Banner variant="retry">{cancel.error.message}</Banner>}
                <Button variant="secondary" className="w-full" pending={cancel.pending} onClick={() => void cancel.run()}>
                  {t("shop.orders.cancel")}
                </Button>
              </div>
            )}
          </aside>
        </div>
      )}
    </ShopShell>
  );
}
