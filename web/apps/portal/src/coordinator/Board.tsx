import { Badge, CapacityBand, ErrorState, Icon, Loading, PageHeader, Stat, api, rupees, stream, useI18n } from "@sangama/ds";
import { useEffect } from "react";
import { Link } from "react-router-dom";
import { daysLeft, shortRef } from "../buyer/Orders";
import { messageOf, useAsync } from "../hooks";

const COLUMNS: [string, string][] = [
  ["SOURCING", "Sourcing"],
  ["QUOTED", "Quoted"],
  ["APPROVED", "Approved"],
  ["IN_PRODUCTION", "In production"],
  ["RE_PLANNING", "Re-planning"],
  ["QUALITY_CHECK", "Quality check"],
  ["SETTLED", "Settled"],
];

export function Board() {
  const { t, lang } = useI18n();
  const s = useAsync(() => api("GET", "/v1/board?limit=100"));
  const k = useAsync(() => api("GET", "/v1/board/summary"));
  const { reload: reloadBoard } = s;
  const { reload: reloadSummary } = k;
  useEffect(
    () =>
      stream("/v1/stream/board", () => {
        reloadBoard();
        reloadSummary();
      }),
    [reloadBoard, reloadSummary],
  );
  if (s.loading && !s.data) return <Loading label={t("loading")} lines={6} />;
  if (s.error) return <ErrorState title={t("error.load")} detail={messageOf(s.error)} onRetry={s.reload} />;
  const items: any[] = s.data.items;
  const sum = k.data;

  return (
    <>
      <PageHeader
        title={t("board.title")}
        subtitle="Live view of every order in your cluster. Updates as makers sign, approve and report."
      />
      {sum ? (
        <div className="mb-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          <Stat
            label="Pieces to source"
            value={sum.pieces_to_source}
            tone={sum.pieces_to_source ? "attention" : "plain"}
            icon="makers"
            hint={`across ${sum.open_orders} open orders`}
          />
          <Stat label="Maker approvals pending" value={sum.maker_approvals_pending} icon="clock" />
          <Stat
            label="Missed check-ins"
            value={sum.missed_checkins}
            tone={sum.missed_checkins ? "attention" : "plain"}
            icon="alert"
            hint="early warnings, no penalties"
          />
          <Stat label="Quality queue" value={sum.quality_queue} icon="quality" />
          <Stat label="Orders" value={sum.total_orders} icon="orders" hint={`${sum.by_state.SETTLED ?? 0} settled`} />
        </div>
      ) : null}

      <div className="relative">
        <div
          className="flex snap-x gap-4 overflow-x-auto pb-4"
          // Scrollable region must be keyboard-focusable (WCAG 2.1.1); jsx-a11y does not know role=region is focusable.
          // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
          tabIndex={0}
          role="region"
          aria-label="Order board columns (scroll sideways for more)"
        >
          {COLUMNS.map(([col, name]) => {
            const list = items.filter((o) => o.state === col);
            return (
              <section
                key={col}
                aria-labelledby={`col-${col}`}
                className="flex w-[17rem] shrink-0 snap-start flex-col rounded-[var(--radius-panel)] bg-cream-deep/60 p-3"
              >
                <h2 id={`col-${col}`} className="m-0 mb-3 flex items-center justify-between px-1 font-display text-base font-bold">
                  {name}
                  <span className="rounded-full bg-white px-2 text-sm font-semibold tabular-nums">{list.length}</span>
                </h2>
                {list.length === 0 ? <p className="m-0 px-1 py-6 text-center text-sm text-navy-soft">{t("board.empty")}</p> : null}
                <ul className="m-0 flex list-none flex-col gap-3 p-0">
                  {list.map((o) => {
                    const missed = Object.values(o.missed_checkins ?? {}).flat().length;
                    return (
                      <li key={o.order_id}>
                        <Link
                          to={`/coordinator/orders/${o.order_id}`}
                          className="block rounded-[var(--radius-panel)] border border-line bg-white p-3 text-navy no-underline transition-shadow hover:shadow-md focus-visible:shadow-md"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <span className="font-semibold leading-snug">
                              {o.qty} × {o.design_name}
                            </span>
                            <span className="text-xs text-navy-soft">{shortRef(o.order_id)}</span>
                          </div>
                          <div className="mt-3">
                            <CapacityBand
                              total={o.qty}
                              summary={o.gap_qty > 0 ? `${o.firm_qty} firm, ${o.gap_qty} to source` : `${o.firm_qty} of ${o.qty} planned`}
                              segments={
                                o.lines.length
                                  ? o.lines.map((l: any) => ({ label: l.maker_id, qty: l.qty, confirmed: l.approved }))
                                  : o.firm_qty
                                    ? [{ label: "firm", qty: o.firm_qty }]
                                    : []
                              }
                            />
                          </div>
                          <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-navy-soft">
                            <span className="inline-flex items-center gap-1">
                              <Icon name="calendar" size={14} />
                              {o.state === "SETTLED" ? "delivered" : daysLeft(o.deadline)}
                            </span>
                            {o.price_paise ? (
                              <span className="inline-flex items-center gap-1 tabular-nums">{rupees(o.price_paise, { lang })}</span>
                            ) : null}
                          </div>
                          {missed || o.pending_adjustments || o.last_refusal ? (
                            <div className="mt-2 flex flex-wrap gap-1.5">
                              {missed ? (
                                <Badge tone="attention">
                                  {missed} missed check-in{missed > 1 ? "s" : ""}
                                </Badge>
                              ) : null}
                              {o.pending_adjustments ? <Badge tone="attention">adjustment awaiting maker</Badge> : null}
                              {o.state === "SOURCING" && o.last_refusal ? <Badge>guard refused last price</Badge> : null}
                            </div>
                          ) : null}
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              </section>
            );
          })}
        </div>
      </div>
    </>
  );
}
