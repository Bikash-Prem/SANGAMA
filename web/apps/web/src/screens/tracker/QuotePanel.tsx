import { useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { AlertCircle, ArrowRight, CalendarClock, CheckCircle2, Minimize2, Split } from "lucide-react";
import { acceptQuote, reviseOrder, type Revision } from "../../api/endpoints";
import { GuardResult, type BuyerOrder, type BuyerQuote } from "../../api/schemas";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { DateField } from "../../components/DateField";
import { GuardResultCard } from "../../components/GuardResultCard";
import { day, num, pct, rupees } from "../../lib/format";

const HISTORY_MIN = 3;

function Row({ label, children }: { label: ReactNode; children: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-line py-2 last:border-b-0">
      <dt className="text-sm text-ink-muted">{label}</dt>
      <dd className="text-right text-sm text-ink">{children}</dd>
    </div>
  );
}

/** Quote facts as returned by the API. On-time probability only with enough delivery history. */
function QuoteFacts({ quote, delivered = false }: { quote: BuyerQuote; delivered?: boolean }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const perPiece = quote.qty > 0 ? Math.round(quote.price_paise / quote.qty) : null;
  const enough = quote.history_deliveries >= HISTORY_MIN;
  return (
    <div>
      <p className="tabular-nums">
        <span className="text-h2 font-semibold text-data">{rupees(quote.price_paise, lang)}</span>
        <span className="ml-2 text-sm text-ink-muted">{t("tracker.quote.total")}</span>
      </p>
      {perPiece != null && (
        <p className="text-sm text-ink-muted tabular-nums">{t("tracker.quote.perPiece", { price: rupees(perPiece, lang) })}</p>
      )}
      <dl className="mt-3">
        <Row label={t("tracker.quote.qty")}>
          <span className="tabular-nums text-data">{t("tracker.quote.pieces", { n: num(quote.qty, lang) })}</span>
        </Row>
        {quote.maker_count != null && (
          <Row label={t("tracker.quote.makers")}>
            <span className="tabular-nums">{t("tracker.quote.makerCount", { count: quote.maker_count })}</span>
          </Row>
        )}
        {quote.expires_at && (
          <Row label={t("tracker.quote.validUntil")}>
            <span className="tabular-nums">{day(quote.expires_at, lang)}</span>
          </Row>
        )}
      </dl>
      {!delivered && (
        <div className="mt-3 rounded-md bg-surface-sunken p-3 text-sm">
          {enough && quote.p_on_time != null ? (
            <>
              <p className="flex items-baseline justify-between gap-3">
                <span className="text-ink">{t("tracker.quote.onTime")}</span>
                <span className="font-semibold tabular-nums text-data">{pct(quote.p_on_time)}</span>
              </p>
              {quote.p_on_time_note && (
                <p className="mt-1 text-sm text-ink-muted">
                  <span className="font-semibold uppercase tracking-wide text-warn-ink">{t("tracker.quote.assumed")}</span> ·{" "}
                  {quote.p_on_time_note.replace(/^assumed( model)?:\s*/i, "")}
                </p>
              )}
            </>
          ) : (
            <p className="text-ink-muted">{t("tracker.quote.noHistory", { count: quote.history_deliveries })}</p>
          )}
        </div>
      )}
    </div>
  );
}

function AcceptCard({ order, etag }: { order: BuyerOrder; etag: string | null }) {
  const { t } = useTranslation();
  const id = order.order_id;
  const accept = useAction<void, Record<string, unknown>>({
    run: (_a, key) => acceptQuote(id, etag, key),
    invalidate: [["order", id]],
  });
  return (
    <GuardResultCard
      view={{ status: "approved", title: t("tracker.quote.approved"), body: <QuoteFacts quote={order.quote!} /> }}
      actions={
        <div className="w-full">
          <Button className="w-full" onClick={() => void accept.run()} pending={accept.pending} pendingLabel={t("tracker.quote.accepting")}>
            {t("tracker.quote.accept")}
          </Button>
          <p className="mt-3 text-sm text-ink-muted">{t("tracker.quote.acceptHint")}</p>
          {accept.error && accept.error.kind !== "conflict" && (
            <p role="alert" className="mt-3 flex items-start gap-2 text-sm text-danger">
              <AlertCircle aria-hidden className="mt-0.5 size-4 shrink-0" />
              {accept.error.message}
            </p>
          )}
        </div>
      }
    />
  );
}

type RevResult = { kind: "guard"; g: GuardResult } | { kind: "order"; args: Revision; data: Record<string, unknown> };

/** Refusal happened: the honest options the API offered, each a real /revise call. */
function Options({ order, onResult }: { order: BuyerOrder; onResult: (r: RevResult) => void }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const id = order.order_id;
  const [dateOpen, setDateOpen] = useState(false);
  const [date, setDate] = useState("");
  const [dateErr, setDateErr] = useState<string | null>(null);
  const revise = useAction<Revision, Record<string, unknown>>({
    run: (body, key) => reviseOrder(id, body, key),
    invalidate: [
      ["order", id],
      ["order-makers", id],
    ],
    onSuccess: (data, args) => {
      const g = GuardResult.safeParse(data);
      onResult(g.success && "decision" in data ? { kind: "guard", g: g.data } : { kind: "order", args, data });
      setDateOpen(false);
    },
  });
  const firm = order.firm_qty;
  const rest = order.qty - firm;
  const refusal = [...order.timeline].reverse().find((e) => e.event === "QUOTE_REFUSED");
  const minDate = (() => {
    const d = new Date(`${order.deadline}T00:00:00`);
    d.setDate(d.getDate() + 1);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  })();

  const submitDate = (e: FormEvent) => {
    e.preventDefault();
    if (!date || date < minDate) {
      setDateErr(t("tracker.refused.dateRequired"));
      return;
    }
    setDateErr(null);
    void revise.run({ deadline: date });
  };

  const opts = order.options.filter((o) => ["split delivery", "later date", "smaller order"].includes(o));
  const busy = revise.pending;

  return (
    <div className="space-y-4">
      <Card className="p-0 sm:p-0">
        <div className="border-b border-line bg-warn-soft px-5 py-3">
          <h3 className="text-h3 font-semibold text-ink">{t("tracker.refused.title")}</h3>
        </div>
        <div className="p-5">
          {refusal && (
            <>
              <p className="text-sm text-ink-muted">{t("tracker.refused.guardSaid")}</p>
              <blockquote className="mt-1 border-l-[3px] border-line-strong pl-3 text-ink">{refusal.text}</blockquote>
            </>
          )}
          <h4 className="mt-5 text-sm font-semibold text-ink">{t("tracker.refused.options")}</h4>
          <ul className="mt-3 space-y-3">
            {opts.includes("split delivery") && (
              <li>
                <Button
                  variant="secondary"
                  className="w-full justify-start"
                  icon={<Split aria-hidden className="size-4" />}
                  pending={busy}
                  disabledReason={firm > 0 && firm < order.qty ? null : t("tracker.refused.splitBlocked")}
                  onClick={() => void revise.run({ split: true })}
                >
                  {t("tracker.refused.split")}
                </Button>
                <p className="mt-1 text-sm text-ink-muted tabular-nums">
                  {t("tracker.refused.splitBody", { firm: num(firm, lang), rest: num(rest, lang) })}
                </p>
              </li>
            )}
            {opts.includes("later date") && (
              <li>
                {!dateOpen ? (
                  <>
                    <Button
                      variant="secondary"
                      className="w-full justify-start"
                      icon={<CalendarClock aria-hidden className="size-4" />}
                      pending={busy}
                      onClick={() => setDateOpen(true)}
                    >
                      {t("tracker.refused.later")}
                    </Button>
                    <p className="mt-1 text-sm text-ink-muted">{t("tracker.refused.laterBody")}</p>
                  </>
                ) : (
                  <form onSubmit={submitDate} className="rounded-md border border-line p-3" aria-label={t("tracker.refused.later")}>
                    <DateField
                      label={t("tracker.refused.newDate")}
                      value={date}
                      onChange={setDate}
                      min={minDate}
                      helper={t("tracker.refused.newDateHelp", { date: day(order.deadline, lang) })}
                      error={dateErr ?? revise.fieldErrors["deadline"] ?? null}
                      required
                    />
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Button type="submit" variant="secondary" pending={busy} pendingLabel={t("tracker.refused.sending")}>
                        {t("tracker.refused.sendDate")}
                      </Button>
                      <Button variant="ghost" onClick={() => setDateOpen(false)}>
                        {t("tracker.refused.cancel")}
                      </Button>
                    </div>
                  </form>
                )}
              </li>
            )}
            {opts.includes("smaller order") && (
              <li>
                <Button
                  variant="secondary"
                  className="w-full justify-start"
                  icon={<Minimize2 aria-hidden className="size-4" />}
                  pending={busy}
                  disabledReason={firm > 0 ? null : t("tracker.refused.smallerBlocked")}
                  onClick={() => void revise.run({ qty: firm })}
                >
                  {t("tracker.refused.smaller")}
                </Button>
                <p className="mt-1 text-sm text-ink-muted tabular-nums">{t("tracker.refused.smallerBody", { firm: num(firm, lang) })}</p>
              </li>
            )}
          </ul>
        </div>
      </Card>
      {revise.error && revise.error.kind !== "conflict" && (
        <GuardResultCard view={{ status: "refused", decision: t("tracker.refused.notRevised"), reason: revise.error.message }} />
      )}
    </div>
  );
}

function RevisionResult({ res }: { res: RevResult }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  if (res.kind === "guard") {
    return res.g.ok ? (
      <GuardResultCard view={{ status: "approved", title: t("tracker.quote.approved"), body: res.g.reason }} />
    ) : (
      <GuardResultCard view={{ status: "refused", decision: res.g.decision, reason: res.g.reason }} />
    );
  }
  const { args, data } = res;
  const child = data.child as { order_id?: string; qty?: number } | undefined;
  let text: string;
  if (args.split) text = t("tracker.refused.doneSplit", { kept: num(Number(data.qty), lang), rest: num(Number(child?.qty ?? 0), lang) });
  else if (args.qty != null) text = t("tracker.refused.doneQty", { qty: num(Number(data.qty), lang) });
  else text = t("tracker.refused.doneDate", { date: day(String(data.deadline), lang) });
  return (
    <div role="status" className="rounded-lg border border-line bg-surface p-5 shadow-sm">
      <p className="flex items-start gap-2 text-ink">
        <CheckCircle2 aria-hidden className="mt-0.5 size-5 shrink-0 text-live-ink" />
        <span>{text}</span>
      </p>
      <p className="mt-2 text-sm text-ink-muted">{t("tracker.refused.doneNext")}</p>
      {child?.order_id && (
        <Link
          to={`/buyer/orders/${child.order_id}`}
          className="mt-3 inline-flex h-11 items-center gap-2 text-sm font-semibold text-brand underline-offset-4 hover:underline"
        >
          {t("tracker.refused.openChild")}
          <ArrowRight aria-hidden className="size-4" />
        </Link>
      )}
    </div>
  );
}

export function QuotePanel({ order, etag }: { order: BuyerOrder; etag: string | null }) {
  const [res, setRes] = useState<RevResult | null>(null);
  return (
    <div className="space-y-4">
      <QuoteBody order={order} etag={etag} onResult={setRes} />
      {res && <RevisionResult res={res} />}
    </div>
  );
}

function QuoteBody({ order, etag, onResult }: { order: BuyerOrder; etag: string | null; onResult: (r: RevResult) => void }) {
  const { t } = useTranslation();
  const q = order.quote;
  if (q) {
    if (!q.buyer_accepted && order.state === "QUOTED") return <AcceptCard order={order} etag={etag} />;
    if (q.buyer_accepted)
      return (
        <GuardResultCard
          view={{
            status: "approved",
            title: t("tracker.quote.accepted"),
            body: (
              <>
                <QuoteFacts quote={q} delivered={order.state === "SETTLED"} />
                {order.state === "QUOTED" && <p className="mt-3 text-sm text-ink-muted">{t("tracker.quote.acceptedBody")}</p>}
              </>
            ),
          }}
        />
      );
    return (
      <Card>
        <h3 className="text-h3 font-semibold text-ink">{t("tracker.quote.closed")}</h3>
        <p className="mt-1 mb-4 text-sm text-ink-muted">{t("tracker.quote.closedBody")}</p>
        <QuoteFacts quote={q} delivered={order.state === "SETTLED"} />
      </Card>
    );
  }
  if (order.state === "LAPSED") return null;
  if (order.options.length > 0) return <Options order={order} onResult={onResult} />;
  return (
    <div>
      <GuardResultCard view={{ status: "pending", label: t("tracker.quote.pending") }} />
      <p className="mt-3 text-sm text-ink-muted">{t("tracker.quote.pendingBody")}</p>
    </div>
  );
}
