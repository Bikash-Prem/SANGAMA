import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { z } from "zod";
import {
  AlertTriangle,
  ArrowUpRight,
  BookCheck,
  Camera,
  ChevronDown,
  Phone,
  PhoneCall,
  ShieldCheck,
  Smartphone,
  UserMinus,
} from "lucide-react";
import type { DemoStep, DemoStepResult } from "../../api/schemas";
import { Button } from "../../components/Button";
import { GuardResultCard } from "../../components/GuardResultCard";
import { CapacityBar } from "../../components/CapacityBar";
import { StatusPill } from "../../components/StatusPill";
import { SyntheticBadge } from "../../components/SyntheticBadge";
import { cn } from "../../lib/cn";
import { num, pct, rupees } from "../../lib/format";

// Local runtime shapes for each step's `result`, written from live payloads of /v1/dev/demo/step/*.
const Guard = z.object({ decision: z.string(), reason: z.string() }).passthrough();
const R = {
  request_300: z
    .object({ guard: Guard, buyer_sees: z.object({ status_text: z.string(), options: z.array(z.string()).default([]) }).passthrough() })
    .passthrough(),
  fifth_maker_signs: z.object({ turns: z.array(z.object({ caller: z.string(), ivr: z.string() }).passthrough()) }).passthrough(),
  quote: z
    .object({
      guard: Guard,
      quote: z
        .object({
          price_paise: z.number().nullable(),
          maker_count: z.number().nullable(),
          p_on_time: z.number().nullable(),
          p_on_time_note: z.string().nullable(),
          history_deliveries: z.number().nullable().optional(),
        })
        .passthrough(),
    })
    .passthrough(),
  buyer_accept: z.object({ state: z.string(), makers: z.array(z.string()) }).passthrough(),
  maker_approvals: z
    .object({ state: z.string(), approvals: z.array(z.object({ maker_id: z.string(), via: z.string(), text: z.string() }).passthrough()) })
    .passthrough(),
  withdrawal: z.object({ maker_id: z.string(), work_started: z.boolean(), state: z.string(), buyer_sees: z.string() }).passthrough(),
  replan: z
    .object({
      state: z.string(),
      proposed: z.array(z.object({ maker_id: z.string(), qty: z.number() }).passthrough()),
      lines: z.array(z.object({ maker_id: z.string(), qty: z.number() }).passthrough()),
    })
    .passthrough(),
  quality: z
    .object({
      lots_passed: z.number(),
      photo_checks: z.array(
        z.object({ check_id: z.string(), flags: z.array(z.unknown()), delta_e_2000: z.number().nullable() }).passthrough(),
      ),
    })
    .passthrough(),
  settle: z.object({ state: z.string(), makers_paid: z.number(), order_on_time: z.boolean().nullable().optional() }).passthrough(),
  passport: z
    .object({ passport_id: z.string(), url: z.string(), claims: z.array(z.object({ claim: z.string(), proof: z.string() }).passthrough()) })
    .passthrough(),
} satisfies Record<DemoStep, z.ZodTypeAny>;

const KANNADA = /[ಀ-೿]/;
const kn = (s: string) => (KANNADA.test(s) ? "kn" : undefined);

function Mono({ children }: { children: ReactNode }) {
  return <span className="rounded-sm bg-surface-sunken px-1.5 py-0.5 font-mono text-sm text-ink">{children}</span>;
}

function Row({ label, children }: { label: ReactNode; children: ReactNode }) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-line py-3 last:border-b-0">
      <dt className="text-sm text-ink-muted">{label}</dt>
      <dd className="text-right text-ink">{children}</dd>
    </div>
  );
}

