import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { CheckCircle2, ChevronDown, Circle, Loader2, Play, PlayCircle, RotateCcw, Server, Square, XCircle } from "lucide-react";
import { getMeta } from "../../api/endpoints";
import { DEMO_STEPS, type DemoStep } from "../../api/schemas";
import { DEV_ACTORS, DEV_AUTH_ENABLED, DevAuthProvider, session, useSession } from "../../auth/session";
import { Button } from "../../components/Button";
import { Banner } from "../../components/Banner";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Footer } from "../../components/Footer";
import { LanguageSwitch } from "../../components/LanguageSwitch";
import { Skeleton } from "../../components/Skeleton";
import { SyntheticBadge } from "../../components/SyntheticBadge";
import { Wordmark } from "../../components/Wordmark";
import { cn } from "../../lib/cn";
import { num } from "../../lib/format";
import { StepBody, StepFailure, StepFrame } from "./StepCards";
import { useDemoRunner, type StepStatus } from "./useDemoRunner";

// Workaround (filed in design/shared-requests.md): Button's cn() lets tailwind-merge drop
// `text-on-brand` / `text-on-danger` because `text-body` sits in the same group, so filled
// buttons render dark ink on rust. Passing the colour last restores it.
const ON_FILL = { primary: "text-on-brand", danger: "text-on-danger" } as const;

const RUN_ROLES = new Set(["coordinator", "admin"]);

function subscribeOnline(cb: () => void) {
  window.addEventListener("online", cb);
  window.addEventListener("offline", cb);
  return () => {
    window.removeEventListener("online", cb);
    window.removeEventListener("offline", cb);
  };
}
const useOnline = () => useSyncExternalStore(subscribeOnline, () => navigator.onLine);

function Chrome({ children }: { children: React.ReactNode }) {
  const { t } = useTranslation();
  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#main" className="skip-link">
        {t("common.skip")}
      </a>
      <header className="border-b border-line bg-bg">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Wordmark />
          <LanguageSwitch />
        </div>
      </header>
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 sm:py-12">
        {children}
      </main>
      <Footer />
    </div>
  );
}

function PageHead() {
  const { t } = useTranslation();
  return (
    <div>
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="font-display text-h1 font-semibold text-brand">{t("demo.title")}</h1>
        <SyntheticBadge />
      </div>
      <p className="mt-2 max-w-2xl text-ink-muted">{t("demo.honesty")}</p>
    </div>
  );
}

const STATUS_ICON: Record<StepStatus, { Icon: typeof Circle; cls: string }> = {
  pending: { Icon: Circle, cls: "text-ink-disabled" },
  running: { Icon: Loader2, cls: "animate-spin text-brand motion-reduce:animate-none" },
  done: { Icon: CheckCircle2, cls: "text-live-ink" },
  failed: { Icon: XCircle, cls: "text-danger" },
};

