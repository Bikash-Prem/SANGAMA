import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { MapPinned, Pencil } from "lucide-react";
import { getCatalog } from "../../api/endpoints";
import type { Catalog } from "../../api/schemas";
import { Button } from "../../components/Button";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Card } from "../../components/Card";
import { Loading, Skeleton } from "../../components/Skeleton";
import { num, pct } from "../../lib/format";
import { getPilotMetrics, qk } from "./api";
import { ClusterDrawer } from "./ClusterDrawer";
import { bpsPct, Ledger, PageHeader, SectionTitle, TableSkeleton, td, th } from "./ui";

type ClusterRow = Catalog["clusters"][number];

export function Clusters() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: qk.catalog, queryFn: ({ signal }) => getCatalog(signal) });
  const [editing, setEditing] = useState<ClusterRow | null>(null);
  const crafts = q.data?.crafts ?? [];
  const craftName = (id: string) => crafts.find((c) => c.craft_id === id)?.name ?? id;

  return (
    <>
      <PageHeader title={t("admin.clusters.title")} sub={t("admin.clusters.sub")} />
      <section aria-labelledby="clusters-h">
        <h2 id="clusters-h" className="sr-only">
          {t("admin.clusters.tableLabel")}
        </h2>
        {q.isPending ? (
          <TableSkeleton label={t("admin.loading")} cols={5} />
        ) : q.isError ? (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} />
        ) : q.data.clusters.length === 0 ? (
          <EmptyState icon={<MapPinned aria-hidden />} title={t("admin.clusters.emptyTitle")} body={t("admin.clusters.emptyBody")} />
        ) : (
          <Ledger label={t("admin.clusters.tableLabel")}>
            <thead>
              <tr>
                <th scope="col" className={th}>{t("admin.clusters.name")}</th>
                <th scope="col" className={th}>{t("admin.clusters.craft")}</th>
                <th scope="col" className={`${th} text-right`}>{t("admin.clusters.feeCol")}</th>
                <th scope="col" className={`${th} text-right`}>{t("admin.clusters.shareCol")}</th>
                <th scope="col" className={`${th} text-right`}>{t("admin.clusters.designsCol")}</th>
                <th scope="col" className={th}><span className="sr-only">{t("admin.actions")}</span></th>
              </tr>
            </thead>
            <tbody>
              {q.data.clusters.map((c) => (
                <tr key={c.cluster_id} className="last:[&>td]:border-b-0">
                  <td className={td}>
                    <span className="font-semibold">{c.name}</span>
                    <span className="block font-mono text-xs text-ink-muted">{c.cluster_id}</span>
                  </td>
                  <td className={td}>{craftName(c.craft_id)}</td>
                  <td className={`${td} tabular text-right text-data`}>{bpsPct(c.fee_bps)}</td>
                  <td className={`${td} tabular text-right text-data`}>{bpsPct(c.max_share_bps)}</td>
                  <td className={`${td} tabular text-right text-data`}>{num(q.data.designs.filter((d) => d.cluster_id === c.cluster_id).length)}</td>
                  <td className={`${td} text-right`}>
                    <Button variant="secondary" size="md" icon={<Pencil aria-hidden className="size-4" />} onClick={() => setEditing(c)} aria-label={t("admin.clusters.editAria", { name: c.name })}>
                      {t("admin.edit")}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </Ledger>
        )}
      </section>
      <div className="lathe-divider my-12" aria-hidden />
      <PilotMetrics />
      <ClusterDrawer cluster={editing} crafts={crafts} mode="full" onClose={() => setEditing(null)} />
    </>
  );
}

function Metric({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="rounded-md border border-line bg-surface p-4">
      <dt className="text-sm text-ink-muted">{label}</dt>
      <dd className="mt-1 font-display text-h2 tabular text-data">{value}</dd>
      {note && <dd className="mt-1 text-xs text-ink-muted">{note}</dd>}
    </div>
  );
}

function PilotMetrics() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: qk.pilot, queryFn: ({ signal }) => getPilotMetrics(signal) });
  const none = t("admin.pilot.none");
  return (
    <section aria-labelledby="pilot-h">
      <SectionTitle id="pilot-h" sub={q.data?.label}>
        {t("admin.pilot.title")}
      </SectionTitle>
      {q.isPending ? (
        <Loading label={t("admin.loading")}>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }, (_, i) => (
              <Skeleton key={i} shape="block" className="h-24" />
            ))}
          </div>
        </Loading>
      ) : q.isError ? (
        <Card>
          <ErrorState error={q.error} onRetry={() => void q.refetch()} />
        </Card>
      ) : (
        <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <Metric
            label={t("admin.pilot.mandateTime")}
            value={q.data.mandate_completion_s.median == null ? none : t("admin.pilot.seconds", { n: Math.round(q.data.mandate_completion_s.median) })}
            note={t("admin.pilot.n", { n: q.data.mandate_completion_s.n })}
          />
          <Metric label={t("admin.pilot.refusal")} value={q.data.guard_refusal_rate == null ? none : pct(q.data.guard_refusal_rate)} />
          <Metric label={t("admin.pilot.quoteToOrder")} value={q.data.quote_to_order_rate == null ? none : pct(q.data.quote_to_order_rate)} />
          <Metric label={t("admin.pilot.onTime")} value={q.data.on_time_rate == null ? none : pct(q.data.on_time_rate)} />
          <Metric
            label={t("admin.pilot.brier")}
            value={q.data.forecast_calibration ? q.data.forecast_calibration.brier.toFixed(3) : none}
            note={t("admin.pilot.brierNote")}
          />
          <Metric
            label={t("admin.pilot.earnings")}
            value={q.data.maker_earnings_vs_prior.median_ratio == null ? none : `${q.data.maker_earnings_vs_prior.median_ratio.toFixed(2)}x`}
            note={`${t("admin.pilot.n", { n: q.data.maker_earnings_vs_prior.n })} · ${q.data.maker_earnings_vs_prior.basis}`}
          />
        </dl>
      )}
    </section>
  );
}