/** Outer frame shared by every step result: number, title, badge, order id. */
export function StepFrame({
  n,
  title,
  orderId,
  children,
  tone = "plain",
}: {
  n: number;
  title: string;
  orderId?: string | null;
  children: ReactNode;
  tone?: "plain" | "warn" | "danger";
}) {
  const { t } = useTranslation();
  return (
    <article
      aria-labelledby={`demo-step-${n}`}
      className={cn(
        "scroll-mt-24 rounded-lg border bg-surface shadow-sm",
        tone === "warn" ? "border-warn" : tone === "danger" ? "border-danger" : "border-line",
      )}
    >
      <header className="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-line px-4 py-3 sm:px-6">
        <span
          aria-hidden
          className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-soft text-sm font-semibold tabular-nums text-brand"
        >
          {n}
        </span>
        <h3 id={`demo-step-${n}`} className="min-w-40 flex-1 text-h3 font-semibold text-ink">
          <span className="sr-only">{t("demo.stepN", { n })} </span>
          {title}
        </h3>
        <SyntheticBadge />
      </header>
      <div className="px-4 py-5 sm:px-6">{children}</div>
      {orderId && (
        <footer className="flex flex-wrap items-center gap-2 border-t border-line px-4 py-2.5 text-sm text-ink-muted sm:px-6">
          {t("demo.order")} <Mono>{orderId}</Mono>
        </footer>
      )}
    </article>
  );
}

function Unexpected({ raw }: { raw: unknown }) {
  const { t } = useTranslation();
  return (
    <div>
      <p className="text-sm text-warn-ink">{t("demo.unexpected")}</p>
      <pre className="mt-2 max-h-64 overflow-auto rounded-md bg-surface-sunken p-3 font-mono text-sm text-ink">
        {JSON.stringify(raw, null, 2)}
      </pre>
    </div>
  );
}

function GuardCard({
  guard,
  approvedBody,
  refusedBody,
}: {
  guard: z.infer<typeof Guard>;
  approvedBody?: ReactNode;
  refusedBody?: ReactNode;
}) {
  const { t } = useTranslation();
  return guard.decision === "APPROVED" ? (
    <GuardResultCard view={{ status: "approved", title: t("demo.quote.approved"), body: approvedBody }} className="shadow-none" />
  ) : (
    <GuardResultCard
      view={{ status: "refused", decision: guard.decision, reason: guard.reason, body: refusedBody }}
      className="shadow-none"
    />
  );
}

