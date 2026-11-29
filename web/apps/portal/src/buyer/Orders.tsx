import { Button, CapacityBand, EmptyState, ErrorState, Loading, StatusPill, api, day, useI18n } from "@sangama/ds";
import { Link, useNavigate } from "react-router-dom";
import { messageOf, traceOf, useAsync } from "../hooks";

export function bandSummary(t: (k: string, v?: Record<string, string | number>) => string, o: any): string {
  if (o.state === "RE_PLANNING") return t("order.replan", { firm: o.firm_qty, gap: o.sourcing_qty });
  return o.sourcing_qty > 0 ? t("order.firm", { firm: o.firm_qty, qty: o.qty, gap: o.sourcing_qty }) : t("order.all", { qty: o.qty });
}

export function Orders() {
  const { t, lang } = useI18n();
  const nav = useNavigate();
  const s = useAsync(() => api("GET", "/v1/orders?limit=50"));
  return (
    <section className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1>{t("orders.title")}</h1>
        <Button onClick={() => nav("/buyer/new")}>{t("nav.new")}</Button>
      </div>
      {s.loading ? <Loading label={t("loading")} /> : null}
      {s.error ? (
        <ErrorState
          title={t("error.load")}
          detail={messageOf(s.error)}
          traceId={traceOf(s.error)}
          onRetry={s.reload}
          retryLabel={t("error.retry")}
        />
      ) : null}
      {s.data && s.data.items.length === 0 ? (
        <EmptyState
          title={t("orders.empty")}
          body={t("orders.empty.body")}
          action={<Button onClick={() => nav("/buyer/new")}>{t("nav.new")}</Button>}
        />
      ) : null}
      <ul className="m-0 flex list-none flex-col gap-6 p-0">
        {s.data?.items.map((o: any) => (
          <li key={o.order_id} className="border-b border-line pb-5">
            <div className="mb-3 flex flex-wrap items-baseline gap-3">
              <Link to={`/buyer/orders/${o.order_id}`} className="font-display text-xl font-bold">
                {o.qty} × {o.design_class}
              </Link>
              <StatusPill state={o.state}>{o.status_text}</StatusPill>
              <span className="text-navy-soft">{day(o.deadline, lang)}</span>
            </div>
            <CapacityBand total={o.qty} summary={bandSummary(t, o)} segments={o.firm_qty ? [{ label: "firm", qty: o.firm_qty }] : []} />
          </li>
        ))}
      </ul>
    </section>
  );
}
