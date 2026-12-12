import { useEffect, useMemo } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { BadgeCheck, Camera, FileQuestion, MessageSquareQuote, Mic, ScrollText, ShieldCheck, Users } from "lucide-react";
import { getPassport, passportQrUrl, passportVoiceUrl } from "../../api/endpoints";
import { ApiError } from "../../api/errors";
import { Wordmark } from "../../components/Wordmark";
import { LanguageSwitch } from "../../components/LanguageSwitch";
import { PhotoPlaceholder } from "../../components/PhotoPlaceholder";
import { StatusPill } from "../../components/StatusPill";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Loading, Skeleton } from "../../components/Skeleton";
import { cn } from "../../lib/cn";
import { day, num } from "../../lib/format";
import { Passport, clipIndex, type PassportMaker } from "./schema";
import { StoryPlayer } from "./StoryPlayer";

// ------------------------------------------------------------------ proof levels

const PROOF: Record<string, { icon: typeof BadgeCheck; cls: string }> = {
  "maker-stated": { icon: MessageSquareQuote, cls: "bg-surface-sunken text-ink-muted" },
  "ledger-recorded": { icon: ScrollText, cls: "bg-data-soft text-data" },
  "photo-checked": { icon: Camera, cls: "bg-brand-soft text-brand" },
  "credential-verified": { icon: BadgeCheck, cls: "bg-live-soft text-live-ink" },
};

function ProofChip({ level }: { level: string }) {
  const { t } = useTranslation();
  const p = PROOF[level];
  const Icon = p?.icon ?? FileQuestion;
  return (
    <span
      className={cn(
        "inline-flex h-6 shrink-0 self-start items-center sm:self-auto gap-1 rounded-full px-2 text-xs font-semibold",
        p?.cls ?? "border border-dashed border-line-strong text-ink-muted",
      )}
    >
      <Icon aria-hidden className="size-3.5" />
      {p ? t(`passport.proof.${level}`) : level}
    </span>
  );
}

// ------------------------------------------------------------------ chrome

function Header() {
  return (
    <header className="mx-auto flex h-16 max-w-[720px] items-center justify-between gap-4 px-4">
      <Wordmark />
      <LanguageSwitch />
    </header>
  );
}

function Section({ title, sub, children, id }: { title: string; sub?: string; children: React.ReactNode; id: string }) {
  return (
    <section aria-labelledby={id} className="mt-16">
      <h2 id={id} className="font-display text-h2 font-semibold text-brand">
        {title}
      </h2>
      {sub && <p className="mt-2 text-ink-muted">{sub}</p>}
      <div className="mt-6">{children}</div>
    </section>
  );
}

// ------------------------------------------------------------------ blocks