function Request300({ r }: { r: z.infer<(typeof R)["request_300"]> }) {
  const { t, i18n } = useTranslation();
  const m = /(\d+)\s+of\s+(\d+)/.exec(r.guard.reason);
  const firm = m ? Number(m[1]) : null;
  const total = m ? Number(m[2]) : null;
  return (
    <div className="space-y-5">
      <p className="text-ink-muted">{t("demo.request.lead")}</p>
      <GuardCard
        guard={r.guard}
        refusedBody={
          firm != null && total != null ? (
            <CapacityBar total={total} firm={firm} sourcing={Math.max(0, total - firm)} legend caption={false} />
          ) : undefined
        }
      />
      <div className="rounded-md bg-surface-sunken p-4">
        <p className="text-sm font-semibold text-ink">{t("demo.buyerSees")}</p>
        <p className="mt-1 text-ink first-letter:uppercase">{r.buyer_sees.status_text}</p>
        {r.buyer_sees.options.length > 0 && (
          <>
            <p className="mt-3 text-sm text-ink-muted">{t("demo.request.options")}</p>
            <ul className="mt-2 flex flex-wrap gap-2">
              {r.buyer_sees.options.map((o) => (
                <li key={o} className="rounded-full border border-line-strong bg-surface px-3 py-1 text-sm text-ink first-letter:uppercase">
                  {o}
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
      {firm != null && (
        <p className="sr-only">{t("demo.request.firmOf", { firm: num(firm, i18n.language), total: num(total, i18n.language) })}</p>
      )}
    </div>
  );
}

function IvrCall({ r }: { r: z.infer<(typeof R)["fifth_maker_signs"]> }) {
  const { t } = useTranslation();
  const [all, setAll] = useState(false);
  const FIRST = 4;
  const turns = all ? r.turns : r.turns.slice(0, FIRST);
  const listId = "demo-ivr-turns";
  return (
    <div>
      <p className="flex items-center gap-2 text-ink-muted">
        <PhoneCall aria-hidden className="size-4 text-brand" />
        {t("demo.ivr.lead", { count: r.turns.length })}
      </p>
      <ol id={listId} className="mt-4 space-y-3">
        {turns.map((turn, i) => (
          <li key={i} className="space-y-2">
            <div className="flex justify-end">
              <div className="max-w-[85%] rounded-lg rounded-br-sm bg-data-soft px-3 py-2">
                <p className="text-sm font-semibold text-data">{t("demo.ivr.maker")}</p>
                <p className="text-body text-ink" lang={kn(turn.caller)}>
                  {turn.caller}
                </p>
              </div>
            </div>
            <div className="flex">
              <div className="max-w-[85%] rounded-lg rounded-bl-sm border border-line bg-surface-sunken px-3 py-2">
                <p className="text-sm font-semibold text-brand">{t("demo.ivr.system")}</p>
                <p className="text-body text-ink" lang="kn">
                  {turn.ivr}
                </p>
              </div>
            </div>
          </li>
        ))}
      </ol>
      {r.turns.length > FIRST && (
        <button
          type="button"
          aria-expanded={all}
          aria-controls={listId}
          onClick={() => setAll((v) => !v)}
          className="mt-4 inline-flex min-h-11 items-center gap-2 rounded-md px-2 text-sm font-semibold text-brand hover:bg-brand-soft"
        >
          <ChevronDown aria-hidden className={cn("size-4 transition-transform duration-150", all && "rotate-180")} />
          {all ? t("demo.ivr.less") : t("demo.ivr.more", { count: r.turns.length })}
        </button>
      )}
      <p className="mt-3 text-sm text-ink-muted">{t("demo.ivr.note")}</p>
    </div>
  );
}

function Quote({ r }: { r: z.infer<(typeof R)["quote"]> }) {
  const { t, i18n } = useTranslation();
  const q = r.quote;
  const lowHistory = q.history_deliveries == null || q.history_deliveries < 3;
  return (
    <GuardCard
      guard={r.guard}
      approvedBody={
        <dl className="mt-1">
          <Row label={t("demo.quote.price")}>
            <span className="text-h2 font-semibold tabular-nums text-data">{rupees(q.price_paise, i18n.language)}</span>
          </Row>
          <Row label={t("demo.quote.makers")}>
            <span className="tabular-nums text-data">{num(q.maker_count, i18n.language)}</span>
          </Row>
          <Row label={t("demo.quote.onTime")}>
            {lowHistory || q.p_on_time == null ? (
              <span className="text-sm text-ink-muted">{t("demo.quote.noHistory")}</span>
            ) : (
              <span className="inline-flex items-center gap-2">
                <span className="rounded-full border border-dashed border-line-strong px-2 text-sm font-semibold text-ink-muted">
                  {t("demo.assumed")}
                </span>
                <span className="tabular-nums text-data">{pct(q.p_on_time)}</span>
              </span>
            )}
          </Row>
          {!lowHistory && q.p_on_time != null && q.p_on_time_note && <p className="pt-2 text-sm text-ink-muted">{q.p_on_time_note}</p>}
        </dl>
      }
    />
  );
}

function Via({ via }: { via: string }) {
  const { t } = useTranslation();
  const ivr = via === "ivr";
  const Icon = ivr ? Phone : Smartphone;
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-surface-sunken px-2 py-0.5 text-sm font-semibold text-ink">
      <Icon aria-hidden className="size-3.5" />
      {ivr ? t("demo.via.ivr") : via === "app" ? t("demo.via.app") : via}
    </span>
  );
}

function BuyerAccept({ r }: { r: z.infer<(typeof R)["buyer_accept"]> }) {
  const { t, i18n } = useTranslation();
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <p className="text-ink">{t("demo.accept.lead", { count: r.makers.length, n: num(r.makers.length, i18n.language) })}</p>
        <StatusPill state={r.state} />
      </div>
      <ul className="flex flex-wrap gap-2" aria-label={t("demo.accept.makersLabel")}>
        {r.makers.map((m) => (
          <li key={m}>
            <Mono>{m}</Mono>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Approvals({ r }: { r: z.infer<(typeof R)["maker_approvals"]> }) {
  const { t } = useTranslation();
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <p className="text-ink">{t("demo.approvals.lead", { count: r.approvals.length })}</p>
        <StatusPill state={r.state} />
      </div>
      <ul className="divide-y divide-line rounded-md border border-line">
        {r.approvals.map((a) => (
          <li key={a.maker_id} className="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3">
            <ShieldCheck aria-hidden className="size-4 text-live-ink" />
            <Mono>{a.maker_id}</Mono>
            <Via via={a.via} />
            <span className="min-w-0 basis-full text-sm text-ink-muted sm:ml-auto sm:basis-auto" lang={kn(a.text)}>
              {a.text}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Withdrawal({ r }: { r: z.infer<(typeof R)["withdrawal"]> }) {
  const { t } = useTranslation();
  return (
    <div className="space-y-4">
      <div className="flex items-start gap-3 rounded-md bg-warn-soft p-4">
        <UserMinus aria-hidden className="mt-0.5 size-5 shrink-0 text-warn" />
        <div className="min-w-0">
          <p className="font-semibold text-ink">
            {t("demo.withdrawal.lead")} <Mono>{r.maker_id}</Mono>
          </p>
          <p className="mt-1 text-sm text-warn-ink">{r.work_started ? t("demo.withdrawal.started") : t("demo.withdrawal.notStarted")}</p>
        </div>
      </div>
      <dl>
        <Row label={t("demo.state")}>
          <StatusPill state={r.state} />
        </Row>
        <Row label={t("demo.buyerSees")}>
          <span className="first-letter:uppercase">{r.buyer_sees}</span>
        </Row>
      </dl>
    </div>
  );
}

function Replan({ r }: { r: z.infer<(typeof R)["replan"]> }) {
  const { t, i18n } = useTranslation();
  const added = new Set(r.proposed.map((p) => p.maker_id));
  const total = r.lines.reduce((a, l) => a + l.qty, 0);
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <p className="text-ink">{t("demo.replan.lead", { count: r.proposed.length })}</p>
        <StatusPill state={r.state} />
      </div>
      <table className="w-full text-left text-sm">
        <caption className="sr-only">{t("demo.replan.caption")}</caption>
        <thead>
          <tr className="border-b border-line-strong text-ink-muted">
            <th scope="col" className="py-2 font-semibold">
              {t("demo.replan.maker")}
            </th>
            <th scope="col" className="py-2 text-right font-semibold">
              {t("demo.replan.qty")}
            </th>
          </tr>
        </thead>
        <tbody>
          {r.lines.map((l) => (
            <tr key={l.maker_id} className="border-b border-line">
              <td className="py-2.5">
                <span className="inline-flex items-center gap-2">
                  <Mono>{l.maker_id}</Mono>
                  {added.has(l.maker_id) && (
                    <span className="rounded-full bg-brand-soft px-2 text-sm font-semibold text-brand">{t("demo.replan.new")}</span>
                  )}
                </span>
              </td>
              <td className="py-2.5 text-right tabular-nums text-data">{num(l.qty, i18n.language)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row" className="pt-3 font-semibold text-ink">
              {t("demo.replan.total")}
            </th>
            <td className="pt-3 text-right font-semibold tabular-nums text-data">{num(total, i18n.language)}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}

function Quality({ r }: { r: z.infer<(typeof R)["quality"]> }) {
  const { t, i18n } = useTranslation();
  return (
    <div className="space-y-4">
      <dl>
        <Row label={t("demo.quality.lots")}>
          <span className="tabular-nums text-data">{num(r.lots_passed, i18n.language)}</span>
        </Row>
      </dl>
      {r.photo_checks.map((c) => (
        <div key={c.check_id} className="rounded-md border border-line p-4">
          <div className="flex flex-wrap items-center gap-2 text-sm text-ink-muted">
            <Camera aria-hidden className="size-4 text-brand" />
            {t("demo.quality.check")} <Mono>{c.check_id}</Mono>
          </div>
          <p className="mt-3 flex items-baseline gap-2">
            <span className="text-sm text-ink-muted">ΔE2000</span>
            <span className="text-h2 font-semibold tabular-nums text-data">{c.delta_e_2000 == null ? "—" : c.delta_e_2000.toFixed(2)}</span>
          </p>
          <p className="mt-2 text-sm text-ink-muted">{t("demo.quality.explain")}</p>
          <p className="mt-2 text-sm text-ink">
            {c.flags.length === 0 ? t("demo.quality.noFlags") : t("demo.quality.flags", { list: c.flags.map(String).join(", ") })}
          </p>
        </div>
      ))}
    </div>
  );
}

function Settle({ r, payments }: { r: z.infer<(typeof R)["settle"]>; payments?: string }) {
  const { t, i18n } = useTranslation();
  return (
    <div className="space-y-2">
      <dl>
        <Row label={t("demo.settle.paid")}>
          <span className="text-h2 font-semibold tabular-nums text-data">{num(r.makers_paid, i18n.language)}</span>
        </Row>
        {r.order_on_time != null && <Row label={t("demo.settle.onTime")}>{r.order_on_time ? t("demo.yes") : t("demo.no")}</Row>}
        <Row label={t("demo.state")}>
          <StatusPill state={r.state} />
        </Row>
      </dl>
      {payments === "sandbox" && <p className="text-sm text-ink-muted">{t("demo.settle.sandbox")}</p>}
    </div>
  );
}

const PROOF_ICON: Record<string, typeof BookCheck> = { "ledger-recorded": BookCheck, "photo-checked": Camera };

function Passport({ r }: { r: z.infer<(typeof R)["passport"]> }) {
  const { t } = useTranslation();
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to={`/passport/${encodeURIComponent(r.passport_id)}`}
          className="inline-flex h-11 items-center gap-2 rounded-md border border-line-strong bg-surface px-4 font-semibold text-brand hover:bg-brand-soft"
        >
          {t("demo.passport.open")}
          <ArrowUpRight aria-hidden className="size-4" />
        </Link>
        <Mono>{r.passport_id}</Mono>
      </div>
      <ul className="space-y-2">
        {r.claims.map((c) => {
          const Icon = PROOF_ICON[c.proof] ?? BookCheck;
          return (
            <li key={c.claim} className="flex flex-wrap items-center justify-between gap-2 border-b border-line py-2.5 last:border-b-0">
              <span className="text-ink">{c.claim}</span>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-data-soft px-2 py-0.5 text-sm font-semibold text-data">
                <Icon aria-hidden className="size-3.5" />
                {t(`demo.proof.${c.proof}`, { defaultValue: c.proof })}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/** The designed body for one completed step. Falls back to raw JSON when the shape changes. */
export function StepBody({ step, result, payments }: { step: DemoStep; result: DemoStepResult; payments?: string }) {
  const parsed = R[step].safeParse(result.result);
  if (!parsed.success) return <Unexpected raw={result.result} />;
  const d = parsed.data as never;
  switch (step) {
    case "request_300":
      return <Request300 r={d} />;
    case "fifth_maker_signs":
      return <IvrCall r={d} />;
    case "quote":
      return <Quote r={d} />;
    case "buyer_accept":
      return <BuyerAccept r={d} />;
    case "maker_approvals":
      return <Approvals r={d} />;
    case "withdrawal":
      return <Withdrawal r={d} />;
    case "replan":
      return <Replan r={d} />;
    case "quality":
      return <Quality r={d} />;
    case "settle":
      return <Settle r={d} payments={payments} />;
    case "passport":
      return <Passport r={d} />;
  }
}

/** A step the server refused (409 demo_step_failed) or that hit a 5xx / network error. */
export function StepFailure({
  error,
  onRetry,
  retrying,
}: {
  error: { message: string; traceId: string | null; problem: { code?: string } | null; status: number };
  onRetry: () => void;
  retrying: boolean;
}) {
  const { t } = useTranslation();
  const refused = error.problem?.code === "demo_step_failed";
  return (
    <div role="alert">
      <div className="flex items-start gap-3">
        <AlertTriangle aria-hidden className="mt-0.5 size-5 shrink-0 text-danger" />
        <div className="min-w-0">
          <p className="font-semibold text-ink">{refused ? t("demo.fail.refused") : t("demo.fail.error")}</p>
          <p className="mt-1 text-ink">{error.message}</p>
          <p className="mt-1 text-sm text-ink-muted">{refused ? t("demo.fail.refusedHint") : t("demo.fail.errorHint")}</p>
          {error.traceId && <p className="mt-2 font-mono text-sm text-ink-muted">trace {error.traceId}</p>}
        </div>
      </div>
      <Button variant="secondary" className="mt-4" onClick={onRetry} pending={retrying}>
        {t("common.retry")}
      </Button>
    </div>
  );
}
