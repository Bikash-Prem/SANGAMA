import { useQuery } from "@tanstack/react-query";
import { AlertCircle, ArrowLeft, CheckCircle2, Clock, IndianRupee, WifiOff } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { getEarnings } from "../../api/endpoints";
import { ApiError } from "../../api/errors";
import { Button } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { Loading, Skeleton } from "../../components/Skeleton";
import { SpeakNumber } from "../../components/maker/SpeakNumber";
import { num, rupees, time } from "../../lib/format";
import { designName } from "./job";
import { useOutbox } from "./outbox";

export function MakerEarnings({ makerId }: { makerId: string }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { online } = useOutbox();
  const q = useQuery({ queryKey: ["maker", "earnings", makerId], queryFn: ({ signal }) => getEarnings(makerId, signal) });

  return (
    <div className="pb-10 pt-2">
      <Link to="/maker" className="inline-flex items-center gap-2 rounded-md pr-3 font-semibold text-brand">
        <ArrowLeft aria-hidden className="size-6" />
        {t("maker.earnings.back")}
      </Link>
      <h1 tabIndex={-1} className="mt-1 flex items-center gap-3 font-display text-h2 font-semibold text-ink">
        <IndianRupee aria-hidden className="size-8 text-brand" />
        {t("maker.earnings.title")}
      </h1>

      {q.isPending && q.fetchStatus === "paused" ? (
        <p className="mt-6 flex items-center gap-3 rounded-md bg-warn-soft p-4 text-warn-ink">
          <WifiOff aria-hidden className="size-6 shrink-0" />
          {t("maker.offlineNoData")}
        </p>
      ) : q.isPending ? (
        <Loading label={t("maker.earnings.loading")} className="mt-6 space-y-4">
          <Skeleton shape="block" className="h-[104px] w-full" />
          <Skeleton shape="block" className="h-[104px] w-full" />
          <Skeleton shape="block" className="h-20 w-full" />
        </Loading>
      ) : q.isError && !q.data ? (
        <div role="alert" className="mt-6 rounded-lg border border-line bg-surface p-4">
          <p className="flex items-center gap-2 font-semibold text-danger">
            <AlertCircle aria-hidden className="size-6" />
            {t("maker.earnings.errorTitle")}
          </p>
          <p className="mt-1 text-ink-muted">{t("maker.errorBody")}</p>
          {q.error instanceof ApiError && q.error.traceId && (
            <p className="mt-1 font-mono text-xs text-ink-muted">trace {q.error.traceId}</p>
          )}
          <Button size="maker" variant="secondary" className="mt-4" onClick={() => void q.refetch()}>
            {t("maker.retry")}
          </Button>
        </div>
      ) : q.data ? (
        <>
          {!online && (
            <p className="mt-3 text-ink-muted">{t("maker.earnings.asOf", { time: time(new Date(q.dataUpdatedAt).toISOString(), lang) })}</p>
          )}
          <dl className="mt-5 divide-y divide-line rounded-lg border border-line bg-surface px-4 shadow-sm">
            <div className="py-3">
              <dt className="flex items-center gap-2 text-ink-muted">
                <CheckCircle2 aria-hidden className="size-5 text-live-ink" />
                {t("maker.earnings.paid")}
              </dt>
              <dd>
                <SpeakNumber
                  value={q.data.paid_paise / 100}
                  unit=""
                  display={rupees(q.data.paid_paise, lang)}
                  spoken={`${t("maker.earnings.paid")}: ${rupees(q.data.paid_paise, lang)}`}
                />
              </dd>
            </div>
            <div className="py-3">
              <dt className="flex items-center gap-2 text-ink-muted">
                <Clock aria-hidden className="size-5 text-warn-ink" />
                {t("maker.earnings.pending")}
              </dt>
              <dd>
                <SpeakNumber
                  value={q.data.pending_paise / 100}
                  unit=""
                  display={rupees(q.data.pending_paise, lang)}
                  spoken={`${t("maker.earnings.pending")}: ${rupees(q.data.pending_paise, lang)}`}
                />
              </dd>
            </div>
          </dl>

          <p className="mt-3 text-ink-muted">{t("maker.earnings.note")}</p>

          <div className="lathe-divider my-8" aria-hidden />

          <h2 className="font-display text-h3 font-semibold text-ink">{t("maker.earnings.orders")}</h2>
          {q.data.orders.length === 0 ? (
            <EmptyState
              icon={<IndianRupee aria-hidden />}
              title={t("maker.earnings.empty")}
              body={t("maker.earnings.emptyBody")}
              className="py-6"
            />
          ) : (
            <ul className="mt-4 space-y-3">
              {q.data.orders.map((o) => {
                const settled = o.state === "SETTLED";
                return (
                  <li key={o.order_id} className="rounded-lg border border-line bg-surface p-4 shadow-sm">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-semibold text-ink">{designName(o.design_class)}</p>
                      <p
                        className={`inline-flex items-center gap-2 rounded-full px-3 py-1 ${settled ? "bg-live-soft text-live-ink" : "bg-warn-soft text-warn-ink"}`}
                      >
                        {settled ? <CheckCircle2 aria-hidden className="size-5" /> : <Clock aria-hidden className="size-5" />}
                        {settled ? t("maker.earnings.statePaid") : t("maker.earnings.statePending")}
                      </p>
                    </div>
                    <p className="mt-1 text-ink-muted">{t("maker.earnings.pieces", { n: num(o.qty, lang) })}</p>
                    <dl className="mt-2 grid grid-cols-2 gap-2">
                      <div>
                        <dt className="text-ink-muted">{t("maker.earnings.paid")}</dt>
                        <dd className="text-h3 font-bold tabular-nums text-data">{rupees(o.paid_paise, lang)}</dd>
                      </div>
                      <div>
                        <dt className="text-ink-muted">{t("maker.earnings.pending")}</dt>
                        <dd className="text-h3 font-bold tabular-nums text-data">{rupees(o.pending_paise, lang)}</dd>
                      </div>
                    </dl>
                    <p className="mt-2 font-mono text-xs text-ink-muted">{o.order_id}</p>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      ) : null}
    </div>
  );
}
