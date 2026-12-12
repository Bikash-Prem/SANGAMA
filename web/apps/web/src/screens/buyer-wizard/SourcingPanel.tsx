import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { AlertCircle, Info } from "lucide-react";
import { Button } from "../../components/Button";
import { CapacityBar } from "../../components/CapacityBar";
import { GuardResultCard } from "../../components/GuardResultCard";
import { Loading, Skeleton } from "../../components/Skeleton";
import { getPublicCapacity } from "../../api/endpoints";
import type { DesignRow } from "../../api/schemas";
import { num, time } from "../../lib/format";
import { useCountUp } from "../../lib/motion";

export const PUBLIC_CAPACITY_KEY = ["public", "capacity"] as const;

/**
 * Honest pre-submit preview. No order exists yet, so the only real figure is the public count of
 * signed, unreserved pieces in the pilot cluster. The guard decides at quote time; no price here.
 */
export function SourcingPanel({ design, clusterName, qty }: { design: DesignRow | null; clusterName: string | null; qty: number | null }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const cap = useQuery({ queryKey: PUBLIC_CAPACITY_KEY, queryFn: ({ signal }) => getPublicCapacity(signal), refetchInterval: 30_000 });

  const sameCluster = !!design && !!cap.data && design.cluster_id === cap.data.cluster;
  const signed = cap.data?.firm_qty ?? 0;
  const firm = qty ? Math.min(signed, qty) : 0;
  const rest = qty ? qty - firm : 0;
  const firmN = useCountUp(firm);
  const restN = useCountUp(rest);

  let body: React.ReactNode;
  if (!design) {
    body = <p className="text-sm text-ink-muted">{t("buyer-wizard.panel.pickProduct")}</p>;
  } else if (cap.isPending) {
    body = (
      <Loading label={t("buyer-wizard.panel.loading")}>
        <Skeleton className="w-3/4" />
        <Skeleton shape="bar" className="mt-3" />
        <Skeleton className="mt-3 w-1/2" />
      </Loading>
    );
  } else if (cap.isError) {
    body = (
      <div role="alert" className="text-sm">
        <p className="flex items-center gap-2 text-danger">
          <AlertCircle aria-hidden className="size-4 shrink-0" />
          {t("buyer-wizard.panel.error")}
        </p>
        <Button variant="secondary" size="sm" className="mt-3" onClick={() => void cap.refetch()}>
          {t("common.retry")}
        </Button>
      </div>
    );
  } else if (!sameCluster) {
    body = <p className="text-sm text-ink-muted">{t("buyer-wizard.panel.otherCluster", { cluster: clusterName ?? design.cluster_id })}</p>;
  } else if (!qty) {
    body = (
      <p className="text-sm text-ink-muted">
        {t("buyer-wizard.panel.signedNow")}{" "}
        <data value={signed} className="font-semibold text-data">
          {num(signed, lang)}
        </data>{" "}
        {t("buyer-wizard.panel.signedNowUnit")}
      </p>
    );
  } else {
    body = (
      <>
        <p className="tabular-nums text-ink" aria-hidden>
          <span className="text-h3 font-semibold text-data">
            {t("buyer-wizard.panel.firm")} {num(firmN, lang)}
          </span>
          {rest > 0 && (
            <span className="text-sm">
              <span className="text-ink-muted"> · </span>
              <span className="font-semibold text-data">{num(restN, lang)}</span> {t("buyer-wizard.panel.stillNeed")}
            </span>
          )}
        </p>
        <p className="sr-only" aria-live="polite">
          {t("buyer-wizard.panel.srSummary", { firm, rest, qty })}
        </p>
        <CapacityBar total={qty} firm={firm} sourcing={0} caption={false} legend className="mt-3" />
        <p className="mt-3 text-xs text-ink-muted">
          {t("buyer-wizard.panel.previewNote")}
          {cap.data && <> {t("buyer-wizard.panel.asOf", { time: time(cap.data.as_of, lang) })}</>}
        </p>
      </>
    );
  }

  return (
    <section aria-labelledby="bw-panel-title" className="rounded-lg border border-line bg-surface p-4 shadow-sm sm:p-6">
      <h2 id="bw-panel-title" className="font-display text-h3 font-semibold text-brand">
        {t("buyer-wizard.panel.title")}
      </h2>
      {design && (
        <p className="mt-1 text-sm text-ink-muted">
          {design.name}
          {qty ? (
            <>
              {" · "}
              <data value={qty} className="text-data">
                {num(qty, lang)}
              </data>{" "}
              {t("buyer-wizard.home.pieces")}
            </>
          ) : null}
        </p>
      )}
      <div className="mt-4">{body}</div>

      <div className="mt-6 border-t border-line pt-6">
        <h3 className="text-sm font-semibold text-ink">{t("buyer-wizard.panel.quoteTitle")}</h3>
        <GuardResultCard
          view={{ status: "pending", label: t("buyer-wizard.panel.quotePending") }}
          className="mt-3 p-4 shadow-none sm:p-4"
        />
        <p className="mt-3 flex gap-2 text-xs text-ink-muted">
          <Info aria-hidden className="mt-0.5 size-3.5 shrink-0" />
          {t("buyer-wizard.panel.quoteNote")}
        </p>
      </div>
    </section>
  );
}
