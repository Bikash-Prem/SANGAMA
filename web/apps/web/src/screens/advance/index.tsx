import "./strings";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { AlertCircle, FlaskConical, Undo2, Wallet } from "lucide-react";
import { z } from "zod/mini";
import { call } from "../../api/client";
import { get } from "../../api/endpoints";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { ErrorState } from "../../components/EmptyState";
import { CardSkeleton } from "../../components/Skeleton";
import { day, rupees } from "../../lib/format";

const Entry = z.looseObject({
  kind: z.string(),
  amount_paise: z.number(),
  reference: z.string(),
  note: z.string(),
  at: z.string(),
  receipt_en: z.string(),
  receipt_kn: z.string(),
});
const Advance = z.looseObject({
  order_id: z.string(),
  status: z.string(),
  price_paise: z.nullable(z.number()),
  advance_bps: z.number(),
  due_paise: z.nullable(z.number()),
  paid_paise: z.number(),
  balance_paise: z.nullable(z.number()),
  reference: z.nullable(z.string()),
  can_pay: z.boolean(),
  can_refund: z.boolean(),
  entries: z.array(Entry),
});
type Advance = z.infer<typeof Advance>;

const enc = encodeURIComponent;
const getAdvance = (id: string, signal?: AbortSignal) => get(`/v1/orders/${enc(id)}/advance`, Advance, signal);
const act = (id: string, what: "pay" | "refund", key: string) =>
  call("POST", `/v1/orders/${enc(id)}/advance/${what}`, { idempotencyKey: key }).then((r) => r.data);

function DemoLine() {
  const { t } = useTranslation();
  return (
    <p className="mt-2 flex items-start gap-2 rounded-md bg-surface-sunken px-3 py-2 text-sm text-ink-muted">
      <FlaskConical aria-hidden className="mt-0.5 size-4 shrink-0" />
      {t("advance.demo")}
    </p>
  );
}

/** One panel for the buyer (can pay and take back) and for staff (read only). Every figure is the server's answer. */
export function OrderAdvance({ orderId, staff = false }: { orderId: string; staff?: boolean }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const q = useQuery({ queryKey: ["advance", orderId], queryFn: ({ signal }) => getAdvance(orderId, signal), refetchInterval: 30_000 });
  const pay = useAction<void, unknown>({
    run: (_a, key) => act(orderId, "pay", key),
    invalidate: [["advance"], ["order", orderId]],
    onConflict: "show",
  });
  const back = useAction<void, unknown>({ run: (_a, key) => act(orderId, "refund", key), invalidate: [["advance"]], onConflict: "show" });
  if (q.isPending) return <CardSkeleton lines={3} />;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("advance.error")} />;
  const a: Advance = q.data;
  // Staff have nothing to show until a buyer has paid something.
  if (staff && a.status === "NONE") return null;
  const err = pay.error ?? back.error;
  return (
    <section aria-labelledby="adv-h" className="rounded-lg border border-line bg-surface p-4 shadow-sm">
      <h2 id="adv-h" className="flex items-center gap-2 font-display text-h3 font-semibold text-ink">
        <Wallet aria-hidden className="size-5" />
        {t("advance.title")}
      </h2>
      <DemoLine />
      <p className="mt-2 font-semibold text-ink">{t(`advance.status.${a.status}`)}</p>
      {staff ? (
        <p className="mt-1 text-sm text-ink-muted">{t("advance.staffNote")}</p>
      ) : (
        a.status === "NONE" && <p className="mt-1 text-ink-muted">{t("advance.explain")}</p>
      )}
      {a.status === "NONE" && a.due_paise != null && !staff && (
        <p className="mt-2 text-ink">{t("advance.due", { amount: rupees(a.due_paise, lang), pct: `${a.advance_bps / 100}%` })}</p>
      )}
      {a.status !== "NONE" && (
        <>
          <p className="mt-1 text-ink">{t("advance.paid", { amount: rupees(a.paid_paise, lang) })}</p>
          {a.reference && <p className="text-sm text-ink-muted">{t("advance.reference", { ref: a.reference })}</p>}
          {a.balance_paise != null && a.status !== "REFUNDED" && (
            <p className="text-sm text-ink-muted">{t("advance.balance", { amount: rupees(a.balance_paise, lang) })}</p>
          )}
        </>
      )}
      {!staff && a.status === "NONE" && a.price_paise == null && <p className="mt-2 text-ink-muted">{t("advance.noPrice")}</p>}
      {!staff && (a.can_pay || a.can_refund) && (
        <div className="mt-3 flex flex-wrap gap-3">
          {a.can_pay && (
            <Button icon={<Wallet aria-hidden />} pending={pay.pending} pendingLabel={t("advance.paying")} onClick={() => void pay.run()}>
              {t("advance.pay")}
            </Button>
          )}
          {a.can_refund && (
            <Button
              variant="secondary"
              icon={<Undo2 aria-hidden />}
              pending={back.pending}
              pendingLabel={t("advance.refunding")}
              onClick={() => void back.run()}
            >
              {t("advance.refund")}
            </Button>
          )}
        </div>
      )}
      {err && (
        <p role="alert" className="mt-2 flex items-start gap-2 text-danger">
          <AlertCircle aria-hidden className="mt-1 size-5 shrink-0" />
          {t("advance.failed", { reason: err.message })}
        </p>
      )}
      {a.entries.length > 0 && (
        <div className="mt-3">
          <h3 className="text-sm font-semibold text-ink">{t("advance.history")}</h3>
          <ul className="mt-1 space-y-1 text-sm text-ink-muted">
            {a.entries.map((e) => (
              <li key={e.kind} lang={lang === "kn" ? "kn" : "en"}>
                {day(e.at, lang)}: {lang === "kn" ? e.receipt_kn : e.receipt_en}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

export const StaffAdvance = ({ orderId }: { orderId: string }) => <OrderAdvance orderId={orderId} staff />;

export default OrderAdvance;
