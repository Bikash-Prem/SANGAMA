import { lazy, Suspense } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ArrowLeft, ArrowRight, BookOpen, PackageSearch, Plus } from "lucide-react";
import { getBuyerOrder, getOrderMakers, getOrderPassport } from "../../api/endpoints";
import { ApiError } from "../../api/errors";
import { useLive } from "../../api/live";
import type { BuyerOrder } from "../../api/schemas";
import { AppShell } from "../../components/AppShell";
import { AvatarStack } from "../../components/AvatarStack";
import { Banner } from "../../components/Banner";
import { CapacityBar } from "../../components/CapacityBar";
import { Card, CardHeader } from "../../components/Card";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { LiveIndicator } from "../../components/LiveIndicator";
import { Loading, Skeleton } from "../../components/Skeleton";
import { StatusPill } from "../../components/StatusPill";
import { TrackerStepper } from "../../components/Stepper";
import { Timeline } from "../../components/Timeline";
import { day, num } from "../../lib/format";
import { StageProgress, useSteps } from "./Progress";
import { QuotePanel } from "./QuotePanel";

const OrderAdvance = lazy(() => import("../advance"));
const BuyerMandates = lazy(() => import("../orderMandate/panels").then((m) => ({ default: m.BuyerMandates })));

const linkCls = "inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-brand underline-offset-4 hover:underline";

function TrackerSkeleton() {
  const { t } = useTranslation();
  return (
    <Loading label={t("tracker.loading")}>
      <Skeleton className="w-24" />
      <Skeleton shape="title" className="mt-4 h-10 w-2/3 max-w-[480px]" />
      <div className="mt-3 flex gap-3">
        <Skeleton className="h-6 w-28 rounded-full" />
        <Skeleton className="w-40" />
      </div>
      <div className="mt-10 grid gap-8 lg:grid-cols-[minmax(0,1fr)_360px]">
        <div className="space-y-6">
          <div className="rounded-lg border border-line bg-surface p-6 shadow-sm">
            {[0, 1, 2, 3].map((i) => (
              <div key={i} className="flex items-center gap-4 pb-6 last:pb-0">
                <Skeleton shape="circle" />
                <Skeleton className="w-1/3" />
              </div>
            ))}
          </div>
          <div className="rounded-lg border border-line bg-surface p-6 shadow-sm">
            <Skeleton shape="title" className="w-1/4" />
            <Skeleton shape="bar" className="mt-5" />
            <Skeleton className="mt-4 w-1/2" />
          </div>
          <div className="rounded-lg border border-line bg-surface p-6 shadow-sm space-y-4">
            <Skeleton shape="title" className="w-1/4" />
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} shape="bar" className="h-1.5" />
            ))}
          </div>
        </div>
        <div className="space-y-6">
          <Skeleton shape="block" className="h-64" />
          <Skeleton shape="block" className="h-28" />
        </div>
      </div>
    </Loading>
  );
}

function NotFound() {
  const { t } = useTranslation();
  return (
    <>
      <h1 className="sr-only">{t("tracker.notFound.title")}</h1>
      <EmptyState
        icon={<PackageSearch aria-hidden />}
        title={<span className="font-display text-h2">{t("tracker.notFound.title")}</span>}
        body={t("tracker.notFound.body")}
        action={
          <Link
            to="/buyer"
            className="inline-flex h-11 items-center rounded-md bg-brand px-4 font-semibold text-on-brand hover:bg-brand-hover"
          >
            {t("tracker.notFound.cta")}
          </Link>
        }
      />
    </>
  );
}

function Makers({ id }: { id: string }) {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["order-makers", id], queryFn: ({ signal }) => getOrderMakers(id, signal), retry: false });
  return (
    <Card>
      <CardHeader title={t("tracker.makers.title")} sub={t("tracker.makers.sub")} />
      {q.isPending ? (
        <div className="flex">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} shape="circle" className="-ml-2 size-10 ring-2 ring-surface first:ml-0" />
          ))}
        </div>
      ) : q.isError ? (
        <p className="text-sm text-ink-muted">{t("tracker.makers.hidden")}</p>
      ) : (
        <AvatarStack people={q.data.map((m) => ({ first_name: m.first_name, village: m.village, initials: m.initials }))} />
      )}
    </Card>
  );
}

function PassportLink({ id, settled }: { id: string; settled: boolean }) {
  const { t } = useTranslation();
  const q = useQuery({
    queryKey: ["order-passport", id],
    queryFn: ({ signal }) => getOrderPassport(id, signal),
    retry: false,
    enabled: settled,
  });
  if (!q.data) return null;
  return (
    <Card variant="sunken" className="flex items-start gap-4">
      <span className="lathe-rings grid size-12 shrink-0 place-items-center text-brand">
        <BookOpen aria-hidden className="size-5" />
      </span>
      <div className="min-w-0">
        <h2 className="text-h3 font-semibold text-ink">{t("tracker.passport.title")}</h2>
        <p className="text-sm text-ink-muted">{t("tracker.passport.sub")}</p>
        <Link to={`/passport/${q.data.passport_id}`} className={linkCls}>
          {t("tracker.passport.link")}
          <ArrowRight aria-hidden className="size-4" />
        </Link>
      </div>
    </Card>
  );
}

