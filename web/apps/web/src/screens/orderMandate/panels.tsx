import "./strings";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { AlertCircle, Check, RefreshCw } from "lucide-react";
import { Link } from "react-router-dom";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { ErrorState } from "../../components/EmptyState";
import { CardSkeleton } from "../../components/Skeleton";
import { day, num } from "../../lib/format";
import { getBuyerCounts, getOfOrder, issue } from "./api";
import { DemoBanner, StatusChip, VerifyBox } from "./parts";

/** Coordinator and admin: every version of every maker's agreement for one order. No pay, no minimum, no capacity. */
export function StaffMandates({ orderId, canIssue }: { orderId: string; canIssue: boolean }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const q = useQuery({
    queryKey: ["omandate", "order", orderId],
    queryFn: ({ signal }) => getOfOrder(orderId, signal),
    refetchInterval: 30_000,
  });
  const [sent, setSent] = useState<string | null>(null);
  const act = useAction<string, unknown>({
    run: (makerId, key) => issue(orderId, makerId, key),
    invalidate: [["omandate"], ["board"]],
    onSuccess: () => setSent(t("omandate.staff.sent")),
  });
  if (q.isPending) return <CardSkeleton lines={3} />;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("omandate.error")} />;
  const items = q.data;
  // The newest version of each maker's agreement is the one that counts.
  const latest = new Map<string, number>();
  for (const m of items) if (m.maker_id) latest.set(m.maker_id, Math.max(latest.get(m.maker_id) ?? 0, m.version));
  return (
    <section aria-labelledby="sm-h" className="rounded-lg border border-line bg-surface p-4 shadow-sm">
      <h2 id="sm-h" className="font-display text-h3 font-semibold text-ink">
        {t("omandate.staff.title")}
      </h2>
      <p className="mt-1 text-sm text-ink-muted">{t("omandate.staff.note")}</p>
      <div className="mt-2">
        <DemoBanner />
      </div>
      {items.length === 0 ? (
        <p className="mt-3 text-ink-muted">{t("omandate.staff.none")}</p>
      ) : (
        <ul className="mt-3 divide-y divide-line">
          {items.map((m) => (
            <li key={m.id} className="py-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-semibold text-ink">{m.maker_id}</span>
                <StatusChip status={m.status} />
                <span className="text-sm text-ink-muted">{t("omandate.version", { n: m.version })}</span>
              </div>
              <p className="mt-1 text-sm text-ink-muted">
                {t("omandate.ofTotal", { qty: num(m.qty, lang), of: num(m.of, lang) })} ·{" "}
                {t("omandate.expiresBy", { date: day(m.expires_at, lang) })}
              </p>
              {m.status_note && <p className="text-sm text-ink-muted">{m.status_note}</p>}
              <div className="mt-1 flex flex-wrap items-center gap-3">
                <Link to={`/agreements/${m.id}`} className="text-brand underline">
                  {t("omandate.open")}
                </Link>
                {canIssue && m.maker_id && m.version === latest.get(m.maker_id) && m.status !== "SIGNED" && m.status !== "SENT" && (
                  <Button
                    size="sm"
                    variant="secondary"
                    icon={<RefreshCw aria-hidden className="size-4" />}
                    pending={act.pending}
                    pendingLabel={t("omandate.staff.sending")}
                    onClick={() => void act.run(m.maker_id!)}
                  >
                    {t("omandate.staff.send")}
                  </Button>
                )}
              </div>
              <VerifyBox id={m.id} signed={!!m.signed_at} />
            </li>
          ))}
        </ul>
      )}
      {sent && (
        <p role="status" className="mt-2 flex items-center gap-2 text-live-ink">
          <Check aria-hidden className="size-5" />
          {sent}
        </p>
      )}
      {act.error && (
        <p role="alert" className="mt-2 flex items-start gap-2 text-danger">
          <AlertCircle aria-hidden className="mt-1 size-5 shrink-0" />
          {t("omandate.staff.failed", { reason: act.error.message })}
        </p>
      )}
    </section>
  );
}

/** The buyer sees how many makers signed and nothing else: no names, no phones, no pay. */
export function BuyerMandates({ orderId }: { orderId: string }) {
  const { t } = useTranslation();
  const q = useQuery({
    queryKey: ["omandate", "buyer", orderId],
    queryFn: ({ signal }) => getBuyerCounts(orderId, signal),
    refetchInterval: 30_000,
  });
  if (q.isPending || q.isError) return null;
  const s = q.data;
  return (
    <section aria-labelledby="bm-h" className="rounded-lg border border-line bg-surface p-4 shadow-sm">
      <h2 id="bm-h" className="font-display text-h3 font-semibold text-ink">
        {t("omandate.buyer.title")}
      </h2>
      <p className="mt-1 text-ink">
        {s.makers === 0
          ? t("omandate.buyer.none")
          : t("omandate.buyer.summary", { signed: s.signed, makers: s.makers, waiting: s.waiting })}
      </p>
      {s.makers > 0 && <p className="mt-1 text-sm text-ink-muted">{t("omandate.demoBanner")}</p>}
    </section>
  );
}
