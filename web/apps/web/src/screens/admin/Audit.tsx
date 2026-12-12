import { useEffect, useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Flag as FlagIcon, Link2, Link2Off, Plus, ShieldCheck } from "lucide-react";
import { notify } from "../../api/query";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Input } from "../../components/Field";
import { Loading, Skeleton } from "../../components/Skeleton";
import { num } from "../../lib/format";
import { getFlags, putFlag, qk, verifyAudit, type Flag } from "./api";
import { ActionError, PageHeader, SectionTitle, Switch, TableSkeleton } from "./ui";

export function Audit() {
  const { t } = useTranslation();
  return (
    <>
      <PageHeader title={t("admin.audit.title")} sub={t("admin.audit.sub")} />
      <Verify />
      <div className="lathe-divider my-12" aria-hidden />
      <Flags />
    </>
  );
}

function Verify() {
  const { t } = useTranslation();
  const [asked, setAsked] = useState(false);
  const q = useQuery({ queryKey: qk.audit, queryFn: ({ signal }) => verifyAudit(signal), enabled: asked, staleTime: 0, gcTime: 0 });
  const run = () => (asked ? void q.refetch() : setAsked(true));
  const busy = q.isFetching;

  return (
    <section aria-labelledby="verify-h">
      <Card className="flex flex-col gap-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="max-w-xl">
            <h2 id="verify-h" className="font-display text-h2 font-semibold text-ink">
              {t("admin.audit.verifyTitle")}
            </h2>
            <p className="mt-1 text-sm text-ink-muted">{t("admin.audit.verifyBody")}</p>
          </div>
          <Button
            icon={<ShieldCheck aria-hidden className="size-4" />}
            pending={busy}
            pendingLabel={t("admin.audit.verifying")}
            onClick={run}
          >
            {asked ? t("admin.audit.verifyAgain") : t("admin.audit.verify")}
          </Button>
        </div>
        <div aria-live="polite">
          {!asked ? (
            <p className="rounded-md bg-surface-sunken px-4 py-3 text-sm text-ink-muted">{t("admin.audit.notRun")}</p>
          ) : q.isPending || (busy && !q.data) ? (
            <Loading label={t("admin.audit.verifying")}>
              <Skeleton shape="block" className="h-20" />
            </Loading>
          ) : q.isError ? (
            <ErrorState error={q.error} onRetry={() => void q.refetch()} />
          ) : q.data.ok ? (
            <div className="flex items-start gap-3 rounded-md bg-live-soft px-4 py-4 text-live-ink">
              <Link2 aria-hidden className="mt-0.5 size-5 shrink-0" />
              <div>
                <p className="font-semibold">{t("admin.audit.intact", { n: num(q.data.checked) })}</p>
                <p className="mt-1 text-sm">{t("admin.audit.noHead")}</p>
              </div>
            </div>
          ) : (
            <div role="alert" className="flex items-start gap-3 rounded-md bg-danger-soft px-4 py-4 text-danger">
              <Link2Off aria-hidden className="mt-0.5 size-5 shrink-0" />
              <div className="min-w-0">
                <p className="font-semibold">{t("admin.audit.broken", { seq: q.data.first_bad_seq ?? "—", n: num(q.data.checked) })}</p>
                <pre className="mt-2 font-mono text-sm break-words whitespace-pre-wrap">{q.data.reason || t("admin.audit.noReason")}</pre>
              </div>
            </div>
          )}
        </div>
      </Card>
    </section>
  );
}

function Flags() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: qk.flags, queryFn: ({ signal }) => getFlags(signal) });
  const entries = Object.entries(q.data ?? {}).sort(([a], [b]) => a.localeCompare(b));
  return (
    <section aria-labelledby="flags-h">
      <SectionTitle id="flags-h" sub={t("admin.flags.sub")}>
        {t("admin.flags.title")}
      </SectionTitle>
      {q.isPending ? (
        <TableSkeleton label={t("admin.loading")} cols={3} rows={2} />
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : (
        <div className="flex flex-col gap-4">
          {entries.length === 0 ? (
            <div className="rounded-lg border border-line bg-surface">
              <EmptyState
                rings={false}
                icon={<FlagIcon aria-hidden />}
                title={t("admin.flags.emptyTitle")}
                body={t("admin.flags.emptyBody")}
              />
            </div>
          ) : (
            <ul className="overflow-hidden rounded-lg border border-line bg-surface shadow-sm">
              {entries.map(([k, f]) => (
                <FlagRow key={k} flagKey={k} flag={f} />
              ))}
            </ul>
          )}
          <AddFlag existing={entries.map(([k]) => k)} />
        </div>
      )}
    </section>
  );
}

