import { Button, CapacityBand, ErrorState, Field, Loading, StatusPill, api, useI18n } from "@sangama/ds";
import { useState } from "react";
import { useParams } from "react-router-dom";
import { messageOf, traceOf, useAsync } from "../hooks";

export function OrderDesk() {
  const { id = "" } = useParams();
  const { t } = useI18n();
  const s = useAsync(() => api("GET", `/v1/board/${id}`), [id]);
  const [price, setPrice] = useState("");
  const [result, setResult] = useState<string | null>(null);
  const [passport, setPassport] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<unknown>(null);
  const gap = s.data && s.data.gap_qty > 0;
  const suggestions = useAsync(() => (gap ? api("GET", `/v1/agent/orders/${id}/discovery`) : Promise.resolve(null)), [id, gap]);

  const act = async (name: string, fn: () => Promise<any>) => {
    setBusy(name);
    setErr(null);
    try {
      const r = await fn();
      s.reload();
      return r;
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(null);
    }
  };

  if (s.loading && !s.data) return <Loading label={t("loading")} />;
  if (s.error) return <ErrorState title={t("error.load")} detail={messageOf(s.error)} onRetry={s.reload} />;
  const o = s.data;
  return (
    <article className="flex flex-col gap-8">
      <header className="flex flex-col gap-2">
        <StatusPill state={o.state}>{o.state.replace("_", " ").toLowerCase()}</StatusPill>
        <h1>
          {o.qty} × {o.design_class}
        </h1>
        <p className="m-0">
          Due {o.deadline}
          {o.last_refusal ? `. Guard: ${o.last_refusal}` : ""}
        </p>
      </header>
      <CapacityBand
        size="hero"
        total={o.qty}
        summary={o.gap_qty > 0 ? t("desk.gap", { gap: o.gap_qty }) : `All ${o.qty} pieces planned`}
        segments={o.lines.map((l: any) => ({ label: l.maker_id, qty: l.qty, confirmed: l.approved }))}
      />

      <section className="overflow-x-auto">
        <table className="w-full min-w-[32rem] border-collapse text-left">
          <caption className="sr-only">Makers on this order</caption>
          <thead>
            <tr className="border-b-2 border-navy">
              <th className="py-2">Maker</th>
              <th>Pieces</th>
              <th>Approved</th>
              <th>Stages done</th>
            </tr>
          </thead>
          <tbody>
            {o.lines.map((l: any) => (
              <tr key={l.mandate_id} className="border-b border-line">
                <td className="py-2">{l.maker_id}</td>
                <td>{l.qty}</td>
                <td>{l.approved ? "yes" : "waiting"}</td>
                <td>
                  {Object.entries(o.stages_done[l.maker_id] ?? {})
                    .map(([k, v]) => `${k} ${v}`)
                    .join(", ") || "none yet"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {gap && suggestions.data ? (
        <section className="flex flex-col gap-2">
          <h2>{t("desk.suggest")}</h2>
          <p className="m-0 text-sm text-navy-soft">{suggestions.data.note}</p>
          <ul className="m-0 flex list-none flex-col gap-1 p-0">
            {suggestions.data.suggestions.map((m: any) => (
              <li key={m.maker_id}>
                {m.maker_id}: {m.action}
                {m.spare_signed_qty ? `, ${m.spare_signed_qty} spare signed` : ""}, reliability {m.reliability} ({m.history_n} deliveries)
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      <section className="flex flex-col gap-3" aria-labelledby="actions-h">
        <h2 id="actions-h">Actions</h2>
        {o.state === "SOURCING" ? (
          <div className="flex max-w-md flex-col gap-3">
            <Field
              label={t("desk.quote.label")}
              inputMode="numeric"
              value={price}
              onChange={(e) => setPrice(e.target.value.replace(/\D/g, ""))}
              hint="The guard checks every signed floor and the fee. It never shows floors to you."
            />
            <Button
              busy={busy === "quote"}
              disabled={!price}
              onClick={() =>
                act("quote", async () => {
                  const r = await api("POST", `/v1/orders/${id}/quote`, { body: { price_paise: Number(price) * 100 } });
                  setResult(r.ok ? "Approved by the guard. The buyer can now see the quote." : `Refused: ${r.reason}`);
                })
              }
            >
              {t("desk.quote.send")}
            </Button>
            {result ? (
              <p role="status" className="m-0 font-semibold">
                {result}
              </p>
            ) : null}
          </div>
        ) : null}
        <div className="flex flex-wrap gap-3">
          {o.state === "APPROVED" ? (
            <Button busy={busy === "start"} onClick={() => act("start", () => api("POST", `/v1/orders/${id}/start-production`))}>
              {t("desk.start")}
            </Button>
          ) : null}
          {o.state === "RE_PLANNING" ? (
            <Button busy={busy === "replan"} onClick={() => act("replan", () => api("POST", `/v1/orders/${id}/replan`))}>
              {t("desk.replan")}
            </Button>
          ) : null}
          {o.state === "IN_PRODUCTION" ? (
            <Button busy={busy === "qc"} onClick={() => act("qc", () => api("POST", `/v1/orders/${id}/start-qc`))}>
              {t("desk.qc")}
            </Button>
          ) : null}
          {o.state === "QUALITY_CHECK" ? (
            <Button busy={busy === "settle"} onClick={() => act("settle", () => api("POST", `/v1/orders/${id}/settle`))}>
              {t("desk.settle")}
            </Button>
          ) : null}
          {["IN_PRODUCTION", "QUALITY_CHECK", "SETTLED"].includes(o.state) ? (
            <Button
              variant="secondary"
              busy={busy === "passport"}
              onClick={() => act("passport", async () => setPassport((await api("POST", `/v1/orders/${id}/passport`)).passport_id))}
            >
              {t("desk.passport")}
            </Button>
          ) : null}
        </div>
        {passport ? (
          <p className="m-0">
            Passport ready: <a href={`/p/${passport}`}>/p/{passport}</a>.{" "}
            <img src={`/p/${passport}/qr.svg`} alt={`QR code for passport ${passport}`} className="mt-2 block h-40 w-40" />
          </p>
        ) : null}
        {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}
      </section>

      <details>
        <summary className="min-h-12 cursor-pointer font-semibold">Audit trail ({o.events.length} events)</summary>
        <ol className="text-sm">
          {o.events.map((e: any) => (
            <li key={e.seq}>
              {e.at.slice(0, 19)} {e.type} by {e.actor} <code>{e.hash}</code>
            </li>
          ))}
        </ol>
      </details>
    </article>
  );
}
