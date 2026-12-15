import { useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowLeft,
  CalendarDays,
  Check,
  CircleDot,
  Clock,
  FileSignature,
  Hammer,
  IndianRupee,
  Pause,
  Phone,
  Play,
  Radio,
  Store,
  Sun,
  Volume2,
  WifiOff,
  X,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { declineLine, approveLine, getContact, getMakerPending, withdrawLine } from "../../api/endpoints";
import { ApiError } from "../../api/errors";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { EmptyState } from "../../components/EmptyState";
import { Loading, Skeleton } from "../../components/Skeleton";
import { MakerBigButton } from "../../components/maker/MakerBigButton";
import { MakerCard } from "../../components/maker/MakerCard";
import { SpeakNumber } from "../../components/maker/SpeakNumber";
import { YesNoBar } from "../../components/maker/YesNoBar";
import { speak } from "../../components/maker/speech";
import { listAgreements } from "../orderMandate/pending";
import { num, rupees } from "../../lib/format";
import { day } from "./job";
import { CheckIn } from "./CheckIn";
import { CHECKIN_STATES, designName, lineSegment, toJob, type Job } from "./job";
import { useOutbox } from "./outbox";

type View = "home" | "decline" | "withdraw";
type Decided = { orderId: string; answer: "yes" | "no"; queued: boolean } | null;

function useSpeaker() {
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);
  const { i18n } = useTranslation();
  async function toggle(text: string) {
    if (playing) {
      speechSynthesis?.cancel();
      setPlaying(false);
      return;
    }
    setFailed(false);
    setPlaying(true);
    try {
      await speak(text, i18n.language === "kn" ? "kn" : "en");
    } catch {
      setFailed(true);
    } finally {
      setPlaying(false);
    }
  }
  return { playing, failed, toggle };
}

function StateLine({ job, answered }: { job: Job; answered: boolean }) {
  const { t } = useTranslation();
  if (job.awaiting && answered) return null;
  if (job.awaiting)
    return (
      <p className="inline-flex items-center gap-2 rounded-full bg-accent-soft px-3 py-1 text-ink">
        <Clock aria-hidden className="size-5" />
        {t("maker.state.awaiting")}
      </p>
    );
  const map: Record<string, { key: string; cls: string; Icon: typeof Check }> = {
    QUOTED: { key: "approved", cls: "bg-live-soft text-live-ink", Icon: Check },
    APPROVED: { key: "approved", cls: "bg-live-soft text-live-ink", Icon: Check },
    IN_PRODUCTION: { key: "production", cls: "bg-brand-soft text-brand", Icon: Hammer },
    QUALITY_CHECK: { key: "qc", cls: "bg-data-soft text-data", Icon: CircleDot },
    RE_PLANNING: { key: "replan", cls: "bg-warn-soft text-warn-ink", Icon: Clock },
  };
  const m = map[job.state];
  return (
    <p className={`inline-flex items-center gap-2 rounded-full px-3 py-1 ${m?.cls ?? "bg-surface-sunken text-ink"}`}>
      {m ? <m.Icon aria-hidden className="size-5" /> : <CircleDot aria-hidden className="size-5" />}
      {m ? t(`maker.state.${m.key}`) : t("maker.state.other", { state: job.state })}
    </p>
  );
}