function Runner() {
  const { t, i18n } = useTranslation();
  const online = useOnline();
  const meta = useQuery({ queryKey: ["meta"], queryFn: ({ signal }) => getMeta(signal) });
  const [said, setSaid] = useState("");
  const [stepsOpen, setStepsOpen] = useState(false);
  const announce = useCallback((s: string) => setSaid(s), []);
  const label = useCallback((s: DemoStep) => t(`demo.steps.${s}`), [t]);
  const run = useDemoRunner(announce, label);
  const doneCount = DEMO_STEPS.filter((s) => run.steps[s].status === "done").length;
  const allDone = doneCount === DEMO_STEPS.length;
  const lastRef = useRef<HTMLDivElement>(null);
  const shown = DEMO_STEPS.filter((s) => run.steps[s].status !== "pending");

  // Keep the newest result in view while Run all works through the list.
  useEffect(() => {
    if (run.running)
      lastRef.current?.scrollIntoView({
        block: "nearest",
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
      });
  }, [shown.length, run.running]);

  const offlineReason = online ? null : t("demo.offlineReason");
  const busy = run.running || run.resetting;
  const firstRun = !run.seeded;
  const stepBlocked = offlineReason ?? (allDone ? t("demo.allDoneReason") : busy ? t("demo.busyReason") : null);
  const resetBlocked = offlineReason ?? (run.running ? t("demo.busyReason") : null);

  return (
    <>
      <p className="sr-only" role="status" aria-live="polite">
        {said}
      </p>
      {!online && (
        <Banner variant="offline" className="mt-6">
          {t("demo.offline")}
        </Banner>
      )}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Button
          icon={<Play aria-hidden className="size-4" />}
          onClick={() => void run.runStep()}
          disabledReason={stepBlocked}
          className={stepBlocked ? undefined : ON_FILL.primary}
        >
          {t("demo.runStep")}
        </Button>
        {run.running ? (
          <Button
            variant="danger"
            icon={<Square aria-hidden className="size-4" />}
            onClick={run.stop}
            disabledReason={run.stopping ? t("demo.stoppingReason") : null}
            className={run.stopping ? undefined : ON_FILL.danger}
          >
            {run.stopping ? t("demo.stopping") : t("demo.stop")}
          </Button>
        ) : (
          <Button
            variant="secondary"
            icon={<PlayCircle aria-hidden className="size-4" />}
            onClick={() => void run.runAll()}
            disabledReason={offlineReason ?? (allDone ? t("demo.allDoneReason") : run.resetting ? t("demo.busyReason") : null)}
          >
            {t("demo.runAll")}
          </Button>
        )}
        <Button
          variant={allDone ? "primary" : "ghost"}
          icon={<RotateCcw aria-hidden className="size-4" />}
          onClick={() => void run.reset()}
          pending={run.resetting}
          pendingLabel={t("demo.resetting")}
          disabledReason={resetBlocked}
          className={allDone && !resetBlocked ? ON_FILL.primary : undefined}
        >
          {t("demo.reset")}
        </Button>
        <p className="w-full text-sm text-ink-muted sm:ml-auto sm:w-auto">
          {firstRun
            ? t("demo.firstRunHint")
            : t("demo.progress", { done: num(doneCount, i18n.language), total: num(DEMO_STEPS.length, i18n.language) })}
        </p>
      </div>

      {run.seeded && (
        <p className="mt-4 text-sm text-ink-muted">
          {t("demo.seeded", { makers: num(run.seeded.makers, i18n.language), mandates: num(run.seeded.mandates, i18n.language) })}
          {run.seeded.buyer_login && (
            <>
              {" "}
              {t("demo.buyerLogin")} <span className="font-mono text-xs text-ink">{run.seeded.buyer_login}</span>
            </>
          )}
        </p>
      )}

      <div className="lathe-divider mt-8 h-6" aria-hidden />

      <div className="mt-6 grid gap-8 lg:grid-cols-[280px_1fr] lg:items-start">
        <nav aria-labelledby="demo-steps-h" className="lg:sticky lg:top-24 lg:self-start">
          <h2 id="demo-steps-h" className="font-display text-h3 font-semibold text-ink">
            <span className="hidden lg:block">{t("demo.stepsHeading")}</span>
            <button
              type="button"
              aria-expanded={stepsOpen}
              aria-controls="demo-steps-list"
              onClick={() => setStepsOpen((v) => !v)}
              className="flex min-h-11 w-full items-center justify-between gap-2 text-left lg:hidden"
            >
              <span>{t("demo.stepsHeading")}</span>
              <span className="flex items-center gap-2 text-sm font-normal text-ink-muted">
                {t("demo.progress", { done: num(doneCount, i18n.language), total: num(DEMO_STEPS.length, i18n.language) })}
                <ChevronDown aria-hidden className={cn("size-4 transition-transform duration-150", stepsOpen && "rotate-180")} />
              </span>
            </button>
          </h2>
          <ol id="demo-steps-list" className={cn("mt-3 space-y-0.5", !stepsOpen && "hidden lg:block")}>
            {DEMO_STEPS.map((s, i) => {
              const st = run.steps[s].status;
              const { Icon, cls } = STATUS_ICON[st];
              return (
                <li
                  key={s}
                  className={cn(
                    "flex min-h-11 items-center gap-3 rounded-md px-2",
                    st === "running" && "bg-brand-soft",
                    st === "failed" && "bg-danger-soft",
                  )}
                >
                  <span aria-hidden className="w-5 text-right text-xs tabular-nums text-ink-muted">
                    {i + 1}
                  </span>
                  <Icon aria-hidden className={cn("size-4 shrink-0", cls)} />
                  <span className={cn("min-w-0 flex-1 text-sm", st === "pending" ? "text-ink-muted" : "text-ink")}>{label(s)}</span>
                  <span
                    className={cn(
                      "text-xs",
                      st === "failed" ? "font-semibold text-danger" : st === "done" ? "text-live-ink" : "text-ink-muted",
                    )}
                  >
                    {t(`demo.status.${st}`)}
                  </span>
                </li>
              );
            })}
          </ol>
        </nav>

        <section aria-labelledby="demo-results-h" className="min-w-0">
          <h2 id="demo-results-h" className="font-display text-h3 font-semibold text-ink">
            {t("demo.resultsHeading")}
          </h2>
          {run.resetError ? (
            <ErrorState error={run.resetError} title={t("demo.resetFailed")} onRetry={() => void run.reset()} />
          ) : run.resetting ? (
            <div aria-busy="true" className="mt-4 space-y-4">
              <span className="sr-only">{t("demo.resetting")}</span>
              <Skeleton shape="block" className="h-40" />
              <Skeleton shape="block" className="h-24" />
            </div>
          ) : shown.length === 0 ? (
            <EmptyState icon={<PlayCircle aria-hidden />} title={t("demo.empty.title")} body={t("demo.empty.body")} className="mt-2" />
          ) : (
            <div className="mt-4 space-y-6">
              {shown.map((s, idx) => {
                const st = run.steps[s];
                const n = DEMO_STEPS.indexOf(s) + 1;
                return (
                  <div key={s} ref={idx === shown.length - 1 ? lastRef : undefined}>
                    <StepFrame
                      n={n}
                      title={label(s)}
                      orderId={st.result?.order_id}
                      tone={st.status === "failed" ? "danger" : s === "withdrawal" ? "warn" : "plain"}
                    >
                      {st.status === "running" ? (
                        <div aria-busy="true" className="space-y-3">
                          <p className="flex items-center gap-2 text-sm text-ink-muted">
                            <Loader2 aria-hidden className="size-4 animate-spin motion-reduce:animate-none" />
                            {t("demo.running")}
                          </p>
                          <Skeleton shape="title" />
                          <Skeleton className="w-4/5" />
                          <Skeleton className="w-3/5" />
                        </div>
                      ) : st.status === "failed" && st.error ? (
                        <StepFailure error={st.error} onRetry={() => void run.retry(s)} retrying={run.running} />
                      ) : st.result ? (
                        <StepBody step={s} result={st.result} payments={meta.data?.payments} />
                      ) : null}
                    </StepFrame>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </>
  );
}

export default function DemoScreen() {
  const { t } = useTranslation();
  const provider = useSession((s) => s.provider);
  const meta = useQuery({ queryKey: ["meta"], queryFn: ({ signal }) => getMeta(signal) });
  const devOn = DEV_AUTH_ENABLED && !!meta.data?.dev_sign_in;

  // A public page: with no session, sign in the dev coordinator, but only on a development server.
  useEffect(() => {
    if (!provider && devOn) session.getState().signIn(new DevAuthProvider("coordinator", DEV_ACTORS.coordinator));
  }, [provider, devOn]);

  useEffect(() => {
    document.title = `${t("demo.title")} · SANGAMA`;
  }, [t]);

  let body: React.ReactNode;
  if (meta.isPending) {
    body = (
      <div aria-busy="true" className="mt-6 space-y-4">
        <span className="sr-only">{t("common.loading")}</span>
        <div className="flex gap-3">
          <Skeleton shape="block" className="h-11 w-32" />
          <Skeleton shape="block" className="h-11 w-28" />
        </div>
        <div className="grid gap-8 lg:grid-cols-[280px_1fr]">
          <div className="space-y-2">
            {DEMO_STEPS.map((s) => (
              <Skeleton key={s} className="h-8" />
            ))}
          </div>
          <Skeleton shape="block" className="h-64" />
        </div>
      </div>
    );
  } else if (meta.isError) {
    body = <ErrorState error={meta.error} onRetry={() => void meta.refetch()} />;
  } else if (provider && RUN_ROLES.has(provider.role)) {
    body = <Runner />;
  } else if (provider && devOn) {
    body = (
      <Banner
        variant="state-changed"
        className="mt-6"
        action={
          <Button
            size="sm"
            variant="secondary"
            onClick={() => session.getState().signIn(new DevAuthProvider("coordinator", DEV_ACTORS.coordinator))}
          >
            {t("demo.switch")}
          </Button>
        }
      >
        {t("demo.wrongRole", { role: provider.role })}
      </Banner>
    );
  } else if (!devOn) {
    body = (
      <EmptyState
        icon={<Server aria-hidden />}
        title={t("demo.noDev.title")}
        body={t("demo.noDev.body")}
        action={
          <Link
            to="/"
            className="inline-flex h-11 items-center rounded-md border border-line-strong bg-surface px-4 font-semibold text-brand hover:bg-brand-soft"
          >
            {t("demo.noDev.home")}
          </Link>
        }
      />
    );
  } else {
    body = (
      <p role="status" className="mt-6 text-ink-muted">
        {t("demo.signingIn")}
      </p>
    );
  }

  return (
    <Chrome>
      <PageHead />
      {body}
    </Chrome>
  );
}
