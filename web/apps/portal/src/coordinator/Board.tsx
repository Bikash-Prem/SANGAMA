import { CapacityBand, ErrorState, Loading, StatusPill, api, stream, useI18n } from "@sangama/ds";
import { useEffect } from "react";
import { Link } from "react-router-dom";
import { messageOf, useAsync } from "../hooks";

const COLUMNS = ["SOURCING", "QUOTED", "APPROVED", "IN_PRODUCTION", "RE_PLANNING", "QUALITY_CHECK", "SETTLED"] as const;
const NAMES: Record<string, string> = {
  SOURCING: "Sourcing",
  QUOTED: "Quoted",
  APPROVED: "Approved",
  IN_PRODUCTION: "In production",
  RE_PLANNING: "Re-planning",
  QUALITY_CHECK: "Quality check",
  SETTLED: "Settled",
};

export function Board() {
  const { t } = useI18n();
  const s = useAsync(() => api("GET", "/v1/board?limit=100"));
  useEffect(() => stream("/v1/stream/board", () => s.reload()), []); // eslint-disable-line react-hooks/exhaustive-deps
  if (s.loading && !s.data) return <Loading label={t("loading")} />;
  if (s.error) return <ErrorState title={t("error.load")} detail={messageOf(s.error)} onRetry={s.reload} />;
  const items: any[] = s.data.items;
  return (
    <section className="flex flex-col gap-4">
      <h1>{t("board.title")}</h1>
      <div className="grid snap-x gap-4 overflow-x-auto pb-4 [grid-auto-columns:minmax(16rem,1fr)] [grid-auto-flow:column]">
        {COLUMNS.map((col) => {
          const list = items.filter((o) => o.state === col);
          return (
            <section key={col} aria-labelledby={`col-${col}`} className="snap-start">
              <h2 id={`col-${col}`} className="mb-3 flex items-center justify-between border-b-2 border-navy pb-1 text-lg">
                {NAMES[col]} <span className="font-body text-base font-semibold">{list.length}</span>
              </h2>
              {list.length === 0 ? <p className="text-sm text-navy-soft">{t("board.empty")}</p> : null}
              <ul className="m-0 flex list-none flex-col gap-4 p-0">
                {list.map((o) => (
                  <li key={o.order_id} className="rounded-[var(--radius-panel)] bg-white p-3 ring-1 ring-line">
                    <Link to={`/coordinator/orders/${o.order_id}`} className="font-semibold">
                      {o.qty} × {o.design_class}
                    </Link>
                    <div className="mt-2">
                      <CapacityBand
                        total={o.qty}
                        summary={o.gap_qty > 0 ? `${o.firm_qty} firm, ${o.gap_qty} gap` : `${o.firm_qty} firm`}
                        segments={o.lines.map((l: any) => ({ label: l.maker_id, qty: l.qty, confirmed: l.approved }))}
                      />
                    </div>
                    {Object.keys(o.missed_checkins ?? {}).length ? (
                      <p className="m-0 mt-2">
                        <StatusPill state="RE_PLANNING">missed check-in</StatusPill>
                      </p>
                    ) : null}
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </div>
    </section>
  );
}