function ConfirmScreen({
  title,
  lines,
  confirmLabel,
  confirmIcon,
  danger,
  pending,
  pendingLabel,
  disabledReason,
  error,
  onConfirm,
  onBack,
}: {
  title: string;
  lines: string[];
  confirmLabel: string;
  confirmIcon: React.ReactNode;
  danger?: boolean;
  pending: boolean;
  pendingLabel: string;
  disabledReason?: string | null;
  error?: string | null;
  onConfirm: () => void;
  onBack: () => void;
}) {
  const { t } = useTranslation();
  return (
    <section aria-labelledby="confirm-h" className="pt-6">
      <div className="lathe-rings mx-auto grid size-24 place-items-center text-brand">
        <AlertCircle aria-hidden className="size-12" />
      </div>
      <h1 id="confirm-h" tabIndex={-1} className="mt-4 text-center font-display text-h2 font-semibold text-ink">
        {title}
      </h1>
      <ul className="mt-4 space-y-2 text-center text-ink">
        {lines.map((l) => (
          <li key={l} className="flex items-center justify-center gap-2">
            <Check aria-hidden className="size-6 shrink-0 text-live-ink" />
            {l}
          </li>
        ))}
      </ul>
      <div className="mt-8 space-y-3">
        {disabledReason ? (
          <>
            <button
              type="button"
              aria-disabled="true"
              aria-describedby="confirm-reason"
              className="flex h-16 w-full cursor-not-allowed items-center justify-center gap-2 rounded-md border border-line bg-surface-sunken font-semibold text-ink-disabled"
            >
              <WifiOff aria-hidden className="size-6" />
              {confirmLabel}
            </button>
            <p id="confirm-reason" className="flex items-center justify-center gap-2 text-warn-ink">
              <WifiOff aria-hidden className="size-5" />
              {disabledReason}
            </p>
          </>
        ) : (
          <Button
            size="maker"
            variant={danger ? "danger" : "secondary"}
            icon={confirmIcon}
            pending={pending}
            pendingLabel={pendingLabel}
            onClick={onConfirm}
          >
            {confirmLabel}
          </Button>
        )}
        {error && (
          <p role="alert" className="flex items-start gap-2 text-danger">
            <AlertCircle aria-hidden className="mt-1 size-6 shrink-0" />
            {error}
          </p>
        )}
        <Button size="maker" variant="ghost" icon={<ArrowLeft aria-hidden className="size-6" />} onClick={onBack}>
          {t("maker.goBack")}
        </Button>
      </div>
    </section>
  );
}

function ContactCard({ makerId }: { makerId: string }) {
  const { t } = useTranslation();
  const q = useQuery({
    queryKey: ["maker", "contact", makerId],
    queryFn: ({ signal }) => getContact(makerId, signal),
    retry: (n, e) => n < 2 && !(e instanceof ApiError && e.kind === "not_found"),
    staleTime: 300_000,
  });
  if (q.isPending && q.fetchStatus !== "idle") return <Skeleton shape="block" className="h-[72px] w-full" />;
  if (q.data)
    return (
      <MakerCard
        icon={<Phone />}
        href={q.data.tel}
        label={t("maker.cards.call")}
        sub={
          <>
            <span className="block">{q.data.name}</span>
            <span className="block tabular-nums">{q.data.phone_masked}</span>
          </>
        }
      />
    );
  const noHelpline = q.error instanceof ApiError && q.error.kind === "not_found";
  return (
    <div className="flex min-h-[72px] items-center gap-4 rounded-lg border border-line bg-surface-sunken p-4">
      <span aria-hidden className="grid size-12 shrink-0 place-items-center rounded-full bg-surface text-ink-muted">
        <Phone className="size-8" />
      </span>
      <div className="min-w-0 flex-1">
        <p className="font-semibold text-ink">{t("maker.cards.call")}</p>
        <p className={noHelpline ? "text-ink-muted" : "text-danger"}>
          {noHelpline ? t("maker.cards.noHelpline") : t("maker.cards.contactError")}
        </p>
      </div>
      {!noHelpline && (
        <Button variant="secondary" size="md" onClick={() => void q.refetch()}>
          {t("maker.retry")}
        </Button>
      )}
    </div>
  );
}

