import {
  Button,
  CapacityBand,
  ErrorState,
  Loading,
  OnTimeChance,
  StatusPill,
  api,
  day,
  getWithEtag,
  rupees,
  stream,
  useI18n,
} from "@sangama/ds";
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { messageOf, traceOf, useAsync } from "../hooks";
import { bandSummary } from "./Orders";

export function OrderView() {
  const { id = "" } = useParams();
  const { t, lang } = useI18n();
  const s = useAsync(() => getWithEtag(`/v1/orders/${id}`), [id]);
  const [live, setLive] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<unknown>(null);
  const [ask, setAsk] = useState("");
  const [reply, setReply] = useState<string | null>(null);

  // Live updates: any event for this order triggers a re-fetch of the buyer view (the stream carries no data).
  useEffect(() => {
    const stop = stream(`/v1/stream/orders/${id}`, () => {
      setLive(true);
      s.reload();
    });
    return stop;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const act = async (name: string, fn: () => Promise<unknown>) => {
    setBusy(name);
    setErr(null);
    try {
      await fn();
      s.reload();
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(null);
    }
  };

  if (s.loading && !s.data) return <Loading label={t("loading")} />;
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

  return (
    <article className="flex flex-col gap-8">
      <header className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <StatusPill state={o.state}>{o.status_text}</StatusPill>
          {live ? (
            <span className="text-sm text-navy-soft" aria-live="polite">
              {t("order.live")}
            </span>
          ) : null}
        </div>
        <h1>
          {o.qty} × {o.design_class}
        </h1>
        <p className="m-0 text-lg">{day(o.deadline, lang)}</p>
      </header>

      <CapacityBand
        size="hero"
        total={o.qty}
        summary={bandSummary(t, o)}
        segments={
          o.firm_qty
            ? Array.from({ length: q?.maker_count || 1 }, (_, i) => ({ label: `Maker ${i + 1}`, qty: o.firm_qty / (q?.maker_count || 1) }))
            : []
        }
      />

      {o.options?.length ? (
        <section className="flex flex-col gap-3">
          <h2>{t("order.options")}</h2>
          <div className="flex flex-wrap gap-3">
            <Button
              variant="secondary"
              busy={busy === "split"}
              onClick={() => act("split", () => api("POST", `/v1/orders/${id}/revise`, { body: { split: true } }))}
            >
              {t("order.split")}
            </Button>
            <Button
              variant="secondary"
              busy={busy === "later"}
              onClick={() =>
                act("later", () => {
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
              onClick={() => act("smaller", () => api("POST", `/v1/orders/${id}/revise`, { body: { qty: o.firm_qty } }))}
            >
              {t("order.smaller")}
            </Button>
          </div>
        </section>
      ) : null}

      {q ? (
        <section className="flex flex-col gap-4 border-l-4 border-rust pl-5" aria-labelledby="quote-h">
          <h2 id="quote-h">{t("order.quote")}</h2>
          <p className="m-0 font-display text-3xl font-bold">{t("order.price", { price: rupees(q.price_paise, { lang }), qty: q.qty })}</p>
          <p className="m-0">{t("order.makers", { n: q.maker_count })}</p>
          <OnTimeChance p={q.p_on_time} words={(p) => t("order.ontime", { p })} assumed={t("order.assumed")} />
          {o.state === "QUOTED" && !q.buyer_accepted ? (
            <div>
              <Button
                busy={busy === "accept"}
                onClick={() => act("accept", () => api("POST", `/v1/orders/${id}/accept`, { ifMatch: s.data!.etag ?? undefined }))}
              >
                {t("order.accept")}
              </Button>
            </div>
          ) : null}
          {q.buyer_accepted && o.state === "QUOTED" ? <p className="m-0 font-semibold">{t("order.accepted")}</p> : null}
        </section>
      ) : null}

      {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}

      <section className="flex max-w-2xl flex-col gap-3" aria-labelledby="ask-h">
        <h2 id="ask-h">{t("order.ask")}</h2>
        <label htmlFor="ask" className="sr-only">
          {t("order.ask")}
        </label>
        <textarea
          id="ask"
          rows={3}
          value={ask}
          onChange={(e) => setAsk(e.target.value)}
          placeholder={t("order.ask.placeholder")}
          className="rounded-[var(--radius-control)] border-2 border-navy/40 bg-white p-3 text-lg"
          maxLength={4000}
        />
        <div>
          <Button
            busy={busy === "ask"}
            disabled={!ask.trim()}
            onClick={() =>
              act("ask", async () => {
                const r = await api("POST", `/v1/agent/orders/${id}/dialogue`, { body: { message: ask, language: lang } });
                setReply(r.reply.text);
              })
            }
          >
            {t("order.ask.send")}
          </Button>
        </div>
        <p className="m-0 text-sm text-navy-soft">{t("order.ask.note")}</p>
        {reply ? (
          <p className="m-0 rounded-[var(--radius-panel)] bg-white p-4 text-lg ring-2 ring-navy/20" aria-live="polite">
            {reply}
          </p>
        ) : null}
      </section>
    </article>
  );
}