function Related({ order }: { order: BuyerOrder }) {
  const { t } = useTranslation();
  if (!order.parent_id && order.children.length === 0) return null;
  return (
    <Card>
      <CardHeader title={t("tracker.related.title")} />
      <ul className="space-y-1">
        {order.parent_id && (
          <li>
            <Link to={`/buyer/orders/${order.parent_id}`} className={linkCls}>
              <ArrowLeft aria-hidden className="size-4" />
              {t("tracker.related.parent", { ref: order.parent_id })}
            </Link>
          </li>
        )}
        {order.children.map((c) => (
          <li key={c}>
            <Link to={`/buyer/orders/${c}`} className={`${linkCls} font-mono`}>
              {t("tracker.related.child", { ref: c })}
              <ArrowRight aria-hidden className="size-4" />
            </Link>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function OrderView({ order, etag, offline }: { order: BuyerOrder; etag: string | null; offline: boolean }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const steps = useSteps(order);
  const lapsed = order.state === "LAPSED";
  return (
    <>
      <Link to="/buyer" className="inline-flex min-h-11 items-center gap-2 text-sm text-ink-muted hover:text-ink">
        <ArrowLeft aria-hidden className="size-4" />
        {t("tracker.back")}
      </Link>
      <header className="mt-2">
        <p className="font-mono text-xs text-ink-muted">{t("tracker.ref", { ref: order.order_id })}</p>
        <h1 className="mt-1 font-display text-h1 text-ink">{order.design_name ?? order.design_class}</h1>
        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
          <StatusPill state={order.state} />
          <span className="text-ink-muted tabular-nums">
            {t("tracker.neededBy", { date: day(order.deadline, lang) })} ·{" "}
            <span className="text-data">{t("tracker.quote.pieces", { n: num(order.qty, lang) })}</span>
          </span>
        </div>
      </header>
      <hr className="lathe-divider" />
      <div className="space-y-4">
        {offline && <Banner variant="offline">{t("tracker.offline")}</Banner>}
        {lapsed && (
          <Banner
            variant="lapsed"
            action={
              <Link
                to="/buyer/new"
                className="inline-flex h-11 shrink-0 items-center gap-2 rounded-md bg-brand px-4 font-semibold text-on-brand hover:bg-brand-hover"
              >
                <Plus aria-hidden className="size-4" />
                {t("tracker.lapsed.cta")}
              </Link>
            }
          >
            {t("tracker.lapsed.banner")}
          </Banner>
        )}
      </div>
      <div className="mt-6 grid gap-x-8 gap-y-6 lg:grid-cols-[minmax(0,1fr)_360px] lg:grid-rows-[auto_1fr]">
        <section className="min-w-0 lg:col-start-2 lg:row-start-1" aria-label={t("tracker.quote.title")}>
          <h2 className="sr-only">{t("tracker.quote.title")}</h2>
          <QuotePanel key={order.order_id} order={order} etag={etag} />
        </section>
        <div className="min-w-0 space-y-6 lg:col-start-1 lg:row-span-2 lg:row-start-1">
          <Card>
            <h2 className="sr-only">{t("tracker.steps.label")}</h2>
            <TrackerStepper steps={steps} />
          </Card>
          <Card>
            <CardHeader
              title={<span className="font-display">{t("tracker.capacity.title")}</span>}
              sub={t("tracker.capacity.sub", { qty: num(order.qty, lang) })}
            />
            <CapacityBar total={order.qty} firm={order.firm_qty} sourcing={order.sourcing_qty} legend />
          </Card>
          {order.progress && order.progress.stages.length > 0 && (
            <Card>
              <CardHeader title={<span className="font-display">{t("tracker.production.title")}</span>} sub={t("tracker.production.sub")} />
              <StageProgress order={order} />
            </Card>
          )}
          <Card>
            <CardHeader title={<span className="font-display">{t("tracker.timeline.title")}</span>} />
            <Timeline items={order.timeline} label={t("tracker.timeline.label")} />
          </Card>
        </div>
        <aside className="min-w-0 space-y-6 lg:col-start-2 lg:row-start-2">
          {order.state !== "LAPSED" && <Makers id={order.order_id} />}
          {order.state !== "REQUESTED" && (
            <Suspense fallback={null}>
              <OrderAdvance orderId={order.order_id} />
            </Suspense>
          )}
          {order.state !== "LAPSED" && order.state !== "REQUESTED" && order.state !== "SOURCING" && (
            <Suspense fallback={null}>
              <BuyerMandates orderId={order.order_id} />
            </Suspense>
          )}
          {order.state === "SETTLED" && <PassportLink id={order.order_id} settled />}
          <Related order={order} />
        </aside>
      </div>
    </>
  );
}

export default function Tracker() {
  const { t } = useTranslation();
  const { orderId = "" } = useParams();
  const q = useQuery({ queryKey: ["order", orderId], queryFn: ({ signal }) => getBuyerOrder(orderId, signal), enabled: !!orderId });
  const live = useLive({
    sse: `/v1/stream/orders/${orderId}`,
    ws: `/v1/ws/orders/${orderId}`,
    invalidate: [
      ["order", orderId],
      ["order-makers", orderId],
      ["order-passport", orderId],
    ],
    enabled: !!orderId && !!q.data,
  });
  const nav = [
    { to: "/buyer", label: t("tracker.nav.orders"), end: true },
    { to: "/buyer/new", label: t("tracker.nav.new") },
  ];
  const err = q.error;
  const missing = err instanceof ApiError && (err.kind === "not_found" || err.kind === "forbidden");
  return (
    <AppShell nav={nav} right={q.data ? <LiveIndicator status={live} /> : undefined}>
      {q.data ? (
        <OrderView order={q.data.order} etag={q.data.etag} offline={live === "offline"} />
      ) : q.isPending ? (
        <TrackerSkeleton />
      ) : missing || !orderId ? (
        <NotFound />
      ) : (
        <>
          <h1 className="sr-only">{t("common.errorTitle")}</h1>
          <ErrorState error={err} onRetry={() => void q.refetch()} />
        </>
      )}
    </AppShell>
  );
}
