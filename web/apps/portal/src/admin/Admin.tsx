import { Button, Card, CardHeader, ErrorState, Field, Icon, Loading, PageHeader, Stat, api, useI18n, useToast } from "@sangama/ds";
import { useState } from "react";
import { messageOf, traceOf, useAsync } from "../hooks";

const pct = (v: number | null | undefined) => (v == null ? "none yet" : `${Math.round(v * 100)}%`);

export function Admin() {
  const { t } = useI18n();
  const toast = useToast();
  const cat = useAsync(() => api("GET", "/v1/catalog"));
  const reqs = useAsync(() => api("GET", "/v1/admin/data-requests"));
  const metrics = useAsync(() => api("GET", "/v1/admin/metrics/pilot"));
  const [audit, setAudit] = useState<any>(null);
  const [err, setErr] = useState<unknown>(null);
  const [edit, setEdit] = useState<Record<string, { fee: string; share: string }>>({});

  const save = async (c: any) => {
    setErr(null);
    const e = edit[c.cluster_id] ?? { fee: String(c.fee_bps), share: String(c.max_share_bps) };
    try {
      await api("PUT", `/v1/admin/clusters/${c.cluster_id}`, {
        body: { name: c.name, craft_id: c.craft_id, fee_bps: Number(e.fee), max_share_bps: Number(e.share) },
      });
      toast(`${c.name} saved`);
      cat.reload();
    } catch (x) {
      setErr(x);
    }
  };

  if (cat.loading && !cat.data) return <Loading label={t("loading")} lines={6} />;
  const m = metrics.data;
  return (
    <>
      <PageHeader title={t("admin.title")} subtitle="Cluster rules, craft schemas, pilot measures and data-protection requests." />
      {err ? (
        <div className="mb-4">
          <ErrorState title={messageOf(err)} traceId={traceOf(err)} />
        </div>
      ) : null}

      <section aria-labelledby="pilot-h" className="mb-8">
        <h2 id="pilot-h" className="m-0 mb-3 font-display text-xl font-bold">
          {t("admin.metrics")}
        </h2>
        {m ? (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat label="Guard refusal rate" value={pct(m.guard_refusal_rate)} icon="shield" hint="share of proposals the guard refused" />
            <Stat label="Quote to order" value={pct(m.quote_to_order_rate)} icon="orders" />
            <Stat label="On-time delivery" value={pct(m.on_time_rate)} icon="clock" />
            <Stat
              label="Median mandate call"
              value={m.mandate_completion_s.median != null ? `${Math.round(m.mandate_completion_s.median)} s` : "none yet"}
              icon="phone"
              hint={`${m.mandate_completion_s.n} calls`}
            />
          </div>
        ) : null}
        <p className="m-0 mt-2 text-sm text-navy-soft">{m?.label}</p>
      </section>

      <div className="grid items-start gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader
            title="Clusters and fees"
            subtitle="The fee sits on top of the makers' floors. The share cap limits any one maker's part of an order."
          />
          {cat.data?.clusters.map((c: any) => {
            const e = edit[c.cluster_id] ?? { fee: String(c.fee_bps), share: String(c.max_share_bps) };
            return (
              <form
                key={c.cluster_id}
                className="flex flex-col gap-4 border-t border-line px-5 py-5 first-of-type:border-t-0"
                onSubmit={(ev) => {
                  ev.preventDefault();
                  save(c);
                }}
              >
                <p className="m-0 font-semibold">{c.name}</p>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field
                    label={t("admin.fee")}
                    inputMode="numeric"
                    value={e.fee}
                    hint={`${Number(e.fee) / 100}% fee`}
                    onChange={(ev) => setEdit({ ...edit, [c.cluster_id]: { ...e, fee: ev.target.value.replace(/\D/g, "") } })}
                  />
                  <Field
                    label={t("admin.share")}
                    inputMode="numeric"
                    value={e.share}
                    hint={`at most ${Number(e.share) / 100}% per maker`}
                    onChange={(ev) => setEdit({ ...edit, [c.cluster_id]: { ...e, share: ev.target.value.replace(/\D/g, "") } })}
                  />
                </div>
                <div>
                  <Button type="submit">{t("admin.save")}</Button>
                </div>
              </form>
            );
          })}
        </Card>

        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader title="Audit log" subtitle="Every change is a hash-chained event. Verify the whole chain at any time." />
            <div className="flex flex-col gap-3 px-5 py-5">
              <div>
                <Button
                  variant="secondary"
                  icon={<Icon name="shield" />}
                  onClick={async () => setAudit(await api("GET", "/v1/admin/audit/verify"))}
                >
                  {t("admin.audit")}
                </Button>
              </div>
              {audit ? (
                <p
                  role="status"
                  className={`m-0 rounded-[var(--radius-control)] px-3 py-2 font-semibold ${audit.ok ? "bg-mint" : "bg-rust text-cream"}`}
                >
                  {audit.ok
                    ? `Chain intact: ${audit.checked} events verified.`
                    : `Chain broken at event ${audit.first_bad_seq}: ${audit.reason}`}
                </p>
              ) : null}
            </div>
          </Card>

          <Card>
            <CardHeader
              title="Craft schemas"
              subtitle="Stage weights decide pay for finished stages. ASSUMED until measured with each cluster."
            />
            <ul className="m-0 list-none p-0">
              {cat.data?.crafts.map((c: any) => (
                <li key={c.craft_id} className="border-t border-line px-5 py-3 first:border-t-0">
                  <p className="m-0 font-semibold">
                    {c.name} <span className="font-normal text-navy-soft">({c.medium})</span>
                  </p>
                  <div className="mt-2 flex h-2 overflow-hidden rounded-full">
                    {c.stages.map((s: [string, number], i: number) => (
                      <span
                        key={s[0]}
                        title={`${s[0]} ${s[1] / 100}%`}
                        style={{ flexGrow: s[1], background: ["#A13E26", "#F4702A", "#4A4994", "#47FFAA"][i % 4] }}
                      />
                    ))}
                  </div>
                  <p className="m-0 mt-1 text-sm text-navy-soft">
                    {c.stages.map((s: [string, number]) => `${s[0]} ${s[1] / 100}%`).join(" | ")}
                  </p>
                </li>
              ))}
            </ul>
          </Card>

          <Card>
            <CardHeader title={t("admin.requests")} subtitle="Exports and erasures under the DPDP Act." />
            {reqs.data?.items.length ? (
              <ul className="m-0 list-none p-0">
                {reqs.data.items.map((r: any) => (
                  <li key={r.request_id} className="flex justify-between border-t border-line px-5 py-3 first:border-t-0">
                    <span>
                      {r.kind.toLowerCase()} for {r.maker_id}
                    </span>
                    <span className="text-navy-soft">{r.status.toLowerCase()}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="m-0 px-5 py-4 text-navy-soft">No data requests.</p>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}
