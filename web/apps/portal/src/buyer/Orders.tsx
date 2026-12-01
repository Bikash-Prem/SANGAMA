import {
  Button,
  Card,
  CapacityBand,
  EmptyState,
  ErrorState,
  Icon,
  Loading,
  PageHeader,
  Stat,
  StatusPill,
  api,
  day,
  rupees,
  useI18n,
} from "@sangama/ds";
import { Link, useNavigate } from "react-router-dom";
import { messageOf, traceOf, useAsync } from "../hooks";

export function bandSummary(t: (k: string, v?: Record<string, string | number>) => string, o: any): string {
  if (o.state === "RE_PLANNING") return t("order.replan", { firm: o.firm_qty, gap: o.sourcing_qty });
  return o.sourcing_qty > 0 ? t("order.firm", { firm: o.firm_qty, qty: o.qty, gap: o.sourcing_qty }) : t("order.all", { qty: o.qty });
}

export function shortRef(id: string): string {
  return id.replace(/^ord_/, "").slice(0, 6).toUpperCase();
}

export function daysLeft(iso: string | null): string {
  if (!iso) return "";
  const d = Math.ceil((new Date(iso + "T23:59:59").getTime() - Date.now()) / 86400000);
  return d < 0 ? `${-d} days late` : d === 0 ? "due today" : `${d} days left`;
}

export function Orders() {
  const { t, lang } = useI18n();
  const nav = useNavigate();
  const s = useAsync(() => api("GET", "/v1/orders?limit=100"));
  const items: any[] = s.data?.items ?? [];
  const decide = items.filter((o) => o.state === "QUOTED" && !o.quote?.buyer_accepted).length;
  const making = items.filter((o) => ["APPROVED", "IN_PRODUCTION", "QUALITY_CHECK", "RE_PLANNING"].includes(o.state)).length;
  const sourcing = items.filter((o) => ["REQUESTED", "SOURCING"].includes(o.state)).length;
  const delivered = items.filter((o) => o.state === "SETTLED").length;

  return (
    <>
      <PageHeader
        title={t("orders.title")}
        subtitle="Every quote below was checked against what the makers have actually signed."
        actions={
          <Button onClick={() => nav("/buyer/new")} icon={<Icon name="plus" />}>
            {t("nav.new")}
          </Button>
        }
      />
      {s.loading && !s.data ? <Loading label={t("loading")} /> : null}
      {s.error ? (
        <ErrorState
          title={t("error.load")}
          detail={messageOf(s.error)}
          traceId={traceOf(s.error)}
          onRetry={s.reload}
          retryLabel={t("error.retry")}
        />
      ) : null}
      {s.data ? (
        <>
          <div className="mb-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat
              label="Needs your decision"
              value={decide}
              tone={decide ? "attention" : "plain"}
              icon="alert"
              hint="quotes ready to accept"
            />
            <Stat label="Being sourced" value={sourcing} icon="makers" hint="makers being matched" />
            <Stat label="In production" value={making} icon="layers" hint="tracked stage by stage" />
            <Stat label="Delivered" value={delivered} tone={delivered ? "good" : "plain"} icon="check" />
          </div>
          {items.length === 0 ? (
            <Card className="p-8">
              <EmptyState
                title={t("orders.empty")}
                body={t("orders.empty.body")}
                action={
                  <Button onClick={() => nav("/buyer/new")} icon={<Icon name="plus" />}>
                    {t("nav.new")}
                  </Button>
                }
              />
            </Card>
          ) : (
            <Card className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full min-w-[56rem] border-collapse text-left">
                  <caption className="sr-only">Your orders</caption>
                  <thead className="bg-cream text-sm text-navy-soft">
                    <tr>
                      <th className="px-5 py-3 font-semibold">Order</th>
                      <th className="px-3 py-3 font-semibold">Status</th>
                      <th className="w-72 px-3 py-3 font-semibold">Pieces signed</th>
                      <th className="px-3 py-3 font-semibold">Needed by</th>
                      <th className="px-5 py-3 text-right font-semibold">Value</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((o) => (
                      <tr key={o.order_id} className="border-t border-line hover:bg-cream/60">
                        <td className="px-5 py-4">
                          <Link to={`/buyer/orders/${o.order_id}`} className="font-semibold text-navy no-underline hover:underline">
                            {o.qty} × {o.design_name}
                          </Link>
                          <div className="text-sm text-navy-soft">Ref {shortRef(o.order_id)}</div>
                        </td>
                        <td className="px-3 py-4">
                          <StatusPill state={o.state}>{o.status_text}</StatusPill>
                        </td>
                        <td className="px-3 py-4">
                          <CapacityBand
                            total={o.qty}
                            summary={`${o.firm_qty} of ${o.qty}`}
                            segments={o.firm_qty ? [{ label: "firm", qty: o.firm_qty }] : []}
                          />
                        </td>
                        <td className="px-3 py-4">
                          <div>{day(o.deadline, lang)}</div>
                          <div className="text-sm text-navy-soft">{o.state === "SETTLED" ? "delivered" : daysLeft(o.deadline)}</div>
                        </td>
                        <td className="px-5 py-4 text-right tabular-nums">
                          {o.quote ? rupees(o.quote.price_paise, { lang }) : <span className="text-navy-soft">awaiting quote</span>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </>
      ) : null}
    </>
  );
}
