import { Button, ErrorState, Field, Loading, api, useI18n } from "@sangama/ds";
import { useState } from "react";
import { messageOf, traceOf, useAsync } from "../hooks";

export function Admin() {
  const { t } = useI18n();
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
      cat.reload();
    } catch (x) {
      setErr(x);
    }
  };

  if (cat.loading && !cat.data) return <Loading label={t("loading")} />;
  return (
    <section className="flex flex-col gap-10">
      <h1>{t("admin.title")}</h1>
      {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}

      <section className="flex flex-col gap-4" aria-labelledby="clusters-h">
        <h2 id="clusters-h">Clusters and fees</h2>
        {cat.data?.clusters.map((c: any) => {
          const e = edit[c.cluster_id] ?? { fee: String(c.fee_bps), share: String(c.max_share_bps) };
          return (
            <div key={c.cluster_id} className="flex flex-wrap items-end gap-4 border-b border-line pb-4">
              <p className="m-0 w-full font-semibold">{c.name}</p>
              <Field
                label={t("admin.fee")}
                inputMode="numeric"
                value={e.fee}
                hint="1000 = 10% on top of the makers' floors"
                onChange={(ev) => setEdit({ ...edit, [c.cluster_id]: { ...e, fee: ev.target.value.replace(/\D/g, "") } })}
              />
              <Field
                label={t("admin.share")}
                inputMode="numeric"
                value={e.share}
                hint="4000 = no maker carries more than 40%"
                onChange={(ev) => setEdit({ ...edit, [c.cluster_id]: { ...e, share: ev.target.value.replace(/\D/g, "") } })}
              />
              <Button onClick={() => save(c)}>{t("admin.save")}</Button>
            </div>
          );
        })}
      </section>

      <section className="flex flex-col gap-3" aria-labelledby="crafts-h">
        <h2 id="crafts-h">Craft schemas</h2>
        <p className="m-0 text-sm text-navy-soft">
          Stage weights decide what a maker is paid for finished stages if she withdraws. They are ASSUMED until measured with each cluster.
        </p>
        {cat.data?.crafts.map((c: any) => (
          <p key={c.craft_id} className="m-0">
            <strong>{c.name}</strong> ({c.medium}): {c.stages.map((s: [string, number]) => `${s[0]} ${s[1] / 100}%`).join(", ")}
          </p>
        ))}
      </section>

      <section className="flex flex-col gap-3" aria-labelledby="metrics-h">
        <h2 id="metrics-h">{t("admin.metrics")}</h2>
        {metrics.data ? (
          <dl className="m-0 grid grid-cols-[max-content_1fr] gap-x-6 gap-y-1">
            <dt>Guard refusal rate</dt>
            <dd className="m-0">{metrics.data.guard_refusal_rate ?? "none yet"}</dd>
            <dt>Quote to order</dt>
            <dd className="m-0">{metrics.data.quote_to_order_rate ?? "none yet"}</dd>
            <dt>On-time rate</dt>
            <dd className="m-0">{metrics.data.on_time_rate ?? "none yet"}</dd>
            <dt>Median mandate call</dt>
            <dd className="m-0">{metrics.data.mandate_completion_s.median ?? "none yet"} s</dd>
          </dl>
        ) : null}
        <p className="m-0 text-sm text-navy-soft">{metrics.data?.label}</p>
      </section>

      <section className="flex flex-col gap-3" aria-labelledby="audit-h">
        <h2 id="audit-h">Audit</h2>
        <div>
          <Button variant="secondary" onClick={async () => setAudit(await api("GET", "/v1/admin/audit/verify"))}>
            {t("admin.audit")}
          </Button>
        </div>
        {audit ? (
          <p role="status" className="m-0 font-semibold">
            {audit.ok ? `Chain intact: ${audit.checked} events verified.` : `Chain broken at event ${audit.first_bad_seq}: ${audit.reason}`}
          </p>
        ) : null}
      </section>

      <section className="flex flex-col gap-3" aria-labelledby="dr-h">
        <h2 id="dr-h">{t("admin.requests")}</h2>
        {reqs.data?.items.length ? (
          <ul className="m-0">
            {reqs.data.items.map((r: any) => (
              <li key={r.request_id}>
                {r.kind} for {r.maker_id}: {r.status}
              </li>
            ))}
          </ul>
        ) : (
          <p className="m-0">No data requests.</p>
        )}
      </section>
    </section>
  );
}
