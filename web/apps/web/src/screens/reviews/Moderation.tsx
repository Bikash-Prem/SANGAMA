import "./strings";
import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ArrowLeft, Check, EyeOff, History, MessageSquareWarning, ShieldCheck, X } from "lucide-react";
import { useAction } from "../../api/useAction";
import { AppShell } from "../../components/AppShell";
import { Button } from "../../components/Button";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Textarea } from "../../components/Field";
import { CardSkeleton } from "../../components/Skeleton";
import { API_BASE, authHeaders } from "../../api/client";
import { day } from "../../lib/format";
import { getHistory, getQueue, moderate, type Review } from "./api";
import { Stars } from "./Stars";

/** Photos of a held or hidden review are not public: fetch them with the moderator's sign-in. */
function AuthImage({ src, alt }: { src: string; alt: string }) {
  const q = useQuery({
    queryKey: ["reviews", "photo", src],
    queryFn: async () => {
      const r = await fetch(`${API_BASE}${src}`, { headers: authHeaders() });
      if (!r.ok) throw new Error(String(r.status));
      return URL.createObjectURL(await r.blob());
    },
    staleTime: Infinity,
    gcTime: Infinity,
  });
  return q.data ? (
    <img src={q.data} alt={alt} className="size-20 rounded-md object-cover" />
  ) : (
    <span role="img" aria-label={alt} className="block size-20 rounded-md bg-surface-sunken" />
  );
}

function History_({ id }: { id: string }) {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: ["reviews", "history", id], queryFn: ({ signal }) => getHistory(id, signal) });
  if (q.isPending) return <CardSkeleton lines={2} />;
  if (q.isError)
    return (
      <p role="alert" className="text-danger">
        {t("reviews.error")}
      </p>
    );
  if (!q.data.edits.length) return <p className="text-sm text-ink-muted">{t("reviews.mod.noEdits")}</p>;
  return (
    <ol className="space-y-2 text-sm">
      {q.data.edits.map((e) => (
        <li key={e.edited_at} className="rounded-md bg-surface-sunken p-2">
          <p className="text-ink-muted">
            {t("reviews.mod.was")} <time dateTime={e.edited_at}>{day(e.edited_at, i18n.language)}</time>
          </p>
          <Stars value={e.stars} size="sm" />
          <p className="whitespace-pre-line text-ink">{e.text}</p>
        </li>
      ))}
    </ol>
  );
}

function Item({ r }: { r: Review }) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [note, setNote] = useState("");
  const [showHistory, setShowHistory] = useState(false);
  const refresh = () => void qc.invalidateQueries({ queryKey: ["reviews", "queue"] });
  const act = useAction<"approve" | "hide" | "restore" | "dismiss", unknown>({
    run: (a, key) => moderate(r.id, a, note, key),
    onSuccess: refresh,
  });
  const held = r.status === "HELD";
  return (
    <li className="rounded-lg border border-line bg-surface p-4 shadow-sm">
      <p className="text-sm text-ink-muted">{r.product_title}</p>
      <div className="mt-1 flex flex-wrap items-center gap-3">
        <Stars value={r.stars} size="sm" />
        <span className="font-semibold">{r.label}</span>
        <span className="text-sm text-ink-muted">
          <time dateTime={r.created_at}>{day(r.created_at, i18n.language)}</time>
        </span>
      </div>
      <p className="mt-2 whitespace-pre-line text-ink">{r.text || t("reviews.mod.noText")}</p>
      {r.photos.length > 0 && (
        <ul className="mt-2 flex gap-2">
          {r.photos.map((p, i) => (
            <li key={p}>
              <AuthImage src={p.replace("/public", "")} alt={t("reviews.photoAlt", { n: i + 1, name: r.label })} />
            </li>
          ))}
        </ul>
      )}
      <p className="mt-2 flex items-start gap-2 text-sm text-warn-ink">
        <MessageSquareWarning aria-hidden className="mt-0.5 size-4 shrink-0" />
        {held ? `${t("reviews.mod.held")} ${r.hold_reason ?? ""}` : t("reviews.mod.reported", { count: r.reports ?? 0 })}
        {r.report_reasons?.length ? ` (${r.report_reasons.map((x) => t(`reviews.report.reason.${x}`, x)).join(", ")})` : ""}
      </p>
      <Textarea
        label={t("reviews.mod.note")}
        helper={t("reviews.mod.noteHelp")}
        maxLength={300}
        value={note}
        onChange={(e) => setNote(e.target.value)}
        className="mt-3"
      />
      <div className="mt-2 flex flex-wrap gap-2">
        {held && (
          <Button
            size="sm"
            icon={<Check aria-hidden className="size-4" />}
            pending={act.pending}
            pendingLabel={t("reviews.sending")}
            onClick={() => void act.run("approve")}
          >
            {t("reviews.mod.approve")}
          </Button>
        )}
        <Button
          size="sm"
          variant="danger"
          icon={<EyeOff aria-hidden className="size-4" />}
          pending={act.pending}
          pendingLabel={t("reviews.sending")}
          disabledReason={note.trim() ? null : t("reviews.mod.needNote")}
          onClick={() => void act.run("hide")}
        >
          {t("reviews.mod.hide")}
        </Button>
        {!held && (
          <Button
            size="sm"
            variant="secondary"
            icon={<X aria-hidden className="size-4" />}
            pending={act.pending}
            pendingLabel={t("reviews.sending")}
            onClick={() => void act.run("dismiss")}
          >
            {t("reviews.mod.dismiss")}
          </Button>
        )}
        <Button
          size="sm"
          variant="ghost"
          icon={<History aria-hidden className="size-4" />}
          aria-expanded={showHistory}
          onClick={() => setShowHistory(!showHistory)}
        >
          {t("reviews.mod.history")}
        </Button>
      </div>
      {showHistory && (
        <div className="mt-3">
          <History_ id={r.id} />
        </div>
      )}
      {act.error && (
        <p role="alert" className="mt-2 text-danger">
          {act.error.message}
        </p>
      )}
    </li>
  );
}

export default function Moderation() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["reviews", "queue"], queryFn: ({ signal }) => getQueue(signal), refetchInterval: 30_000 });
  return (
    <AppShell>
      <div className="mx-auto max-w-[760px] px-4 pb-10 pt-4">
        <Link to="/coordinator" className="inline-flex min-h-11 items-center gap-2 text-brand">
          <ArrowLeft aria-hidden className="size-5" />
          {t("reviews.mod.back")}
        </Link>
        <h1 className="mt-2 text-h2 font-semibold text-ink">{t("reviews.mod.title")}</h1>
        <p className="mt-1 text-ink-muted">{t("reviews.mod.lede")}</p>
        <div className="mt-4">
          {q.isPending ? (
            <CardSkeleton lines={3} />
          ) : q.isError ? (
            <ErrorState error={q.error} onRetry={() => void q.refetch()} />
          ) : q.data.length === 0 ? (
            <EmptyState icon={<ShieldCheck aria-hidden />} title={t("reviews.mod.emptyTitle")} body={t("reviews.mod.emptyBody")} />
          ) : (
            <ul className="space-y-4">
              {q.data.map((r) => (
                <Item key={r.id} r={r} />
              ))}
            </ul>
          )}
        </div>
      </div>
    </AppShell>
  );
}