function Makers({ makers }: { makers: PassportMaker[] }) {
  const { t } = useTranslation();
  const named = makers.filter((m) => m.first_name);
  const unnamed = makers.length - named.length;
  return (
    <Section id="pp-makers" title={t("passport.makers.title")} sub={t("passport.makers.sub")}>
      {named.length > 0 ? (
        <ul aria-label={t("passport.makers.listLabel")} className="flex flex-wrap gap-3">
          {named.map((m) => (
            <li key={m.maker} className="flex items-center gap-3 rounded-full border border-line bg-surface py-1 pl-1 pr-4 shadow-sm">
              <span aria-hidden className="grid size-10 place-items-center rounded-full bg-brand-soft text-sm font-semibold text-ink">
                {m.first_name!.slice(0, 1).toUpperCase()}
              </span>
              <span>
                <span className="block font-semibold text-ink">{m.first_name}</span>
                <span className="block text-xs text-ink-muted">{m.maker}</span>
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-ink-muted">{t("passport.makers.noneNamed")}</p>
      )}
      {unnamed > 0 && named.length > 0 && (
        <p className="mt-4 text-sm text-ink-muted">
          <data value={unnamed} className="text-data">
            {num(unnamed)}
          </data>{" "}
          {t("passport.makers.unnamed", { count: unnamed })}
        </p>
      )}
    </Section>
  );
}

function Stories({ pid, makers }: { pid: string; makers: PassportMaker[] }) {
  const { t } = useTranslation();
  const withVoice = makers.filter((m) => m.voice_clip && clipIndex(m.voice_clip) != null);
  const textOnly = makers.filter((m) => m.story && !(m.voice_clip && clipIndex(m.voice_clip) != null));
  const label = (m: PassportMaker) => m.first_name ?? m.maker;
  return (
    <Section id="pp-story" title={t("passport.story.title")}>
      {withVoice.length === 0 && textOnly.length === 0 ? (
        <div className="flex items-start gap-4 rounded-lg bg-surface-sunken p-6">
          <span className="grid size-12 shrink-0 place-items-center rounded-full bg-surface text-brand">
            <Mic aria-hidden className="size-6" />
          </span>
          <div>
            <h3 className="text-h3 font-semibold text-ink">{t("passport.story.noneTitle")}</h3>
            <p className="mt-1 text-ink-muted">{t("passport.story.noneBody")}</p>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          {withVoice.map((m) => (
            <div key={m.maker}>
              <h3 className="mb-3 flex items-center gap-3 text-h3 font-semibold text-ink">
                {label(m)} <ProofChip level={m.story_proof ?? "maker-stated"} />
              </h3>
              <StoryPlayer url={passportVoiceUrl(pid, clipIndex(m.voice_clip!)!)} label={label(m)} subtitles={m.subtitles} />
            </div>
          ))}
          {textOnly.map((m) => (
            <figure key={m.maker} className="rounded-lg border border-line bg-surface p-6 shadow-sm">
              <figcaption className="flex items-center gap-3 text-h3 font-semibold text-ink">
                {label(m)} <ProofChip level={m.story_proof ?? "maker-stated"} />
              </figcaption>
              <blockquote lang="kn" className="mt-3 border-l-[3px] border-line-strong pl-4 text-ink">
                {m.story}
              </blockquote>
              <p className="mt-2 text-xs text-ink-muted">{t("passport.story.textOnly")}</p>
            </figure>
          ))}
        </div>
      )}
    </Section>
  );
}

type StageGroup = { stage: string; first: string; last: string; makers: number; proofs: string[] };

function groupStages(stages: Passport["stages"]): StageGroup[] {
  const map = new Map<string, { dates: string[]; makers: Set<string>; proofs: Set<string> }>();
  for (const s of stages) {
    const g = map.get(s.stage) ?? { dates: [], makers: new Set(), proofs: new Set() };
    g.dates.push(s.first_reported);
    g.makers.add(s.maker);
    g.proofs.add(s.proof);
    map.set(s.stage, g);
  }
  return [...map.entries()].map(([stage, g]) => {
    const d = [...g.dates].sort();
    return { stage, first: d[0], last: d[d.length - 1], makers: g.makers.size, proofs: [...g.proofs] };
  });
}

function Process({ stages }: { stages: Passport["stages"] }) {
  const { t, i18n } = useTranslation();
  const groups = groupStages(stages);
  return (
    <Section id="pp-process" title={t("passport.process.title")} sub={t("passport.process.sub")}>
      {groups.length === 0 ? (
        <p className="rounded-lg bg-surface-sunken p-6 text-ink-muted">{t("passport.process.empty")}</p>
      ) : (
        <ol className="relative space-y-6 border-l-2 border-line pl-6">
          {groups.map((g, i) => (
            <li key={g.stage} className="relative">
              <span
                aria-hidden
                className="absolute -left-[33px] top-1 grid size-4 place-items-center rounded-full border-2 border-brand bg-bg"
              >
                <span className="size-1.5 rounded-full bg-brand" />
              </span>
              <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <h3 className="text-h3 font-semibold text-ink">
                  <span className="sr-only">{t("passport.process.step", { n: i + 1 })} </span>
                  {t(`passport.stage.${g.stage}`, { defaultValue: g.stage })}
                </h3>
                <p className="text-sm text-ink-muted">
                  {t("passport.process.firstReported")}{" "}
                  <time dateTime={g.first} className="text-data">
                    {day(g.first, i18n.language)}
                  </time>
                  {g.last !== g.first && (
                    <>
                      {" – "}
                      <time dateTime={g.last} className="text-data">
                        {day(g.last, i18n.language)}
                      </time>
                    </>
                  )}
                </p>
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <p className="text-sm text-ink-muted">
                  <data value={g.makers} className="text-data">
                    {num(g.makers)}
                  </data>{" "}
                  {t("passport.process.makersReported", { count: g.makers })}
                </p>
                {g.proofs.map((p) => (
                  <ProofChip key={p} level={p} />
                ))}
              </div>
            </li>
          ))}
        </ol>
      )}
    </Section>
  );
}

function MadeTogether({ makers, stages }: { makers: number; stages: number }) {
  const { t } = useTranslation();
  return (
    <section aria-labelledby="pp-together" className="relative mt-16 overflow-hidden rounded-lg bg-surface-sunken p-6 sm:p-8">
      <div aria-hidden className="lathe-rings absolute -right-16 -top-16 w-64 sm:-right-8" />
      <h2 id="pp-together" className="relative font-display text-h2 font-semibold text-brand">
        {t("passport.together.title")}
      </h2>
      <dl className="relative mt-6 flex flex-wrap gap-x-12 gap-y-4">
        <div>
          <dt className="text-sm text-ink-muted">{t("passport.together.makers")}</dt>
          <dd className="text-h1 font-semibold text-data">
            <data value={makers}>{num(makers)}</data>
          </dd>
        </div>
        <div>
          <dt className="text-sm text-ink-muted">{t("passport.together.stages")}</dt>
          <dd className="text-h1 font-semibold text-data">
            <data value={stages}>{num(stages)}</data>
          </dd>
        </div>
      </dl>
      <p className="relative mt-4 max-w-[480px] text-sm text-ink-muted">{t("passport.together.body")}</p>
    </section>
  );
}

function Claims({ claims, levels }: { claims: Passport["claims"]; levels: string[] }) {
  const { t } = useTranslation();
  return (
    <Section id="pp-claims" title={t("passport.claims.title")} sub={t("passport.claims.sub")}>
      {claims.length === 0 ? (
        <p className="rounded-lg bg-surface-sunken p-6 text-ink-muted">{t("passport.claims.empty")}</p>
      ) : (
        <ul className="divide-y divide-line rounded-lg border border-line bg-surface shadow-sm">
          {claims.map((c, i) => (
            <li key={i} className="flex flex-col gap-2 p-4 sm:flex-row sm:items-center sm:justify-between sm:gap-4 sm:px-6">
              <span className="text-ink">{c.claim}</span>
              <ProofChip level={c.proof} />
            </li>
          ))}
        </ul>
      )}
      <div className="mt-6">
        <h3 className="text-sm font-semibold text-ink">{t("passport.legend.title")}</h3>
        <dl className="mt-3 grid gap-3 sm:grid-cols-2">
          {levels.map((l) => (
            <div key={l} className="flex flex-col items-start gap-1">
              <dt>
                <ProofChip level={l} />
              </dt>
              <dd className="text-sm text-ink-muted">{t(`passport.legend.${l}`, { defaultValue: "" })}</dd>
            </div>
          ))}
        </dl>
      </div>
    </Section>
  );
}

function Verification({ p }: { p: Passport }) {
  const { t } = useTranslation();
  return (
    <footer aria-labelledby="pp-verify" className="mt-16 border-t border-line pt-8">
      <h2 id="pp-verify" className="flex items-center gap-2 font-display text-h2 font-semibold text-brand">
        <ShieldCheck aria-hidden className="size-6" />
        {t("passport.verify.title")}
      </h2>
      <div className="mt-6 flex flex-col gap-6 sm:flex-row sm:items-start">
        <img
          src={passportQrUrl(p.passport_id)}
          alt={t("passport.verify.qrAlt", { id: p.passport_id })}
          width={144}
          height={144}
          className="size-36 shrink-0 rounded-md border border-line bg-surface p-2"
        />
        <div className="min-w-0">
          <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2 text-sm">
            <dt className="text-ink-muted">{t("passport.verify.id")}</dt>
            <dd className="break-all font-mono text-ink">{p.passport_id}</dd>
            <dt className="text-ink-muted">{t("passport.verify.events")}</dt>
            <dd>
              {p.audit ? (
                <data value={p.audit.events} className="text-data">
                  {num(p.audit.events)}
                </data>
              ) : (
                <span className="text-ink-muted">{t("passport.verify.noAudit")}</span>
              )}
            </dd>
            <dt className="text-ink-muted">{t("passport.verify.chainHead")}</dt>
            <dd className="break-all font-mono text-data">{p.audit?.chain_head ?? "—"}</dd>
          </dl>
          <p className="mt-4 text-sm text-ink">{t("passport.verify.note")}</p>
        </div>
      </div>
    </footer>
  );
}

// ------------------------------------------------------------------ page states

function PassportSkeleton() {
  const { t } = useTranslation();
  return (
    <Loading label={t("passport.loading")}>
      <Skeleton shape="block" className="aspect-video w-full" />
      <Skeleton shape="title" className="mt-8 h-10 w-3/4" />
      <Skeleton className="mt-4 w-1/3" />
      <Skeleton shape="title" className="mt-16 w-1/3" />
      <div className="mt-6 flex gap-3">
        {[0, 1, 2].map((i) => (
          <Skeleton key={i} shape="block" className="h-12 w-32 rounded-full" />
        ))}
      </div>
      <Skeleton shape="title" className="mt-16 w-1/3" />
      <Skeleton shape="block" className="mt-6 h-28 w-full" />
      <Skeleton shape="title" className="mt-16 w-2/5" />
      <div className="mt-6 space-y-6">
        {[0, 1, 2].map((i) => (
          <div key={i} className="space-y-2">
            <Skeleton className="h-6 w-1/4" />
            <Skeleton className="w-2/3" />
          </div>
        ))}
      </div>
    </Loading>
  );
}

function NotFound() {
  const { t } = useTranslation();
  return (
    <EmptyState
      icon={<FileQuestion aria-hidden />}
      title={<span className="font-display text-h2">{t("passport.notFound.title")}</span>}
      body={t("passport.notFound.body")}
      action={
        <Link
          to="/"
          className="inline-flex h-11 items-center rounded-md border border-line-strong bg-surface px-4 font-semibold text-brand hover:bg-brand-soft"
        >
          {t("common.home")}
        </Link>
      }
    />
  );
}

export default function PassportScreen() {
  const { passportId = "" } = useParams();
  const { t, i18n } = useTranslation();
  const q = useQuery({
    queryKey: ["passport", passportId],
    queryFn: async ({ signal }) => {
      const raw = await getPassport(passportId, signal);
      const r = Passport.safeParse(raw);
      if (!r.success) throw new ApiError("bad_response", 200, null, "The server sent an unexpected passport.");
      return r.data;
    },
    enabled: !!passportId,
    refetchOnWindowFocus: false,
  });
  const p = q.data;
  const notFound = q.error instanceof ApiError && q.error.kind === "not_found";

  useEffect(() => {
    const base = t("passport.docTitle");
    document.title = p?.craft ? `${p.craft} · ${base}` : base;
  }, [p?.craft, t]);

  const stageCount = useMemo(() => (p ? new Set(p.stages.map((s) => s.stage)).size : 0), [p]);

  return (
    <div className="min-h-dvh bg-bg">
      <Header />
      <main id="main" tabIndex={-1} className="mx-auto max-w-[720px] px-4 pb-24 pt-4 outline-none">
        {q.isPending ? (
          <PassportSkeleton />
        ) : notFound ? (
          <div className="py-16">
            <h1 className="sr-only">{t("passport.notFound.title")}</h1>
            <NotFound />
          </div>
        ) : q.isError ? (
          <div className="py-16">
            <h1 className="sr-only">{t("passport.docTitle")}</h1>
            <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("passport.error")} />
          </div>
        ) : p ? (
          <article>
            <PhotoPlaceholder label={t("passport.photo")} />
            <div className="mt-8">
              <p className="text-sm font-semibold text-ink-muted">{t("passport.eyebrow")}</p>
              <h1 className="mt-2 font-display text-h1 font-semibold text-brand">{p.craft ?? t("passport.unnamedCraft")}</h1>
              <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-ink-muted">
                <StatusPill state={p.state} />
                <span>
                  {t("passport.issued")}{" "}
                  <time dateTime={p.issued} className="text-data">
                    {day(p.issued, i18n.language)}
                  </time>
                </span>
              </div>
            </div>
            <Makers makers={p.makers} />
            <Stories pid={p.passport_id} makers={p.makers} />
            <Process stages={p.stages} />
            <MadeTogether makers={p.makers.length} stages={stageCount} />
            <Claims claims={p.claims} levels={p.proof_levels} />
            <Verification p={p} />
            <p className="mt-8 flex items-center gap-2 text-xs text-ink-muted">
              <Users aria-hidden className="size-4" />
              {t("passport.privacy")}
            </p>
          </article>
        ) : null}
      </main>
    </div>
  );
}
