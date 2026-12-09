import { Badge, Button, Card, EmptyState, ErrorState, Icon, Loading, PageHeader, api, useI18n, useToast } from "@sangama/ds";
import { useState } from "react";
import { Link } from "react-router-dom";
import { shortRef } from "../buyer/Orders";
import { messageOf, traceOf, useAsync } from "../hooks";

export function Quality() {
  const { t } = useI18n();
  const toast = useToast();
  const s = useAsync(() => api("GET", "/v1/quality/queue"));
  const [err, setErr] = useState<unknown>(null);
  const decide = async (c: any, result: "PASS" | "REWORK" | "REPLACE") => {
    setErr(null);
    try {
      await api("POST", `/v1/orders/${c.order_id}/makers/${c.maker_id}/quality`, { body: { result, check_id: c.check_id, notes: "" } });
      toast(result === "PASS" ? "Lot passed" : result === "REWORK" ? "Rework requested" : "Lot will be remade by another maker");
      s.reload();
    } catch (e) {
      setErr(e);
    }
  };
  if (s.loading && !s.data) return <Loading label={t("loading")} />;
  if (s.error) return <ErrorState title={t("error.load")} detail={messageOf(s.error)} onRetry={s.reload} />;
  return (
    <>
      <PageHeader
        title={t("quality.title")}
        subtitle="Photo checks compare each new piece with the approved reference in the same photo. Flags are hints; you decide."
      />
      {err ? (
        <div className="mb-4">
          <ErrorState title={messageOf(err)} traceId={traceOf(err)} />
        </div>
      ) : null}
      {s.data.items.length === 0 ? (
        <Card className="p-8">
          <EmptyState title={t("quality.empty")} body="New photos from makers appear here after the automatic check." />
        </Card>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {s.data.items.map((c: any) => (
            <Card key={c.check_id} className="flex flex-col gap-4 p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="m-0 font-display text-lg font-bold">{c.maker_id}</p>
                  <Link to={`/coordinator/orders/${c.order_id}`} className="text-sm">
                    Order {shortRef(c.order_id)}
                  </Link>
                </div>
                {c.flags.length ? (
                  <Badge tone="attention">
                    {c.flags.length} flag{c.flags.length > 1 ? "s" : ""}
                  </Badge>
                ) : (
                  <Badge tone="good">no flags</Badge>
                )}
              </div>
              {c.flags.length ? (
                <ul className="m-0 flex flex-col gap-1 pl-5">
                  {c.flags.map((f: string) => (
                    <li key={f}>{f}</li>
                  ))}
                </ul>
              ) : (
                <p className="m-0">No gross colour or size difference from the reference.</p>
              )}
              {c.metrics?.delta_e_2000 != null ? (
                <dl className="m-0 grid grid-cols-3 gap-3 rounded-[var(--radius-control)] bg-cream p-3 text-sm">
                  <div>
                    <dt className="text-navy-soft">Colour difference</dt>
                    <dd className="m-0 font-semibold tabular-nums">{c.metrics.delta_e_2000} ΔE00</dd>
                  </div>
                  <div>
                    <dt className="text-navy-soft">Height</dt>
                    <dd className="m-0 font-semibold tabular-nums">×{c.metrics.height_ratio}</dd>
                  </div>
                  <div>
                    <dt className="text-navy-soft">Area</dt>
                    <dd className="m-0 font-semibold tabular-nums">×{c.metrics.area_ratio}</dd>
                  </div>
                </dl>
              ) : null}
              <p className="m-0 flex items-center gap-2 text-sm text-navy-soft">
                <Icon name="alert" size={16} />
                Thresholds are ASSUMED until calibrated on pilot photos. This cannot prove handmade origin.
              </p>
              <div className="flex flex-wrap gap-3">
                <Button onClick={() => decide(c, "PASS")} icon={<Icon name="check" />}>
                  {t("quality.pass")}
                </Button>
                <Button variant="secondary" onClick={() => decide(c, "REWORK")}>
                  {t("quality.rework")}
                </Button>
                <Button variant="quiet" onClick={() => decide(c, "REPLACE")}>
                  {t("quality.replace")}
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </>
  );
}

export function Directory() {
  const { t } = useI18n();
  const s = useAsync(() => api("GET", "/v1/makers"));
  if (s.loading && !s.data) return <Loading label={t("loading")} />;
  if (s.error) return <ErrorState title={t("error.load")} detail={messageOf(s.error)} onRetry={s.reload} />;
  const items: any[] = s.data.items;
  return (
    <>
      <PageHeader title={t("makers.title")} subtitle={`${items.length} makers registered. Phones and prices are never shown here.`} />
      {items.length === 0 ? (
        <Card className="p-8">
          <EmptyState title="No makers registered" body="Register makers during a cluster visit, with their consent read aloud." />
        </Card>
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[40rem] border-collapse text-left">
              <caption className="sr-only">Maker directory</caption>
              <thead className="bg-cream text-sm text-navy-soft">
                <tr>
                  <th className="px-5 py-3 font-semibold">Maker</th>
                  <th className="px-3 font-semibold">Language</th>
                  <th className="px-3 font-semibold">Active commitments</th>
                  <th className="px-3 font-semibold">Signed pieces</th>
                  <th className="px-5 font-semibold">Delivery record</th>
                </tr>
              </thead>
              <tbody>
                {items.map((m) => {
                  const n = m.on_time + m.late;
                  return (
                    <tr key={m.maker_id} className="border-t border-line">
                      <td className="px-5 py-3">
                        <div className="flex items-center gap-3">
                          <span
                            aria-hidden="true"
                            className="flex h-9 w-9 items-center justify-center rounded-full bg-cream-deep font-bold"
                          >
                            {(m.display_name ?? m.maker_id).slice(0, 1)}
                          </span>
                          <div>
                            <div className="font-semibold">{m.display_name}</div>
                            <div className="text-sm text-navy-soft">{m.maker_id}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-3">{m.language === "kn" ? "Kannada" : m.language}</td>
                      <td className="px-3 tabular-nums">{m.active_mandates}</td>
                      <td className="px-3 tabular-nums">{m.signed_qty}</td>
                      <td className="px-5">{n ? `${m.on_time} of ${n} on time` : <span className="text-navy-soft">new maker</span>}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  );
}
