import { lazy, Suspense, useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  BadgeCheck,
  ClipboardCheck,
  ExternalLink,
  Hammer,
  IndianRupee,
  RefreshCcw,
  ScrollText,
  Truck,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import * as E from "../../api/endpoints";
import { ApiError } from "../../api/errors";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { CapacityBar } from "../../components/CapacityBar";
import { Drawer } from "../../components/Drawer";
import { ErrorState } from "../../components/EmptyState";
import { Input, Select } from "../../components/Field";
import { GuardResultCard } from "../../components/GuardResultCard";
import { Loading, Skeleton } from "../../components/Skeleton";
import { StatusPill } from "../../components/StatusPill";
import { Timeline } from "../../components/Timeline";
import { cn } from "../../lib/cn";
import { day, num, rupees } from "../../lib/format";
import {
  COLUMNS,
  attentionReasons,
  fetchMakerNames,
  columnOf,
  humanEvent,
  makersWaiting,
  shortRef,
  transition,
  type BoardOrder,
  type ColumnId,
} from "./board";

const INVALIDATE = [["board"], ["board-summary"], ["board-order"]];

type Props = {
  orderId: string | undefined;
  onClose: () => void;
  move: (o: BoardOrder, to: ColumnId) => Promise<boolean>;
  moving: boolean;
};

export function OrderDrawer({ orderId, onClose, move, moving }: Props) {
  const { t } = useTranslation();
  const q = useQuery({
    queryKey: ["board-order", orderId],
    queryFn: ({ signal }) => E.getBoardOrder(orderId!, signal),
    enabled: !!orderId,
  });
  const o = q.data;
  return (
    <Drawer
      open={!!orderId}
      onOpenChange={(v) => !v && onClose()}
      title={o ? (o.design_name ?? o.design_class) : t("kanban.drawer.loadingTitle")}
      sub={
        o ? (
          <span className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs">{shortRef(o.order_id)}</span>
            <StatusPill state={o.state} />
          </span>
        ) : undefined
      }
    >
      {q.isPending ? (
        <DrawerSkeleton />
      ) : q.isError ? (
        q.error instanceof ApiError && q.error.kind === "not_found" ? (
          <ErrorState error={q.error} title={t("kanban.drawer.notFound")} />
        ) : (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} />
        )
      ) : o ? (
        <DrawerBody key={o.order_id} o={o} move={move} moving={moving} />
      ) : null}
    </Drawer>
  );
}

const StaffAdvance = lazy(() => import("../advance").then((m) => ({ default: m.StaffAdvance })));
const StaffMandates = lazy(() => import("../orderMandate/panels").then((m) => ({ default: m.StaffMandates })));

function DrawerSkeleton() {
  const { t } = useTranslation();
  return (
    <Loading label={t("kanban.drawer.loading")} className="space-y-6">
      <Skeleton shape="bar" />
      <Skeleton shape="block" className="h-24 w-full" />
      <div className="space-y-3">
        <Skeleton className="w-full" />
        <Skeleton className="w-4/5" />
        <Skeleton className="w-3/5" />
      </div>
    </Loading>
  );
}

function Section({ title, children, className }: { title: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={cn("mt-8 first:mt-0", className)}>
      <h3 className="font-display text-h3 font-semibold text-brand">{title}</h3>
      <div className="mt-3">{children}</div>
    </section>
  );
}

