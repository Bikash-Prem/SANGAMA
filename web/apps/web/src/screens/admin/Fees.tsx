import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Percent, Pencil, ShieldCheck } from "lucide-react";
import { getCatalog } from "../../api/endpoints";
import type { Catalog } from "../../api/schemas";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { CardSkeleton, Loading } from "../../components/Skeleton";
import { rupees } from "../../lib/format";
import { qk } from "./api";
import { ClusterDrawer, FEE_MAX_BPS } from "./ClusterDrawer";
import { bpsPct, PageHeader } from "./ui";

type ClusterRow = Catalog["clusters"][number];
const EXAMPLE_PAISE = 10_000_00; // a 10,000 rupee order, for the worked example

export function Fees() {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: qk.catalog, queryFn: ({ signal }) => getCatalog(signal) });
  const [editing, setEditing] = useState<ClusterRow | null>(null);

  return (
    <>
      <PageHeader title={t("admin.fees.title")} sub={t("admin.fees.sub")} />
      <div className="mb-8 flex items-start gap-3 rounded-lg bg-data-soft px-4 py-3 text-sm text-data">
        <ShieldCheck aria-hidden className="mt-0.5 size-5 shrink-0" />
        <p>{t("admin.fees.explain", { max: FEE_MAX_BPS, maxPct: bpsPct(FEE_MAX_BPS) })}</p>
      </div>
      {q.isPending ? (
        <Loading label={t("admin.loading")}>
          <div className="grid gap-4 md:grid-cols-2">
            <CardSkeleton />
            <CardSkeleton />
          </div>
        </Loading>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : q.data.clusters.length === 0 ? (
        <EmptyState icon={<Percent aria-hidden />} title={t("admin.clusters.emptyTitle")} body={t("admin.clusters.emptyBody")} />
      ) : (
        <ul className="grid gap-4 md:grid-cols-2">
          {q.data.clusters.map((c) => {
            const feePaise = Math.round((EXAMPLE_PAISE * c.fee_bps) / 10000);
            return (
              <li key={c.cluster_id}>
                <Card className="flex h-full flex-col">
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0">
                      <h2 className="font-display text-h3 font-semibold text-ink">{c.name}</h2>
                      <p className="font-mono text-xs text-ink-muted">{c.cluster_id}</p>
                    </div>
                    <Button
                      variant="secondary"
                      icon={<Pencil aria-hidden className="size-4" />}
                      onClick={() => setEditing(c)}
                      aria-label={t("admin.fees.editAria", { name: c.name })}
                    >
                      {t("admin.edit")}
                    </Button>
                  </div>
                  <dl className="mt-6 grid grid-cols-2 gap-4">
                    <div>
                      <dt className="text-sm text-ink-muted">{t("admin.fees.feeShort")}</dt>
                      <dd className="mt-1 font-display text-h1 tabular text-data">{bpsPct(c.fee_bps)}</dd>
                      <dd className="tabular text-xs text-ink-muted">{c.fee_bps} bps</dd>
                    </div>
                    <div>
                      <dt className="text-sm text-ink-muted">{t("admin.fees.shareShort")}</dt>
                      <dd className="mt-1 font-display text-h1 tabular text-data">{bpsPct(c.max_share_bps)}</dd>
                      <dd className="tabular text-xs text-ink-muted">{c.max_share_bps} bps</dd>
                    </div>
                  </dl>
                  <p className="mt-6 border-t border-line pt-4 text-sm text-ink-muted">
                    {t("admin.fees.example", {
                      order: rupees(EXAMPLE_PAISE, i18n.language),
                      fee: rupees(feePaise, i18n.language),
                      share: bpsPct(c.max_share_bps),
                    })}
                  </p>
                </Card>
              </li>
            );
          })}
        </ul>
      )}
      <ClusterDrawer cluster={editing} crafts={q.data?.crafts ?? []} mode="fees" onClose={() => setEditing(null)} />
    </>
  );
}
