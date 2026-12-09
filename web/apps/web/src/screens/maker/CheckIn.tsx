import { useEffect, useState } from "react";
import { AlertCircle, Check, ClipboardList, CloudUpload, Minus, Plus } from "lucide-react";
import { useTranslation } from "react-i18next";
import { checkIn } from "../../api/endpoints";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { num } from "../../lib/format";
import { lineSegment, type Job } from "./job";
import { useOutbox } from "./outbox";

type Outcome = { kind: "saved" | "queued" } | { kind: "failed"; reason: string } | { kind: "nochange" } | null;

/**
 * Stage counts with the only optimistic update in the app: the saved count changes at once and
 * rolls back with an error line when the server refuses it.
 */
export function CheckIn({ job, makerId }: { job: Job; makerId: string }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { online, sendOrQueue } = useOutbox();
  const [optimistic, setOptimistic] = useState<Record<string, number> | null>(null);
  const server = job.stagesDone;
  const saved: Record<string, number> = { ...server, ...(optimistic ?? {}) };
  const [draft, setDraft] = useState<Record<string, number>>(() => ({ ...server }));
  const [outcome, setOutcome] = useState<Outcome>(null);

  // Server caught up with the optimistic values: drop the override.
  const serverKey = JSON.stringify(server);
  useEffect(() => {
    if (optimistic && Object.entries(optimistic).every(([k, v]) => (server[k] ?? 0) >= v)) setOptimistic(null);
    setDraft((d) => {
      const next = { ...d };
      for (const s of job.stages) next[s] = Math.max(next[s] ?? 0, server[s] ?? 0);
      return next;
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [serverKey]);

  const action = useAction<Record<string, number>, "sent" | "queued">({
    run: (stages, key) =>
      sendOrQueue({
        kind: "checkin",
        path: lineSegment(job.orderId, makerId, "checkin"),
        body: { stages },
        key,
        send: () => checkIn(job.orderId, makerId, stages, key),
      }),
    invalidate: [["maker", "pending", makerId]],
  });

  const changed = Object.fromEntries(job.stages.filter((s) => (draft[s] ?? 0) !== (saved[s] ?? 0)).map((s) => [s, draft[s] ?? 0]));

  async function save() {
    if (!Object.keys(changed).length) {
      setOutcome({ kind: "nochange" });
      return;
    }

    setOptimistic({ ...(optimistic ?? {}), ...changed });
    setOutcome(null);
    const r = await action.run(changed);
    if (r === "sent") setOutcome({ kind: "saved" });
    else if (r === "queued") setOutcome({ kind: "queued" });
  }

  // useAction stores the failure; roll back once it lands.
  useEffect(() => {
    if (action.error) {
      setOptimistic(null);
      setDraft({ ...server });
      setOutcome({ kind: "failed", reason: action.error.message });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [action.error]);

  return (
    <section aria-labelledby="checkin-h" className="mt-8 rounded-lg border border-line bg-surface p-4 shadow-sm">
      <h2 id="checkin-h" className="flex items-center gap-3 font-display text-h3 font-semibold text-ink">
        <ClipboardList aria-hidden className="size-8 text-brand" />
        {t("maker.checkinTitle")}
      </h2>
      <p className="mt-1 text-ink-muted">{t("maker.checkinHint")}</p>
      <ul className="mt-4 space-y-5">
        {job.stages.map((s) => {
          const value = draft[s] ?? 0;
          const min = saved[s] ?? 0;
          const label = t(`maker.stage.${s}`, { defaultValue: s });
          return (
            <li key={s}>
              <p id={`st-${s}`} className="font-semibold text-ink">
                {label}
              </p>
              <div className="mt-2 flex items-center gap-3">
                <button
                  type="button"
                  aria-label={`${t("maker.less")}: ${label}`}
                  aria-disabled={value <= min || undefined}
                  onClick={() => value > min && setDraft({ ...draft, [s]: value - 1 })}
                  className="grid size-16 shrink-0 place-items-center rounded-md border border-line-strong bg-surface text-brand aria-disabled:cursor-not-allowed aria-disabled:bg-surface-sunken aria-disabled:text-ink-disabled"
                >
                  <Minus aria-hidden className="size-8" />
                </button>
                <p className="min-w-0 flex-1 text-center" aria-live="polite" aria-labelledby={`st-${s}`}>
                  <data value={value} className="block text-maker-number font-bold tabular-nums text-data">
                    {num(value, lang)}
                  </data>
                  <span className="text-ink-muted">{t("maker.ofQty", { qty: num(job.qty, lang) })}</span>
                </p>
                <button
                  type="button"
                  aria-label={`${t("maker.more")}: ${label}`}
                  aria-disabled={value >= job.qty || undefined}
                  onClick={() => value < job.qty && setDraft({ ...draft, [s]: value + 1 })}
                  className="grid size-16 shrink-0 place-items-center rounded-md bg-brand text-on-brand aria-disabled:cursor-not-allowed aria-disabled:bg-surface-sunken aria-disabled:text-ink-disabled"
                >
                  <Plus aria-hidden className="size-8" />
                </button>
              </div>
              <p className="mt-1 text-ink-muted">{t("maker.savedSoFar", { n: num(saved[s] ?? 0, lang) })}</p>
            </li>
          );
        })}
      </ul>
      <Button
        size="maker"
        className="mt-6"
        icon={online ? <Check aria-hidden className="size-6" /> : <CloudUpload aria-hidden className="size-6" />}
        pending={action.pending}
        pendingLabel={t("maker.saving")}
        onClick={() => void save()}
      >
        {online ? t("maker.saveCount") : t("maker.saveCountOffline")}
      </Button>
      <div aria-live="polite" className="mt-3 min-h-7">
        {outcome?.kind === "saved" && (
          <p className="flex items-center gap-2 text-live-ink">
            <Check aria-hidden className="size-6 shrink-0" />
            {t("maker.saved")}
          </p>
        )}
        {outcome?.kind === "queued" && (
          <p className="flex items-center gap-2 text-warn-ink">
            <CloudUpload aria-hidden className="size-6 shrink-0" />
            {t("maker.queuedNote")}
          </p>
        )}
        {outcome?.kind === "nochange" && <p className="text-ink-muted">{t("maker.noChange")}</p>}
        {outcome?.kind === "failed" && (
          <p role="alert" className="flex items-start gap-2 text-danger">
            <AlertCircle aria-hidden className="mt-1 size-6 shrink-0" />
            {t("maker.saveFailed", { reason: outcome.reason })}
          </p>
        )}
      </div>
    </section>
  );
}
