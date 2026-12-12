import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { CircleSlash, RefreshCw, WifiOff } from "lucide-react";
import { getPublicCapacity } from "../../api/endpoints";
import { useLive } from "../../api/live";
import { PublicCapacity } from "../../api/schemas";
import { CapacityBar } from "../../components/CapacityBar";
import { LiveIndicator } from "../../components/LiveIndicator";
import { SyntheticBadge } from "../../components/SyntheticBadge";
import { Skeleton, Loading } from "../../components/Skeleton";
import { Button } from "../../components/Button";
import { num, time } from "../../lib/format";
import { useCountUp } from "../../lib/motion";

export const CAPACITY_KEY = ["public-capacity"] as const;

/** Live aggregate of signed pieces in the pilot cluster: GET /v1/public/capacity + SSE /v1/stream/public. */
export function CapacityCard({ clusterName }: { clusterName?: string }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const qc = useQueryClient();
  const q = useQuery({ queryKey: CAPACITY_KEY, queryFn: ({ signal }) => getPublicCapacity(signal) });
  const status = useLive({
    sse: "/v1/stream/public",
    invalidate: [[...CAPACITY_KEY], ["public-clusters"]],
    // `capacity` frames carry the full payload: paint it at once, the refetch confirms it.
    onEvent: (e) => {
      const parsed = PublicCapacity.safeParse(e);
      if (parsed.success) qc.setQueryData(CAPACITY_KEY, parsed.data);
    },
  });

  const totalN = useCountUp(q.data ? q.data.firm_qty + q.data.sourcing_qty : 0);

  const shell = "relative rounded-lg border border-line bg-surface p-6 shadow-md";

  if (q.isPending) {
    return (
      <Loading label={t("landing.capacity.loading")} className={shell}>
        <Skeleton className="w-3/5" />
        <Skeleton shape="title" className="mt-6 w-2/3" />
        <Skeleton shape="bar" className="mt-4 h-4" />
        <div className="mt-4 flex gap-4">
          <Skeleton className="w-20" />
          <Skeleton className="w-24" />
          <Skeleton className="w-20" />
        </div>
        <div className="mt-6 grid grid-cols-2 gap-4 border-t border-line pt-4">
          <Skeleton shape="stat" className="h-8 w-16" />
          <Skeleton shape="stat" className="h-8 w-16" />
        </div>
      </Loading>
    );
  }

  if (q.isError || !q.data) {
    return (
      <section aria-labelledby="cap-title" className={shell}>
        <div className="flex items-start gap-3">
          <span className="grid size-10 shrink-0 place-items-center rounded-full bg-danger-soft text-danger">
            <WifiOff aria-hidden className="size-5" />
          </span>
          <div className="min-w-0">
            <h2 id="cap-title" className="text-h3 font-semibold text-ink">
              {t("landing.capacity.unavailableTitle")}
            </h2>
            <p role="alert" className="mt-1 text-sm text-ink-muted">
              {t("landing.capacity.unavailableBody")}
            </p>
          </div>
        </div>
        <Skeleton shape="bar" className="mt-6 h-4 before:hidden" />
        <Button
          className="mt-6"
          variant="secondary"
          icon={<RefreshCw aria-hidden className="size-4" />}
          pending={q.isFetching}
          pendingLabel={t("common.loading")}
          onClick={() => void q.refetch()}
        >
          {t("common.retry")}
        </Button>
      </section>
    );
  }

  const d = q.data;
  const total = d.firm_qty + d.sourcing_qty;
  const asOf = time(d.as_of, lang);
  const stale = status === "polling" || status === "offline";

  return (
    <section aria-labelledby="cap-title" className={shell}>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        {status === "live" ? (
          <span role="status" className="inline-flex items-center gap-2 text-xs text-ink-muted">
            <span aria-hidden className="size-2 rounded-full bg-live ring-1 ring-live-ink animate-live-pulse motion-reduce:animate-none" />
            {t("landing.capacity.liveDemo")}
          </span>
        ) : (
          <LiveIndicator status={status} />
        )}
        {d.synthetic && <SyntheticBadge />}
      </div>
      <h2 id="cap-title" className="mt-4 text-sm font-semibold text-ink">
        {t("landing.capacity.title")}
        <span className="block font-normal text-ink-muted">{clusterName ?? t("landing.capacity.clusterFallback")}</span>
      </h2>

      {total === 0 ? (
        <div className="mt-6">
          <div className="flex items-center gap-2 text-h3 font-semibold text-ink">
            <CircleSlash aria-hidden className="size-5 text-ink-muted" />
            {t("landing.capacity.emptyTitle")}
          </div>
          <div aria-hidden className="mt-4 h-4 w-full rounded-full border border-line-strong bg-cap-unsourced" />
          <p className="mt-3 text-sm text-ink-muted">{t("landing.capacity.emptyBody")}</p>
        </div>
      ) : (
        <div className="mt-5">
          <p className="flex flex-wrap items-baseline gap-x-3">
            <data value={total} className="text-display font-semibold text-data tabular">
              <span aria-hidden>{num(totalN, lang)}</span>
              <span className="sr-only">{num(total, lang)}</span>
            </data>
            <span className="text-body text-ink-muted">{t("landing.capacity.signedPieces", { count: total })}</span>
          </p>
          <CapacityBar className="mt-4" size="hero" caption={false} total={total} firm={d.firm_qty} sourcing={d.sourcing_qty} legend />
          {stale && <p className="mt-2 text-xs text-ink-muted">{t("landing.capacity.asOfInline", { time: asOf })}</p>}
        </div>
      )}

      <dl className="mt-6 grid grid-cols-2 gap-4 border-t border-line pt-4">
        <div>
          <dt className="text-xs text-ink-muted">{t("landing.capacity.openOrders")}</dt>
          <dd className="mt-1 text-h3 font-semibold text-data">
            <data value={d.open_orders}>{num(d.open_orders, lang)}</data>
          </dd>
        </div>
        <div>
          <dt className="text-xs text-ink-muted">{t("landing.capacity.asOf")}</dt>
          <dd className="mt-1 text-h3 font-semibold text-data">
            <time dateTime={d.as_of}>{asOf}</time>
          </dd>
        </div>
      </dl>
      <p className="mt-4 text-xs text-ink-muted">{t("landing.capacity.aggregate")}</p>
    </section>
  );
}
