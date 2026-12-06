import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ChevronRight, PackagePlus, Plus } from "lucide-react";
import { AppShell } from "../../components/AppShell";
import { Banner } from "../../components/Banner";
import { CapacityBar } from "../../components/CapacityBar";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Loading, Skeleton } from "../../components/Skeleton";
import { StatusPill } from "../../components/StatusPill";
import { listBuyerOrders } from "../../api/endpoints";
import type { BuyerOrder } from "../../api/schemas";
import { day, num } from "../../lib/format";
import { LinkButton, sentence, useBuyerNav, useOnline } from "./shared";

export const BUYER_ORDERS_KEY = ["buyer", "orders"] as const;

function OrderRow({ o }: { o: BuyerOrder }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  return (
    <li className="group relative rounded-lg border border-line bg-surface p-4 shadow-sm transition-[box-shadow,transform] duration-150 ease-out hover:-translate-y-px hover:shadow-md motion-reduce:hover:translate-y-0 sm:p-6">
      <div className="grid gap-4 md:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_auto] md:items-center md:gap-8">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill state={o.state} />
            <span className="font-mono text-xs text-ink-muted">{o.order_id}</span>
          </div>
          <h2 className="mt-2 text-h3 font-semibold text-ink">
            <Link to={`/buyer/orders/${encodeURIComponent(o.order_id)}`} className="after:absolute after:inset-0 after:rounded-lg after:content-[''] hover:text-brand">
              {o.design_name ?? o.design_class}
            </Link>
          </h2>
          <p className="mt-1 text-sm text-ink-muted">
            <data value={o.qty} className="text-data">
              {num(o.qty, lang)}
            </data>{" "}
            {t("buyer-wizard.home.pieces")}
            {o.status_text && (
              <>
                <span aria-hidden> · </span>
                {sentence(o.status_text)}
              </>
            )}
          </p>
        </div>
        <CapacityBar total={o.qty} firm={o.firm_qty} sourcing={o.sourcing_qty} />
        <div className="flex items-center justify-between gap-4 md:justify-end">
          <p className="text-sm text-ink-muted">
            {t("buyer-wizard.home.neededBy")}{" "}
            <time dateTime={o.deadline} className="text-data">
              {day(o.deadline, lang)}
            </time>
          </p>
          <ChevronRight aria-hidden className="size-5 text-ink-muted transition-colors duration-150 group-hover:text-brand" />
        </div>
      </div>
    </li>
  );
}

function RowSkeleton() {
  return (
    <li className="rounded-lg border border-line bg-surface p-4 shadow-sm sm:p-6">
      <div className="grid gap-4 md:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_auto] md:items-center md:gap-8">
        <div className="space-y-3">
          <Skeleton className="h-6 w-28 rounded-full" />
          <Skeleton shape="title" className="w-3/4" />
          <Skeleton className="w-1/2" />
        </div>
        <div className="space-y-2">
          <Skeleton className="w-2/3" />
          <Skeleton shape="bar" />
        </div>
        <Skeleton className="w-36" />
      </div>
    </li>
  );
}

export default function BuyerHome() {
  const { t } = useTranslation();
  const nav = useBuyerNav();
  const online = useOnline();
  const q = useQuery({ queryKey: BUYER_ORDERS_KEY, queryFn: ({ signal }) => listBuyerOrders(signal) });
  const items = q.data?.items ?? [];

  return (
    <AppShell nav={nav}>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-ink-muted">{t("buyer-wizard.home.eyebrow")}</p>
          <h1 className="mt-1 font-display text-h1 font-semibold text-brand">{t("buyer-wizard.home.title")}</h1>
        </div>
        <LinkButton to="/buyer/new" icon={<Plus aria-hidden className="size-4" />}>
          {t("buyer-wizard.home.newRequest")}
        </LinkButton>
      </div>
      <div aria-hidden className="lathe-divider mt-6 mb-8" />

      {!online && (
        <Banner variant="offline" className="mb-6">
          {t("buyer-wizard.home.offline")}
        </Banner>
      )}

      {q.isPending ? (
        <Loading label={t("buyer-wizard.home.loading")}>
          <ul className="space-y-4">
            <RowSkeleton />
            <RowSkeleton />
            <RowSkeleton />
          </ul>
        </Loading>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("buyer-wizard.home.errorTitle")} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={<PackagePlus aria-hidden />}
          title={t("buyer-wizard.home.emptyTitle")}
          body={t("buyer-wizard.home.emptyBody")}
          action={<LinkButton to="/buyer/new">{t("buyer-wizard.home.newRequest")}</LinkButton>}
        />
      ) : (
        <>
          <p className="mb-4 text-sm text-ink-muted" aria-live="polite">
            {t("buyer-wizard.home.count", { count: items.length })}
          </p>
          <ul className="space-y-4">
            {items.map((o) => (
              <OrderRow key={o.order_id} o={o} />
            ))}
          </ul>
        </>
      )}
    </AppShell>
  );
}
