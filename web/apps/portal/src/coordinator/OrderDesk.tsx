import {
  Badge,
  Button,
  Card,
  CardHeader,
  CapacityBand,
  ErrorState,
  Field,
  Icon,
  LifecycleStepper,
  Loading,
  PageHeader,
  StatusPill,
  api,
  day,
  rupees,
  useI18n,
  useToast,
} from "@sangama/ds";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { daysLeft, shortRef } from "../buyer/Orders";
import { messageOf, traceOf, useAsync } from "../hooks";

export function OrderDesk() {
  const { id = "" } = useParams();
  const { t, lang } = useI18n();
  const toast = useToast();
  const s = useAsync(() => api("GET", `/v1/board/${id}`), [id]);
  const [price, setPrice] = useState("");
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null);
  const [passport, setPassport] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<unknown>(null);
  const [tab, setTab] = useState<"overview" | "activity">("overview");
  const gap = s.data && s.data.gap_qty > 0;
  const suggestions = useAsync(() => (gap ? api("GET", `/v1/agent/orders/${id}/discovery`) : Promise.resolve(null)), [id, gap]);

  const act = async (name: string, done: string | null, fn: () => Promise<any>) => {
    setBusy(name);
    setErr(null);
    try {
      const r = await fn();
      if (done) toast(done);
      s.reload();
      return r;
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(null);
    }
  };

  if (s.loading && !s.data) return <Loading label={t("loading")} lines={6} />;
  if (s.error) return <ErrorState title={t("error.load")} detail={messageOf(s.error)} onRetry={s.reload} />;
  const o = s.data;
  const byMaker: Record<string, { qty: number; approved: boolean }> = {};
  for (const l of o.lines) {
    const m = (byMaker[l.maker_id] ??= { qty: 0, approved: true });
    m.qty += l.qty;
    m.approved = m.approved && l.approved;
  }

  const primary =
    o.state === "APPROVED" ? (
      <Button
        busy={busy === "start"}
        onClick={() => act("start", "Production started", () => api("POST", `/v1/orders/${id}/start-production`))}
      >
        {t("desk.start")}
      </Button>
    ) : o.state === "RE_PLANNING" ? (
      <Button
        busy={busy === "replan"}
        onClick={() => act("replan", "Re-plan sent through the guard", () => api("POST", `/v1/orders/${id}/replan`))}
      >
        {t("desk.replan")}
      </Button>
    ) : o.state === "IN_PRODUCTION" ? (
      <Button busy={busy === "qc"} onClick={() => act("qc", "Quality check started", () => api("POST", `/v1/orders/${id}/start-qc`))}>
        {t("desk.qc")}
      </Button>
    ) : o.state === "QUALITY_CHECK" ? (
      <Button
        busy={busy === "settle"}
        onClick={() => act("settle", "Settled; makers paid (sandbox)", () => api("POST", `/v1/orders/${id}/settle`))}
      >
        {t("desk.settle")}
      </Button>
    ) : null;

  return (
    <>
      <PageHeader
        eyebrow={
          <Link to="/coordinator" className="inline-flex items-center gap-1 no-underline">
            <Icon name="back" size={16} />
            {t("board.title")}
          </Link>
        }
        title={`${o.qty} × ${o.design_name}`}
        subtitle={`Ref ${shortRef(o.order_id)} | due ${day(o.deadline, lang)} (${o.state === "SETTLED" ? "delivered" : daysLeft(o.deadline)})${o.price_paise ? ` | ${rupees(o.price_paise, { lang })}` : ""}`}
        actions={
          <>
            <StatusPill state={o.state}>{o.state.replace("_", " ").toLowerCase()}</StatusPill>
            {primary}
            {["IN_PRODUCTION", "QUALITY_CHECK", "SETTLED"].includes(o.state) ? (
              <Button
                variant="secondary"
                busy={busy === "passport"}
                icon={<Icon name="qr" />}
                onClick={() =>
                  act("passport", "Craft passport issued", async () =>
                    setPassport((await api("POST", `/v1/orders/${id}/passport`)).passport_id),
                  )
                }
              >
                {t("desk.passport")}
              </Button>
            ) : null}
          </>
        }
      />
      <Card className="mb-6 px-5 py-5">
        <LifecycleStepper state={o.state} />
      </Card>
      {err ? (
        <div className="mb-6">
          <ErrorState title={messageOf(err)} traceId={traceOf(err)} />
        </div>
      ) : null}

      {passport ? (
        <Card className="mb-6 flex flex-wrap items-center gap-6 px-5 py-5">
          <img src={`/p/${passport}/qr.svg`} alt={`QR code for craft passport ${passport}`} className="h-32 w-32" />
          <div>
            <p className="m-0 font-display text-lg font-bold">Craft passport ready</p>
            <p className="m-0 mt-1 text-navy-soft">Print the QR on the tag. Each claim on the page shows how it is known.</p>
            <a href={`/p/${passport}`} className="mt-2 inline-flex items-center gap-1 font-semibold">
              Open public page <Icon name="arrow" size={16} />
            </a>
          </div>
        </Card>
      ) : null}

      <div role="tablist" aria-label="Order sections" className="mb-4 flex gap-1 border-b border-line">
        {(["overview", "activity"] as const).map((k) => (
          <button
            key={k}
            role="tab"
            aria-selected={tab === k}
            type="button"
            onClick={() => setTab(k)}
            className={`-mb-px min-h-11 border-b-2 px-4 font-semibold ${tab === k ? "border-rust text-navy" : "border-transparent text-navy-soft hover:text-navy"}`}
          >
            {k === "activity" ? `Audit trail (${o.events.length})` : "Overview"}
          </button>
        ))}
      </div>

      {tab === "overview" ? (
        <div className="grid items-start gap-6 lg:grid-cols-[1fr_22rem]">
          <div className="flex min-w-0 flex-col gap-6">
            <Card>
              <CardHeader title="Plan" subtitle={o.gap_qty > 0 ? t("desk.gap", { gap: o.gap_qty }) : `All ${o.qty} pieces planned`} />
              <div className="px-5 py-5">
                <CapacityBand
                  size="hero"
                  total={o.qty}
                  summary={o.gap_qty > 0 ? `${o.firm_qty} firm, ${o.gap_qty} to source` : `${o.qty} of ${o.qty} planned`}
                  segments={o.lines.map((l: any) => ({ label: l.maker_id, qty: l.qty, confirmed: l.approved }))}
                />
              </div>
              <div className="overflow-x-auto border-t border-line">
                <table className="w-full min-w-[36rem] border-collapse text-left">
                  <caption className="sr-only">Makers on this order</caption>
                  <thead className="bg-cream text-sm text-navy-soft">
                    <tr>
                      <th className="px-5 py-2.5 font-semibold">Maker</th>
                      <th className="px-3 font-semibold">Pieces</th>
                      <th className="px-3 font-semibold">Approval</th>
                      <th className="px-3 font-semibold">Stages done</th>
                      <th className="px-5 font-semibold">Quality</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.keys(byMaker).length === 0 ? (
                      <tr className="border-t border-line">
                        <td colSpan={5} className="px-5 py-4 text-navy-soft">
                          No makers planned yet. Propose a price; the guard builds the plan from signed mandates.
                        </td>
                      </tr>
                    ) : null}
                    {Object.entries(byMaker).map(([m, v]) => (
                      <tr key={m} className="border-t border-line">
                        <td className="px-5 py-3 font-semibold">
                          {m}
                          {o.missed_checkins?.[m]?.length ? (
                            <span className="ml-2">
                              <Badge tone="attention">missed {o.missed_checkins[m].join(", ")}</Badge>
                            </span>
                          ) : null}
                        </td>
                        <td className="px-3 tabular-nums">{v.qty}</td>
                        <td className="px-3">
                          {v.approved ? <Badge tone="good">approved</Badge> : <Badge tone="attention">waiting</Badge>}
                        </td>
                        <td className="px-3 text-sm">
                          {Object.entries(o.stages_done[m] ?? {})
                            .map(([k2, n]) => `${k2} ${n}`)
                            .join(", ") || "none yet"}
                        </td>
                        <td className="px-5">
                          {o.qc?.[m] ? (
                            <Badge tone={o.qc[m] === "PASS" ? "good" : "attention"}>{o.qc[m].toLowerCase()}</Badge>
                          ) : (
                            <span className="text-navy-soft">-</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>

            {o.withdrawn?.length ? (
              <Card className="px-5 py-4">
                <p className="m-0 font-semibold">Stepped back</p>
                <ul className="m-0 mt-1 pl-5 text-navy-soft">
                  {o.withdrawn.map((w: any, i: number) => (
                    <li key={i}>
                      {w.maker_id}: {w.work_started ? "after starting (finished stages are paid)" : "before starting (no penalty)"}
                    </li>
                  ))}
                </ul>
              </Card>
            ) : null}
          </div>

          <aside className="flex flex-col gap-6">
            {o.state === "SOURCING" ? (
              <Card>
                <CardHeader title={t("desk.quote")} subtitle="The guard checks every signed floor plus the fee. You never see floors." />
                <form
                  className="flex flex-col gap-3 px-5 py-5"
                  onSubmit={(e) => {
                    e.preventDefault();
                    act("quote", null, async () => {
                      const r = await api("POST", `/v1/orders/${id}/quote`, { body: { price_paise: Number(price) * 100 } });
                      setResult({ ok: r.ok, text: r.ok ? "Approved. The buyer can now see the quote." : `Refused: ${r.reason}` });
                    });
                  }}
                >
                  <Field
                    label={t("desk.quote.label")}
                    inputMode="numeric"
                    value={price}
                    onChange={(e) => setPrice(e.target.value.replace(/\D/g, ""))}
                    hint={
                      price && o.qty
                        ? `${rupees(Math.round((Number(price) * 100) / o.qty), { lang, decimals: true })} per piece`
                        : undefined
                    }
                  />
                  <Button type="submit" busy={busy === "quote"} disabled={!price} icon={<Icon name="shield" />}>
                    {t("desk.quote.send")}
                  </Button>
                  {result ? (
                    <p
                      role="status"
                      className={`m-0 rounded-[var(--radius-control)] px-3 py-2 font-semibold ${result.ok ? "bg-mint" : "bg-cream-deep"}`}
                    >
                      {result.text}
                    </p>
                  ) : null}
                  {o.last_refusal && !result ? <p className="m-0 text-sm text-navy-soft">Last refusal: {o.last_refusal}</p> : null}
                </form>
              </Card>
            ) : null}
            {gap ? (
              <Card>
                <CardHeader title={t("desk.suggest")} subtitle="Suggestions only. Nothing is committed until a maker signs by keypad." />
                <ul className="m-0 flex list-none flex-col p-0">
                  {(suggestions.data?.suggestions ?? []).slice(0, 6).map((m: any) => (
                    <li
                      key={m.maker_id}
                      className="flex items-center justify-between gap-3 border-t border-line px-5 py-3 first:border-t-0"
                    >
                      <div>
                        <p className="m-0 font-semibold">{m.maker_id}</p>
                        <p className="m-0 text-sm text-navy-soft">{m.action}</p>
                      </div>
                      <div className="text-right text-sm">
                        {m.spare_signed_qty ? <div className="font-semibold">{m.spare_signed_qty} spare</div> : null}
                        <div className="text-navy-soft">
                          {Math.round(m.reliability * 100)}% on time ({m.history_n})
                        </div>
                      </div>
                    </li>
                  ))}
                  {suggestions.data && !suggestions.data.suggestions.length ? (
                    <li className="px-5 py-4 text-navy-soft">No makers with spare capacity in this cluster yet.</li>
                  ) : null}
                </ul>
              </Card>
            ) : null}
          </aside>
        </div>
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[40rem] border-collapse text-left text-sm">
              <caption className="sr-only">Hash-chained audit trail</caption>
              <thead className="bg-cream text-navy-soft">
                <tr>
                  <th className="px-5 py-2.5 font-semibold">#</th>
                  <th className="px-3 font-semibold">When</th>
                  <th className="px-3 font-semibold">Event</th>
                  <th className="px-3 font-semibold">By</th>
                  <th className="px-5 font-semibold">Hash</th>
                </tr>
              </thead>
              <tbody>
                {o.events.map((e: any) => (
                  <tr key={e.seq} className="border-t border-line">
                    <td className="px-5 py-2 tabular-nums text-navy-soft">{e.seq}</td>
                    <td className="px-3 whitespace-nowrap">{e.at.slice(0, 16).replace("T", " ")}</td>
                    <td className="px-3 font-semibold">{e.type.replace(/_/g, " ").toLowerCase()}</td>
                    <td className="px-3">{e.actor}</td>
                    <td className="px-5 font-mono text-xs">{e.hash}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  );
}