function DrawerBody({ o, move, moving }: { o: BoardOrder; move: Props["move"]; moving: boolean }) {
  const { t, i18n } = useTranslation();
  const names = useQuery({ queryKey: ["maker-names"], queryFn: ({ signal }) => fetchMakerNames(signal), staleTime: 300_000, retry: false });
  const nameOf = (id: string) => names.data?.[id] ?? t("kanban.drawer.makerId", { id });
  const lang = i18n.language;
  const reasons = attentionReasons(o, t);
  const sourcing = ["REQUESTED", "SOURCING", "QUOTED"].includes(o.state) ? o.gap_qty : 0;
  const withdrawn = (o.withdrawn ?? []) as { maker_id?: string; type?: string; work_started?: boolean }[];
  const stages = (o.stages_done ?? {}) as Record<string, Record<string, number>>;
  const events = o.events ?? [];

  return (
    <div>
      {reasons.length > 0 && (
        <div role="status" className="mb-6 flex items-start gap-3 rounded-md bg-warn-soft p-4 text-sm text-warn-ink">
          <AlertTriangle aria-hidden className="mt-0.5 size-5 shrink-0 text-warn" />
          <div>
            <p className="font-semibold">{t("kanban.attention")}</p>
            <ul className="mt-1 list-disc pl-4">
              {reasons.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {o.last_refusal && (
        <div className="mb-6">
          <p className="text-sm text-ink-muted">{t("kanban.drawer.lastRefusal")}</p>
          <blockquote className="mt-1 border-l-[3px] border-line-strong pl-3 text-body text-ink">{o.last_refusal}</blockquote>
        </div>
      )}

      <Section title={t("kanban.drawer.next")}>
        <Actions o={o} />
        <MoveTo o={o} move={move} moving={moving} />
      </Section>

      <Section title={t("kanban.drawer.pieces")}>
        <CapacityBar total={o.qty} firm={o.firm_qty} sourcing={sourcing} legend />
        <dl className="mt-4 grid grid-cols-2 gap-4 text-sm">
          <div>
            <dt className="text-ink-muted">{t("kanban.drawer.neededBy")}</dt>
            <dd className="mt-0.5">
              <time dateTime={o.deadline} className="tabular-nums text-data">
                {day(o.deadline, lang)}
              </time>
            </dd>
          </div>
          <div>
            <dt className="text-ink-muted">{t("kanban.drawer.buyerAccepted")}</dt>
            <dd className="mt-0.5 text-ink">{o.buyer_accepted ? t("kanban.yes") : t("kanban.no")}</dd>
          </div>
        </dl>
      </Section>

      <Section title={t("kanban.drawer.lines")}>
        {o.lines.length === 0 ? (
          <p className="text-sm text-ink-muted">{t("kanban.drawer.noLines")}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("kanban.drawer.lines")}</caption>
              <thead>
                <tr className="border-b border-line text-left text-xs text-ink-muted">
                  <th scope="col" className="py-2 pr-3 font-medium">
                    {t("kanban.drawer.maker")}
                  </th>
                  <th scope="col" className="py-2 pr-3 text-right font-medium">
                    {t("kanban.drawer.qty")}
                  </th>
                  <th scope="col" className="py-2 pr-3 font-medium">
                    {t("kanban.drawer.approved")}
                  </th>
                  <th scope="col" className="py-2 font-medium">
                    {t("kanban.drawer.qc")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {o.lines.map((l) => (
                  <tr key={l.mandate_id} className="border-b border-line last:border-0">
                    <td className="py-2 pr-3 text-ink">{nameOf(l.maker_id)}</td>
                    <td className="py-2 pr-3 text-right tabular-nums text-data">{num(l.qty, lang)}</td>
                    <td className={cn("py-2 pr-3", l.approved ? "text-live-ink" : "text-ink-muted")}>
                      {l.approved ? t("kanban.yes") : t("kanban.no")}
                    </td>
                    <td className="py-2 text-ink">
                      {(o.qc?.[l.maker_id] as string | undefined) ?? (
                        <span className="text-ink-muted">{t("kanban.drawer.notChecked")}</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Section>

      {Object.keys(stages).length > 0 && (
        <Section title={t("kanban.drawer.stages")}>
          <ul className="space-y-2 text-sm">
            {Object.entries(stages).map(([maker, done]) => (
              <li key={maker} className="flex flex-wrap gap-x-3 gap-y-1">
                <span className="w-36 leading-5 text-ink">{nameOf(maker)}</span>
                {Object.entries(done).map(([stage, n]) => (
                  <span key={stage} className="text-ink-muted">
                    {stage} <span className="tabular-nums text-data">{num(Number(n), lang)}</span>
                  </span>
                ))}
              </li>
            ))}
          </ul>
        </Section>
      )}

      {withdrawn.length > 0 && (
        <Section title={t("kanban.drawer.withdrawn")}>
          <ul className="space-y-1 text-sm">
            {withdrawn.map((w, i) => (
              <li key={`${w.maker_id}-${i}`} className="text-ink">
                <span>{nameOf(w.maker_id ?? "")}</span>{" "}
                <span className="text-ink-muted">
                  {w.work_started ? t("kanban.drawer.withdrawnStarted") : t("kanban.drawer.withdrawnBefore")}
                </span>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {["QUOTED", "APPROVED", "IN_PRODUCTION", "QUALITY_CHECK", "RE_PLANNING", "SETTLED"].includes(o.state) && o.buyer_accepted && (
        <Suspense fallback={null}>
          <StaffMandates orderId={o.order_id} canIssue />
        </Suspense>
      )}

      {["QUOTED", "APPROVED", "IN_PRODUCTION", "QUALITY_CHECK", "RE_PLANNING", "SETTLED", "LAPSED"].includes(o.state) && (
        <Suspense fallback={null}>
          <StaffAdvance orderId={o.order_id} />
        </Suspense>
      )}

      <Section title={t("kanban.drawer.events")}>
        <Timeline
          label={t("kanban.drawer.events")}
          items={events.map((e) => ({ at: e.at, text: humanEvent(e.type), event: e.type, actor: e.actor }))}
        />
      </Section>
    </div>
  );
}

/** "Move to…" mirrors the drag: only real transitions are enabled. */
function MoveTo({ o, move, moving }: { o: BoardOrder; move: Props["move"]; moving: boolean }) {
  const { t } = useTranslation();
  const current = columnOf(o.state);
  if (current === "lapsed") return null;
  const options = COLUMNS.filter((c) => c.id !== "lapsed").map((c) => {
    const tr = c.id === current ? null : transition(o, c.id, t);
    return { value: c.id, label: t(`kanban.columns.${c.id}`), disabled: c.id !== current && !tr?.ok };
  });
  return (
    <Select
      className="mt-6"
      label={t("kanban.drawer.moveTo")}
      helper={moving ? t("kanban.card.saving") : t("kanban.drawer.moveHelp")}
      value={current}
      options={options}
      onValueChange={(v) => {
        if (v !== current && !moving) void move(o, v as ColumnId);
      }}
    />
  );
}

function Actions({ o }: { o: BoardOrder }) {
  const { t } = useTranslation();
  switch (o.state) {
    case "REQUESTED":
    case "SOURCING":
      return <QuoteForm o={o} />;
    case "QUOTED":
      return (
        <Note icon={<ScrollText aria-hidden className="size-5" />}>
          {o.buyer_accepted ? t("kanban.drawer.waitingMakers") : t("kanban.drawer.waitingBuyer")}
        </Note>
      );
    case "APPROVED":
      return (
        <SimpleAction
          o={o}
          icon={<Hammer aria-hidden className="size-4" />}
          label={t("kanban.actions.startProduction")}
          pendingLabel={t("kanban.actions.starting")}
          run={(k) => E.startProduction(o.order_id, k)}
        />
      );
    case "RE_PLANNING":
      return (
        <SimpleAction
          o={o}
          icon={<RefreshCcw aria-hidden className="size-4" />}
          label={t("kanban.actions.replan")}
          pendingLabel={t("kanban.actions.replanning")}
          help={t("kanban.drawer.replanHelp")}
          run={(k) => E.replanOrder(o.order_id, k)}
        />
      );
    case "IN_PRODUCTION": {
      const waiting = makersWaiting(o);
      return (
        <SimpleAction
          o={o}
          icon={<ClipboardCheck aria-hidden className="size-4" />}
          label={t("kanban.actions.startQc")}
          pendingLabel={t("kanban.actions.starting")}
          disabledReason={waiting > 0 ? t("kanban.move.waiting", { count: waiting }) : null}
          run={(k) => E.startQc(o.order_id, k)}
        />
      );
    }
    case "QUALITY_CHECK":
      return <QualityPanel o={o} />;
    case "SETTLED":
      return <PassportPanel o={o} />;
    default:
      return <Note icon={<AlertTriangle aria-hidden className="size-5" />}>{t("kanban.drawer.lapsedNote")}</Note>;
  }
}

function Note({ icon, children }: { icon: ReactNode; children: ReactNode }) {
  return (
    <p className="flex items-start gap-3 rounded-md bg-surface-sunken p-4 text-sm text-ink">
      <span className="text-ink-muted">{icon}</span>
      <span>{children}</span>
    </p>
  );
}

function SimpleAction({
  icon,
  label,
  pendingLabel,
  run,
  help,
  disabledReason,
}: {
  o: BoardOrder;
  icon: ReactNode;
  label: string;
  pendingLabel: string;
  run: (key: string) => Promise<unknown>;
  help?: string;
  disabledReason?: string | null;
}) {
  const action = useAction<void, unknown>({ run: (_a, k) => run(k), invalidate: INVALIDATE });
  return (
    <div>
      {help && <p className="mb-3 text-sm text-ink-muted">{help}</p>}
      <Button
        icon={icon}
        pending={action.pending}
        pendingLabel={pendingLabel}
        disabledReason={disabledReason}
        onClick={() => void action.run()}
      >
        {label}
      </Button>
      {disabledReason && <p className="mt-2 text-sm text-ink-muted">{disabledReason}</p>}
      <ActionError error={action.error} />
    </div>
  );
}

function ActionError({ error }: { error: ApiError | null }) {
  if (!error || error.kind === "validation") return null;
  return (
    <p role="alert" className="mt-3 text-sm text-danger">
      {error.message}
      {error.traceId && <span className="ml-2 font-mono text-xs text-ink-muted">trace {error.traceId}</span>}
    </p>
  );
}

function QuoteForm({ o }: { o: BoardOrder }) {
  const { t, i18n } = useTranslation();
  const [rupeesText, setRupees] = useState("");
  const [localError, setLocalError] = useState<string | null>(null);
  const action = useAction<number, E_GuardResult>({ run: (paise, k) => E.quoteOrder(o.order_id, paise, k), invalidate: INVALIDATE });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const r = Number(rupeesText);
    if (!rupeesText.trim() || !Number.isFinite(r) || r <= 0) {
      setLocalError(t("kanban.quote.invalid"));
      return;
    }
    setLocalError(null);
    // The API takes the TOTAL order price in paise; the field is per piece, so multiply by the order quantity.
    void action.run(Math.round(r * 100) * o.qty);
  };
  const res = action.result;
  return (
    <div>
      <form onSubmit={submit} noValidate className="space-y-3">
        <Input
          label={t("kanban.quote.label")}
          helper={
            Number(rupeesText) > 0
              ? t("kanban.quote.total", {
                  qty: num(o.qty, i18n.language),
                  total: rupees(Math.round(Number(rupeesText) * 100) * o.qty, i18n.language),
                })
              : t("kanban.quote.helper")
          }
          inputMode="decimal"
          suffix="₹"
          value={rupeesText}
          onChange={(e) => setRupees(e.target.value)}
          error={localError ?? action.fieldErrors["price_paise"] ?? null}
          required
        />
        <Button
          type="submit"
          icon={<IndianRupee aria-hidden className="size-4" />}
          pending={action.pending}
          pendingLabel={t("kanban.quote.checking")}
        >
          {t("kanban.quote.submit")}
        </Button>
      </form>
      <ActionError error={action.error} />
      <div className="mt-4" aria-live="polite">
        {action.pending ? (
          <GuardResultCard view={{ status: "pending", label: t("kanban.quote.checking") }} />
        ) : res ? (
          res.ok ? (
            <GuardResultCard
              view={{
                status: "approved",
                body: (
                  <p className="text-sm text-ink">
                    {t("kanban.quote.approvedBody", { qty: num(o.qty, i18n.language), date: day(o.deadline, i18n.language) })}
                  </p>
                ),
              }}
            />
          ) : (
            <GuardResultCard view={{ status: "refused", decision: res.decision, reason: res.reason }} />
          )
        ) : null}
      </div>
    </div>
  );
}
type E_GuardResult = Awaited<ReturnType<typeof E.quoteOrder>>;

function QualityPanel({ o }: { o: BoardOrder }) {
  const { t } = useTranslation();
  const makers = [...new Set(o.lines.map((l) => l.maker_id))];
  const notPassed = makers.filter((m) => o.qc?.[m] !== "PASS").length;
  return (
    <div>
      <ul className="divide-y divide-line rounded-md border border-line">
        {makers.map((m) => (
          <QcRow key={m} orderId={o.order_id} makerId={m} current={(o.qc?.[m] as string | undefined) ?? null} />
        ))}
      </ul>
      <div className="mt-4">
        <SimpleAction
          o={o}
          icon={<Truck aria-hidden className="size-4" />}
          label={t("kanban.actions.settle")}
          pendingLabel={t("kanban.actions.settling")}
          disabledReason={notPassed > 0 ? t("kanban.move.notPassed", { count: notPassed }) : null}
          run={(k) => E.settleOrder(o.order_id, k)}
        />
      </div>
    </div>
  );
}

const RESULTS = ["PASS", "REWORK", "REPLACE"] as const;

function QcRow({ orderId, makerId, current }: { orderId: string; makerId: string; current: string | null }) {
  const { t } = useTranslation();
  const [confirmReplace, setConfirmReplace] = useState(false);
  const names = useQuery({ queryKey: ["maker-names"], queryFn: ({ signal }) => fetchMakerNames(signal), staleTime: 300_000, retry: false });
  const label = names.data?.[makerId] ?? t("kanban.drawer.makerId", { id: makerId });
  const action = useAction<(typeof RESULTS)[number], unknown>({
    run: (r, k) => E.recordQuality(orderId, makerId, r, "", k),
    invalidate: INVALIDATE,
    onSuccess: () => setConfirmReplace(false),
  });
  const [last, setLast] = useState<string | null>(null);
  return (
    <li className="p-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm text-ink">{label}</span>
        <span className={cn("text-xs", current === "PASS" ? "text-live-ink" : "text-ink-muted")}>
          {current ? t(`kanban.qc.${current}`, { defaultValue: current }) : t("kanban.drawer.notChecked")}
        </span>
      </div>
      <div role="group" aria-label={t("kanban.qc.group", { maker: label })} className="mt-2 flex flex-wrap gap-2">
        {RESULTS.map((r) => (
          <Button
            key={r}
            size="sm"
            variant={r === "REPLACE" && confirmReplace ? "danger" : "secondary"}
            pending={action.pending && last === r}
            pendingLabel={t("kanban.actions.saving")}
            aria-pressed={current === r}
            onClick={() => {
              if (r === "REPLACE" && !confirmReplace) {
                setConfirmReplace(true);
                return;
              }
              setLast(r);
              void action.run(r);
            }}
          >
            {r === "REPLACE" && confirmReplace ? t("kanban.qc.confirmReplace") : t(`kanban.qc.${r}`)}
          </Button>
        ))}
      </div>
      {confirmReplace && <p className="mt-2 text-xs text-ink-muted">{t("kanban.qc.replaceHelp")}</p>}
      <ActionError error={action.error} />
    </li>
  );
}

function PassportPanel({ o }: { o: BoardOrder }) {
  const { t } = useTranslation();
  const p = useQuery({
    queryKey: ["order-passport", o.order_id],
    queryFn: ({ signal }) => E.getOrderPassport(o.order_id, signal),
    retry: false,
  });
  const action = useAction<void, Record<string, unknown>>({
    run: (_a, k) => E.issuePassport(o.order_id, k),
    invalidate: [["order-passport", o.order_id], ...INVALIDATE],
  });
  if (p.isPending) return <Skeleton className="h-11 w-48" />;
  const pid = p.data?.passport_id ?? (action.result?.passport_id as string | undefined);
  if (pid) {
    return (
      <p className="flex flex-wrap items-center gap-3 text-sm text-ink">
        <BadgeCheck aria-hidden className="size-5 text-live-ink" />
        {t("kanban.passport.issued")}
        <Link
          to={`/passport/${pid}`}
          className="inline-flex items-center gap-1 font-semibold text-brand underline-offset-4 hover:underline"
        >
          {t("kanban.passport.view")} <ExternalLink aria-hidden className="size-4" />
        </Link>
      </p>
    );
  }
  const missing = p.error instanceof ApiError && p.error.kind === "not_found";
  if (p.isError && !missing) return <ErrorState error={p.error} onRetry={() => void p.refetch()} className="py-4" />;
  return (
    <div>
      <p className="mb-3 text-sm text-ink-muted">{t("kanban.passport.none")}</p>
      <Button
        icon={<ArrowRight aria-hidden className="size-4" />}
        pending={action.pending}
        pendingLabel={t("kanban.passport.issuing")}
        onClick={() => void action.run()}
      >
        {t("kanban.passport.issue")}
      </Button>
      <ActionError error={action.error} />
    </div>
  );
}