function FlagRow({ flagKey, flag }: { flagKey: string; flag: Flag }) {
  const { t } = useTranslation();
  const [rollout, setRollout] = useState(String(flag.rollout_pct));
  useEffect(() => setRollout(String(flag.rollout_pct)), [flag.rollout_pct]);
  const save = useAction<Flag, Flag>({
    run: (body, key) => putFlag(flagKey, body, key),
    invalidate: [qk.flags],
    onSuccess: (r) =>
      notify({
        tone: "success",
        text: t("admin.flags.saved", { key: flagKey, state: r.enabled ? t("admin.flags.on") : t("admin.flags.off"), pct: r.rollout_pct }),
      }),
  });
  const n = /^\d+$/.test(rollout.trim()) ? Number(rollout) : NaN;
  const rolloutErr = Number.isNaN(n) || n < 0 || n > 100 ? t("admin.flags.errRollout") : null;
  const dirty = !rolloutErr && n !== flag.rollout_pct;

  return (
    <li className="flex flex-col gap-3 border-b border-line px-4 py-4 last:border-b-0 sm:flex-row sm:items-center sm:gap-6">
      <div className="flex min-w-0 flex-1 items-center gap-3">
        <Switch
          checked={flag.enabled}
          disabled={save.pending}
          label={t("admin.flags.toggle", { key: flagKey })}
          onChange={(v) => void save.run({ enabled: v, rollout_pct: flag.rollout_pct })}
        />
        <div className="min-w-0">
          <p className="truncate font-mono text-sm font-semibold text-ink">{flagKey}</p>
          <p className="text-xs text-ink-muted">
            {flag.enabled ? t("admin.flags.onFor", { pct: flag.rollout_pct }) : t("admin.flags.offAll")}
          </p>
        </div>
      </div>
      <form
        className="flex items-end gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (!rolloutErr) void save.run({ enabled: flag.enabled, rollout_pct: n });
        }}
      >
        <Input
          className="w-32"
          label={t("admin.flags.rollout")}
          inputMode="numeric"
          suffix="%"
          value={rollout}
          onChange={(e) => setRollout(e.target.value)}
          error={rolloutErr ?? save.fieldErrors.rollout_pct ?? null}
        />
        <Button
          type="submit"
          variant="secondary"
          pending={save.pending}
          pendingLabel={t("admin.saving")}
          disabledReason={!dirty ? t("admin.flags.noChange") : null}
          className="mb-0"
        >
          {t("admin.save")}
        </Button>
      </form>
      {save.error && Object.keys(save.fieldErrors).length === 0 && <ActionError message={save.error.message} />}
    </li>
  );
}

function AddFlag({ existing }: { existing: string[] }) {
  const { t } = useTranslation();
  const [key, setKey] = useState("");
  const [touched, setTouched] = useState(false);
  const add = useAction<string>({
    run: (k, idem) => putFlag(k, { enabled: false, rollout_pct: 0 }, idem),
    invalidate: [qk.flags],
    onSuccess: (_r, k) => {
      notify({ tone: "success", text: t("admin.flags.added", { key: k }) });
      setKey("");
      setTouched(false);
    },
  });
  const k = key.trim();
  const err = !/^[a-z0-9][a-z0-9_.-]{1,59}$/.test(k) ? t("admin.flags.errKey") : existing.includes(k) ? t("admin.flags.errExists") : null;
  function submit(e: FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (!err) void add.run(k);
  }
  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-2 rounded-lg bg-surface-sunken p-4 sm:flex-row sm:items-start">
      <Input
        className="flex-1"
        label={t("admin.flags.newKey")}
        helper={t("admin.flags.newHelp")}
        value={key}
        onChange={(e) => setKey(e.target.value)}
        error={(touched ? err : null) ?? (add.error ? add.error.message : null)}
        inputClassName="font-mono"
        autoComplete="off"
      />
      <Button
        type="submit"
        variant="secondary"
        className="sm:mt-7"
        icon={<Plus aria-hidden className="size-4" />}
        pending={add.pending}
        pendingLabel={t("admin.saving")}
      >
        {t("admin.flags.add")}
      </Button>
    </form>
  );
}