export function MakerHome({ makerId }: { makerId: string }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { online, items, sendOrQueue } = useOutbox();
  const [view, setView] = useState<View>("home");
  const [decided, setDecided] = useState<Decided>(null);
  const [withdrawn, setWithdrawn] = useState<{ owed: number } | null>(null);
  const jobRef = useRef<HTMLHeadingElement>(null);
  const speaker = useSpeaker();

  const q = useQuery({
    queryKey: ["maker", "pending", makerId],
    queryFn: ({ signal }) => getMakerPending(makerId, signal),
    refetchInterval: 30_000,
  });

  const agreements = useQuery({
    queryKey: ["omandate", "waiting", makerId],
    queryFn: ({ signal }) => listAgreements(signal),
    refetchInterval: 30_000,
  });

  const lines = (q.data?.lines ?? []).map((r) => toJob(r, true)).filter((j): j is Job => !!j);
  const active = (q.data?.active ?? []).map((r) => toJob(r, false)).filter((j): j is Job => !!j);
  const job = lines[0] ?? active[0] ?? null;
  const more = lines.length + active.length - (job ? 1 : 0);
  // While an order agreement waits for her signature, signing it IS her answer: the server closes the plain yes route.
  const waitingAgreement = job ? agreements.data?.find((m) => m.order_id === job.orderId && m.status === "SENT") : undefined;
  const queuedForJob = job
    ? items.find((i) => i.path.includes(`/orders/${encodeURIComponent(job.orderId)}/`) && i.kind !== "checkin")
    : undefined;

  const answer = useAction<{ job: Job; yes: boolean }, "sent" | "queued">({
    run: ({ job: j, yes }, key) =>
      sendOrQueue({
        kind: yes ? "approve" : "decline",
        path: lineSegment(j.orderId, makerId, yes ? "approve" : "decline"),
        key,
        send: () => (yes ? approveLine(j.orderId, makerId, key) : declineLine(j.orderId, makerId, key)),
      }),
    invalidate: [["maker", "pending", makerId]],
    onSuccess: (r, { job: j, yes }) => {
      setDecided({ orderId: j.orderId, answer: yes ? "yes" : "no", queued: r === "queued" });
      setView("home");
    },
  });
  const [answering, setAnswering] = useState<"yes" | "no" | null>(null);
  async function send(yes: boolean) {
    if (!job) return;
    setAnswering(yes ? "yes" : "no");
    await answer.run({ job, yes });
    setAnswering(null);
  }

  const withdraw = useAction<Job, Record<string, unknown>>({
    run: (j, key) => withdrawLine(j.orderId, makerId, key),
    invalidate: [["maker"]],
    onSuccess: (r) => {
      setWithdrawn({ owed: typeof r.wip_owed_paise === "number" ? r.wip_owed_paise : 0 });
      setView("home");
    },
  });

  const spokenJob = job
    ? t("maker.spoken", { qty: num(job.qty, lang), date: day(job.deadline, lang), pay: rupees(job.unitPayPaise, lang) })
    : `${t("maker.emptyTitle")}. ${t("maker.emptyBody")}`;

  if (view === "decline" && job)
    return (
      <ConfirmScreen
        title={t("maker.declineTitle")}
        lines={[t("maker.declineSafe")]}
        confirmLabel={t("maker.declineConfirm")}
        confirmIcon={<X aria-hidden className="size-6" />}
        pending={answer.pending}
        pendingLabel={t("maker.sending")}
        error={answer.error ? t("maker.actionFailed", { reason: answer.error.message }) : null}
        onConfirm={() => void send(false)}
        onBack={() => setView("home")}
      />
    );
  if (view === "withdraw" && job)
    return (
      <ConfirmScreen
        title={t("maker.withdrawTitle")}
        lines={[t("maker.withdrawPaid"), t("maker.withdrawNoPenalty")]}
        confirmLabel={t("maker.withdrawConfirm")}
        confirmIcon={<X aria-hidden className="size-6" />}
        danger
        pending={withdraw.pending}
        pendingLabel={t("maker.withdrawing")}
        disabledReason={online ? null : t("maker.needsConnection")}
        error={withdraw.error ? t("maker.withdrawFailed", { reason: withdraw.error.message }) : null}
        onConfirm={() => void withdraw.run(job)}
        onBack={() => setView("home")}
      />
    );

  const showBar = !!job && job.awaiting && !waitingAgreement && !queuedForJob && !(decided && decided.orderId === job.orderId);

  return (
    <div className={showBar ? "pb-[160px]" : "pb-8"}>
      <section id="job" aria-labelledby="job-h" className="pt-4">
        <h1 ref={jobRef} id="job-h" tabIndex={-1} className="font-display text-h2 font-semibold text-ink">
          {t("maker.title")}
        </h1>

        {(decided || withdrawn) && (
          <div role="status" className="mt-3 space-y-1 rounded-md bg-surface p-3 shadow-sm">
            {decided && (
              <p className="flex items-center gap-2 text-ink">
                {decided.answer === "yes" ? (
                  <Check aria-hidden className="size-6 text-live-ink" />
                ) : (
                  <X aria-hidden className="size-6 text-ink-muted" />
                )}
                {decided.answer === "yes" ? t("maker.saidYes") : t("maker.saidNo")}
              </p>
            )}
            {decided?.queued && queuedForJob && <p className="text-warn-ink">{t("maker.queuedNote")}</p>}
            {withdrawn && (
              <>
                <p className="flex items-center gap-2 text-ink">
                  <Check aria-hidden className="size-6 text-live-ink" />
                  {t("maker.withdrawn")}
                </p>
                {withdrawn.owed > 0 && <p className="text-data">{t("maker.withdrawOwed", { amount: rupees(withdrawn.owed, lang) })}</p>}
              </>
            )}
          </div>
        )}

        {q.isPending && q.fetchStatus === "paused" ? (
          <p className="mt-6 flex items-center gap-3 rounded-md bg-warn-soft p-4 text-warn-ink">
            <WifiOff aria-hidden className="size-6 shrink-0" />
            {t("maker.offlineNoData")}
          </p>
        ) : q.isPending ? (
          <Loading label={t("maker.loading")} className="mt-4">
            <Skeleton className="h-8 w-48 rounded-full" />
            <Skeleton shape="circle" className="mx-auto mt-6 size-[120px]" />
            <Skeleton shape="block" className="mt-6 h-16 w-full" />
            <Skeleton shape="block" className="mt-4 h-16 w-full" />
          </Loading>
        ) : q.isError && !q.data ? (
          <div role="alert" className="mt-4 rounded-lg border border-line bg-surface p-4">
            <p className="flex items-center gap-2 font-semibold text-danger">
              <AlertCircle aria-hidden className="size-6" />
              {t("maker.errorTitle")}
            </p>
            <p className="mt-1 text-ink-muted">{t("maker.errorBody")}</p>
            {q.error instanceof ApiError && q.error.traceId && (
              <p className="mt-1 font-mono text-xs text-ink-muted">trace {q.error.traceId}</p>
            )}
            <Button size="maker" variant="secondary" className="mt-4" onClick={() => void q.refetch()}>
              {t("maker.retry")}
            </Button>
          </div>
        ) : !job ? (
          <EmptyState
            icon={<Sun aria-hidden />}
            title={t("maker.emptyTitle")}
            body={t("maker.emptyBody")}
            className="py-6"
            action={
              <Button
                size="maker"
                variant="primary"
                className="min-h-16 min-w-48"
                icon={speaker.playing ? <Pause aria-hidden className="size-6" /> : <Volume2 aria-hidden className="size-6" />}
                aria-pressed={speaker.playing}
                onClick={() => void speaker.toggle(spokenJob)}
              >
                {speaker.playing ? t("maker.stop") : t("maker.listen")}
              </Button>
            }
          />
        ) : (
          <>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <StateLine job={job} answered={!!queuedForJob || decided?.orderId === job.orderId} />
            </div>
            <div className="mt-5">
              <MakerBigButton
                icon={speaker.playing ? <Pause /> : <Play />}
                label={speaker.playing ? t("maker.stop") : t("maker.listen")}
                pressed={speaker.playing}
                onClick={() => void speaker.toggle(spokenJob)}
                sub={
                  speaker.failed ? (
                    <p role="status" className="text-danger">
                      {t("maker.soundFailed")}
                    </p>
                  ) : undefined
                }
              />
            </div>
            <dl className="mt-5 divide-y divide-line rounded-lg border border-line bg-surface px-4 shadow-sm">
              <div className="py-3">
                <dt className="text-ink-muted">
                  {t("maker.qtyLabel")} · {designName(job.designClass)}
                </dt>
                <dd>
                  <SpeakNumber
                    value={job.qty}
                    unit={t("maker.pieces")}
                    display={num(job.qty, lang)}
                    spoken={`${num(job.qty, lang)} ${t("maker.pieces")}`}
                  />
                </dd>
              </div>
              <div className="py-3">
                <dt className="text-ink-muted">{t("maker.payLabel")}</dt>
                <dd>
                  <SpeakNumber
                    value={job.unitPayPaise / 100}
                    unit={t("maker.perPiece")}
                    display={rupees(job.unitPayPaise, lang)}
                    spoken={`${t("maker.perPiece")} ${rupees(job.unitPayPaise, lang)}`}
                  />
                </dd>
              </div>
              <div className="flex items-center gap-3 py-4">
                <CalendarDays aria-hidden className="size-8 shrink-0 text-brand" />
                <dt className="text-ink-muted">{t("maker.deadlineLabel")}</dt>
                <dd className="ml-auto font-semibold tabular-nums text-data">
                  <time dateTime={job.deadline}>{day(job.deadline, lang)}</time>
                </dd>
              </div>
            </dl>
            {waitingAgreement && job?.awaiting && (
              <div className="mt-5">
                <MakerCard
                  icon={<FileSignature />}
                  label={t("maker.agreement.open")}
                  sub={t("maker.agreement.sub")}
                  to={`/maker/agreements/${waitingAgreement.id}`}
                />
              </div>
            )}
            {showBar && (
              <p id="question" className="mt-5 text-center font-display text-h3 font-semibold text-ink">
                {t("maker.question")}
              </p>
            )}
            {more > 0 && <p className="mt-2 text-ink-muted">{t("maker.moreJobs", { count: more })}</p>}

            {queuedForJob && !decided && (
              <p className="mt-4 flex items-center gap-2 rounded-md bg-warn-soft p-3 text-warn-ink">
                <WifiOff aria-hidden className="size-6 shrink-0" />
                {t("maker.queuedNote")}
              </p>
            )}
            {answer.error && view === "home" && (
              <p role="alert" className="mt-4 flex items-start gap-2 text-danger">
                <AlertCircle aria-hidden className="mt-1 size-6 shrink-0" />
                {t("maker.actionFailed", { reason: answer.error.message })}
              </p>
            )}

            {!job.awaiting && CHECKIN_STATES.includes(job.state) && job.stages.length > 0 && (
              <CheckIn key={job.orderId} job={job} makerId={makerId} />
            )}

            {!job.awaiting && (
              <div className="mt-6">
                <Button
                  size="maker"
                  variant="ghost"
                  className="border border-line-strong text-danger"
                  icon={<X aria-hidden className="size-6" />}
                  onClick={() => setView("withdraw")}
                >
                  {t("maker.withdraw")}
                </Button>
                {!online && (
                  <p className="mt-2 flex items-center gap-2 text-warn-ink">
                    <WifiOff aria-hidden className="size-5" />
                    {t("maker.needsConnection")}
                  </p>
                )}
              </div>
            )}
          </>
        )}
      </section>

      <nav aria-labelledby="menu-h" className="mt-8">
        <h2 id="menu-h" className="sr-only">
          {t("maker.menu")}
        </h2>
        <ul className="space-y-3">
          <li>
            <MakerCard icon={<IndianRupee />} label={t("maker.cards.earnings")} to="/maker/earnings" />
          </li>
          <li>
            <MakerCard icon={<Radio />} label={t("maker.cards.radio")} sub={t("maker.cards.radioSub")} to="/maker/radio" />
          </li>
          <li>
            <MakerCard icon={<Store />} label={t("maker.cards.shop")} sub={t("maker.cards.shopSub")} to="/seller/shop" />
          </li>
          <li>
            <MakerCard
              icon={<FileSignature />}
              label={t("maker.cards.agreements")}
              sub={t("maker.cards.agreementsSub")}
              to="/maker/agreements"
            />
          </li>
          <li>
            <MakerCard icon={<FileSignature />} label={t("maker.cards.mandate")} sub={t("maker.cards.mandateSub")} to="/maker/mandate" />
          </li>
          <li>
            <MakerCard icon={<Store />} label={t("maker.cards.sell")} to="/sell" />
          </li>
          <li>
            <ContactCard makerId={makerId} />
          </li>
        </ul>
      </nav>

      {showBar && job && (
        <YesNoBar
          label={t("maker.question")}
          yes={t("maker.yes")}
          no={t("maker.no")}
          pending={answering === "yes" && answer.pending ? "yes" : null}
          onYes={() => void send(true)}
          onNo={() => {
            answer.reset();
            setView("decline");
          }}
        />
      )}
    </div>
  );
}
