import { Button, EmptyState, ErrorState, Loading, api, useI18n } from "@sangama/ds";
import { useState } from "react";
import { messageOf, traceOf, useAsync } from "../hooks";

export function Quality() {
  const { t } = useI18n();
  const s = useAsync(() => api("GET", "/v1/quality/queue"));
  const [err, setErr] = useState<unknown>(null);
  const decide = async (c: any, result: "PASS" | "REWORK" | "REPLACE") => {
    setErr(null);
    try {
      await api("POST", `/v1/orders/${c.order_id}/makers/${c.maker_id}/quality`, { body: { result, check_id: c.check_id, notes: "" } });
      s.reload();
    } catch (e) {
      setErr(e);
    }
  };
  if (s.loading && !s.data) return <Loading label={t("loading")} />;
  if (s.error) return <ErrorState title={t("error.load")} detail={messageOf(s.error)} onRetry={s.reload} />;
  return (
    <section className="flex flex-col gap-5">
      <h1>{t("quality.title")}</h1>
      <p className="m-0 max-w-prose">{t("quality.note")}</p>
      {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}
      {s.data.items.length === 0 ? <EmptyState title={t("quality.empty")} /> : null}
      <ul className="m-0 flex list-none flex-col gap-5 p-0">
        {s.data.items.map((c: any) => (
          <li key={c.check_id} className="flex flex-col gap-2 border-l-4 border-navy pl-4">
            <p className="m-0 font-semibold">
              {c.maker_id}, order {c.order_id}
            </p>
            {c.flags.length ? (
              <ul className="m-0">
                {c.flags.map((f: string) => (
                  <li key={f}>{f}</li>
                ))}
              </ul>
            ) : (
              <p className="m-0">No gross colour or size mismatch found.</p>
            )}
            {c.metrics?.delta_e_2000 != null ? (
              <p className="m-0 text-sm text-navy-soft">
                Colour difference {c.metrics.delta_e_2000} (CIEDE2000), height ×{c.metrics.height_ratio}. Thresholds are ASSUMED.
              </p>
            ) : null}
            <div className="flex flex-wrap gap-3">
              <Button onClick={() => decide(c, "PASS")}>{t("quality.pass")}</Button>
              <Button variant="secondary" onClick={() => decide(c, "REWORK")}>
                {t("quality.rework")}
              </Button>
              <Button variant="quiet" onClick={() => decide(c, "REPLACE")}>
                {t("quality.replace")}
              </Button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function Directory() {
  const { t } = useI18n();
  const s = useAsync(() => api("GET", "/v1/makers"));
  if (s.loading && !s.data) return <Loading label={t("loading")} />;
  if (s.error) return <ErrorState title={t("error.load")} detail={messageOf(s.error)} onRetry={s.reload} />;
  return (
    <section className="flex flex-col gap-4">
      <h1>{t("makers.title")}</h1>
      {s.data.items.length === 0 ? (
        <EmptyState title="No makers registered" body="Register makers during a cluster visit, with their consent read aloud." />
      ) : null}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[36rem] border-collapse text-left">
          <caption className="sr-only">Maker directory</caption>
          <thead>
            <tr className="border-b-2 border-navy">
              <th className="py-2">Maker</th>
              <th>Language</th>
              <th>Signed pieces</th>
              <th>On time</th>
              <th>Late</th>
            </tr>
          </thead>
          <tbody>
            {s.data.items.map((m: any) => (
              <tr key={m.maker_id} className="border-b border-line">
                <td className="py-2">
                  {m.display_name} <span className="text-sm text-navy-soft">{m.maker_id}</span>
                </td>
                <td>{m.language}</td>
                <td>{m.signed_qty}</td>
                <td>{m.on_time}</td>
                <td>{m.late}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
