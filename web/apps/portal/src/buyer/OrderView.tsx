import {
  Button,
  Card,
  CardHeader,
  CapacityBand,
  ErrorState,
  Icon,
  LifecycleStepper,
  Loading,
  Meter,
  OnTimeChance,
  PageHeader,
  StatusPill,
  Timeline,
  api,
  day,
  getWithEtag,
  rupees,
  stream,
  useI18n,
  useToast,
} from "@sangama/ds";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { messageOf, traceOf, useAsync } from "../hooks";
import { bandSummary, daysLeft, shortRef } from "./Orders";

type Msg = { from: "you" | "sangama"; text: string };

export function OrderView() {
  const { id = "" } = useParams();
  const { t, lang } = useI18n();
  const toast = useToast();
  const s = useAsync(() => getWithEtag(`/v1/orders/${id}`), [id]);
  const [live, setLive] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<unknown>(null);
  const [ask, setAsk] = useState("");
  const [chat, setChat] = useState<Msg[]>([]);
  const chatEnd = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const stop = stream(`/v1/stream/orders/${id}`, () => {
      setLive(true);
      s.reload();
    });
    return stop;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);
  useEffect(() => {
    chatEnd.current?.scrollIntoView({ block: "nearest" }); // newer browsers return a Promise here: never return it
  }, [chat]);

  const act = async (name: string, done: string, fn: () => Promise<unknown>) => {
    setBusy(name);
    setErr(null);
    try {
      await fn();
      toast(done);
      s.reload();
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(null);
    }
  };

  if (s.loading && !s.data) return <Loading label={t("loading")} lines={6} />;
  if (s.error)
    return (
      <ErrorState
        title={t("error.load")}
        detail={messageOf(s.error)}
        traceId={traceOf(s.error)}
        onRetry={s.reload}
        retryLabel={t("error.retry")}
      />
    );
  const o = s.data!.data;
  const q = o.quote;
  const segments = o.firm_qty
    ? Array.from({ length: q?.maker_count || 1 }, (_, i) => ({ label: `Maker ${i + 1}`, qty: o.firm_qty / (q?.maker_count || 1) }))
    : [];

  const sendAsk = () =>
    act("ask", "The assistant replied", async () => {
      const text = ask.trim();
      setChat((c) => [...c, { from: "you", text }]);
      setAsk("");
      const r = await api("POST", `/v1/agent/orders/${id}/dialogue`, { body: { message: text, language: lang } });
      setChat((c) => [...c, { from: "sangama", text: r.reply.text }]);
    });

  return (
    <>
      <PageHeader
        eyebrow={
          <Link to="/buyer" className="inline-flex items-center gap-1 no-underline">
            <Icon name="back" size={16} />
            {t("orders.title")}
          </Link>
        }
        title={`${o.qty} × ${o.design_name}`}
        subtitle={
          <span className="inline-flex flex-wrap items-center gap-x-3 gap-y-1">
            Ref {shortRef(o.order_id)}
            <span aria-hidden="true">|</span>needed by {day(o.deadline, lang)} ({o.state === "SETTLED" ? "delivered" : daysLeft(o.deadline)}
            )
          </span>
        }
        actions={
          <div className="flex items-center gap-3">
            <StatusPill state={o.state}>{o.status_text}</StatusPill>
            {live ? <span className="text-sm text-navy-soft">{t("order.live")}</span> : null}
          </div>
        }
      />

      <Card className="mb-6 px-5 py-5">
        <LifecycleStepper state={o.state} />
      </Card>

      <div className="grid items-start gap-6 lg:grid-cols-[1fr_24rem]">
        <div className="flex min-w-0 flex-col gap-6">
          <Card>
            <CardHeader title="Signed capacity" subtitle="Each band is one maker's signed share. Hatched pieces are not signed yet." />
            <div className="px-5 py-6">
              <CapacityBand size="hero" total={o.qty} summary={bandSummary(t, o)} segments={segments} />
            </div>
            {o.options?.length ? (
              <div className="border-t border-line px-5 py-4">
                <p className="m-0 mb-3 font-semibold">{t("order.options")}</p>
                <div className="flex flex-wrap gap-3">
                  <Button
                    variant="secondary"
                    busy={busy === "split"}
                    onClick={() =>
                      act("split", "Split into a firm order and a follow-up", () =>
                        api("POST", `/v1/orders/${id}/revise`, { body: { split: true } }),
                      )
                    }
                  >
                    {t("order.split")}
                  </Button>
                  <Button
                    variant="secondary"
                    busy={busy === "later"}
                    onClick={() =>
                      act("later", "Date moved two weeks later", () => {
                        const d = new Date(o.deadline);
                        d.setDate(d.getDate() + 14);
                        return api("POST", `/v1/orders/${id}/revise`, { body: { deadline: d.toISOString().slice(0, 10) } });
                      })
                    }
                  >
                    {t("order.later")}
                  </Button>
                  <Button
                    variant="secondary"
                    busy={busy === "smaller"}
                    disabled={!o.firm_qty}
                    onClick={() =>
                      act("smaller", "Order reduced to the firm pieces", () =>
                        api("POST", `/v1/orders/${id}/revise`, { body: { qty: o.firm_qty } }),
                      )
                    }
                  >
                    {t("order.smaller")}
                  </Button>
                </div>
              </div>
            ) : null}
          </Card>

          {o.progress && ["IN_PRODUCTION", "QUALITY_CHECK", "SETTLED", "RE_PLANNING"].includes(o.state) ? (
            <Card>
              <CardHeader title="Production" subtitle="Reported by the makers, stage by stage." />
              <div className="flex flex-col gap-4 px-5 py-5">
                {o.progress.stages.map((st: any) => (
                  <Meter key={st.stage} label={st.stage} value={st.done} of={st.of} />
                ))}
              </div>
            </Card>
          ) : null}

          <Card>
            <CardHeader title="Activity" />
            <div className="px-5 py-5">
              {o.timeline?.length ? <Timeline items={o.timeline} lang={lang} /> : <p className="m-0 text-navy-soft">No activity yet.</p>}
            </div>
          </Card>
        </div>

        <aside className="flex flex-col gap-6 lg:sticky lg:top-6">
          {q ? (
            <Card aria-labelledby="quote-h">
              <header className="border-b border-line px-5 py-4">
                <h2 id="quote-h" className="m-0 font-display text-lg font-bold">
                  {t("order.quote")}
                </h2>
              </header>
              <div className="flex flex-col gap-4 px-5 py-5">
                <div>
                  <p className="m-0 font-display text-4xl font-bold tabular-nums">{rupees(q.price_paise, { lang })}</p>
                  <p className="m-0 text-navy-soft">
                    {rupees(Math.round(q.price_paise / q.qty), { lang, decimals: true })} per piece, {q.qty} pieces
                  </p>
                </div>
                <p className="m-0 flex items-center gap-2">
                  <Icon name="makers" size={18} />
                  {t("order.makers", { n: q.maker_count })}
                </p>
                {q.history_deliveries >= 3 * q.maker_count ? (
                  <OnTimeChance p={q.p_on_time} words={(p) => t("order.ontime", { p })} assumed={t("order.assumed")} />
                ) : (
                  <div className="rounded-[var(--radius-control)] bg-cream p-3 text-sm">
                    <p className="m-0 flex items-center gap-2 font-semibold">
                      <Icon name="clock" size={16} />
                      On-time estimate not shown yet
                    </p>
                    <p className="m-0 mt-1 text-navy-soft">
                      These makers have {q.history_deliveries} past {q.history_deliveries === 1 ? "delivery" : "deliveries"} on SANGAMA, too
                      few for an honest estimate. It appears after a few completed orders.
                    </p>
                  </div>
                )}
                {o.labels?.length ? (
                  <p className="m-0 flex flex-wrap gap-2">
                    {o.labels.map((l: any) => (
                      <span key={l.label} className="rounded-full bg-cream-deep px-2.5 py-0.5 text-sm font-semibold">
                        {l.label}: credential verified
                      </span>
                    ))}
                  </p>
                ) : null}
                {o.state === "QUOTED" && !q.buyer_accepted ? (
                  <Button
                    busy={busy === "accept"}
                    onClick={() =>
                      act("accept", "Quote accepted", () => api("POST", `/v1/orders/${id}/accept`, { ifMatch: s.data!.etag ?? undefined }))
                    }
                  >
                    {t("order.accept")}
                  </Button>
                ) : null}
                {q.buyer_accepted && o.state === "QUOTED" ? (
                  <p className="m-0 rounded-[var(--radius-control)] bg-cream-deep px-3 py-2 font-semibold">{t("order.accepted")}</p>
                ) : null}
                {q.expires_at && o.state === "QUOTED" ? (
                  <p className="m-0 flex items-center gap-2 text-sm text-navy-soft">
                    <Icon name="clock" size={16} />
                    Held until {day(q.expires_at, lang)}
                  </p>
                ) : null}
              </div>
            </Card>
          ) : (
            <Card className="px-5 py-5">
              <h2 className="m-0 font-display text-lg font-bold">Quote</h2>
              <p className="m-0 mt-2 text-navy-soft">
                Your coordinator prepares a quote once enough makers have signed. Nothing is promised before every piece is covered.
              </p>
            </Card>
          )}

          {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}

          <Card aria-labelledby="ask-h">
            <header className="border-b border-line px-5 py-4">
              <h2 id="ask-h" className="m-0 flex items-center gap-2 font-display text-lg font-bold">
                <Icon name="chat" />
                {t("order.ask")}
              </h2>
              <p className="m-0 mt-0.5 text-sm text-navy-soft">{t("order.ask.note")}</p>
            </header>
            <div className="flex max-h-80 flex-col gap-3 overflow-y-auto px-5 py-4" aria-live="polite">
              {chat.length === 0 ? <p className="m-0 text-sm text-navy-soft">Ask about price, dates or what can be made.</p> : null}
              {chat.map((m, i) => (
                <p
                  key={i}
                  data-from={m.from}
                  className={`m-0 max-w-[90%] rounded-[var(--radius-control)] px-3 py-2 ${m.from === "you" ? "self-end bg-navy text-cream" : "self-start bg-cream-deep"}`}
                >
                  {m.text}
                </p>
              ))}
              <div ref={chatEnd} />
            </div>
            <form
              className="flex gap-2 border-t border-line p-3"
              onSubmit={(e) => {
                e.preventDefault();
                if (ask.trim()) sendAsk();
              }}
            >
              <label htmlFor="ask" className="sr-only">
                {t("order.ask")}
              </label>
              <input
                id="ask"
                value={ask}
                onChange={(e) => setAsk(e.target.value)}
                maxLength={4000}
                placeholder={t("order.ask.placeholder")}
                className="min-h-11 min-w-0 flex-1 rounded-[var(--radius-control)] border-2 border-navy/25 bg-white px-3"
              />
              <Button
                type="submit"
                busy={busy === "ask"}
                disabled={!ask.trim()}
                aria-label={t("order.ask.send")}
                icon={<Icon name="send" />}
              >
                {t("order.ask.send")}
              </Button>
            </form>
          </Card>
        </aside>
      </div>
    </>
  );
}
