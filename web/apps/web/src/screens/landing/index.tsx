import { useEffect, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  ArrowRight,
  Ban,
  Bot,
  Check,
  Languages,
  LockKeyhole,
  MessageSquareText,
  Mic,
  PhoneCall,
  PlayCircle,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import { getPublicClusters } from "../../api/endpoints";
import { Footer } from "../../components/Footer";
import { GuardResultCard } from "../../components/GuardResultCard";
import { LandingNav } from "./LandingNav";
import { CapacityCard } from "./CapacityCard";
import { ClusterSection } from "./ClusterSection";
import { DEV_AUTH_ENABLED } from "../../auth/session";

/** Real IVR prompts from voice/prompts.py (Kannada first). Shown as an example, not a live call. */
const CALL: { kn: string; en: string }[] = [
  {
    kn: "ಎಷ್ಟು ತುಣುಕುಗಳನ್ನು ಮಾಡಬಹುದು? ಸಂಖ್ಯೆಯನ್ನು ಹೇಳಿ, ಅಥವಾ ಒತ್ತಿ ನಂತರ ಹ್ಯಾಶ್ ಒತ್ತಿ.",
    en: "How many pieces can you make? Say the number, or type it and press hash.",
  },
  {
    kn: "ಒಂದು ತುಣುಕಿಗೆ ನೀವು ಒಪ್ಪುವ ಕನಿಷ್ಠ ಬೆಲೆ ಎಷ್ಟು ರೂಪಾಯಿ? ಒತ್ತಿ, ನಂತರ ಹ್ಯಾಶ್. ಇದು ನಿಮಗೆ ಮಾತ್ರ ಕಾಣುತ್ತದೆ.",
    en: "What is the least price per piece you accept, in rupees? Type it, then hash. Only you will see this.",
  },
  { kn: "ನೀವು ನಿರಾಕರಿಸಿದ್ದೀರಿ. ಯಾವುದೇ ದಂಡವಿಲ್ಲ.", en: "You declined. There is no penalty." },
];

function SectionHead({ id, eyebrow, title, children }: { id: string; eyebrow: string; title: string; children?: ReactNode }) {
  return (
    <div className="max-w-2xl">
      <p className="text-sm font-semibold text-ink-muted">{eyebrow}</p>
      <h2 id={id} className="mt-2 font-display text-h1 font-semibold text-brand">
        {title}
      </h2>
      {children && <p className="mt-4 text-body text-ink-muted">{children}</p>}
    </div>
  );
}

const Divider = () => <div aria-hidden className="lathe-divider" />;

export default function Landing() {
  const { t } = useTranslation();
  // Shares the cache with ClusterSection (same key); used for the capacity card's cluster name.
  const clusters = useQuery({ queryKey: ["public-clusters"], queryFn: ({ signal }) => getPublicClusters(signal), refetchInterval: 30_000 });

  useEffect(() => {
    document.title = t("landing.metaTitle");
  }, [t]);

  const steps = [
    { key: "ask", Icon: MessageSquareText },
    { key: "sign", Icon: PhoneCall },
    { key: "guard", Icon: ShieldCheck },
    { key: "paid", Icon: Wallet },
  ] as const;
  const signTerms = t("landing.how.steps.sign.terms").split("|");
  const makerPoints = [
    { key: "voice", Icon: Mic },
    { key: "kannada", Icon: Languages },
    { key: "private", Icon: LockKeyhole },
    { key: "penalty", Icon: Ban },
  ] as const;

  return (
    <div className="min-h-dvh overflow-x-clip bg-bg">
      <a href="#main" className="skip-link">
        {t("common.skip")}
      </a>
      <LandingNav />
      <main id="main" tabIndex={-1} className="outline-none">
        {/* Hero: 7/5 split */}
        <section
          aria-labelledby="hero-title"
          className="mx-auto grid max-w-6xl items-center gap-12 px-4 pb-12 pt-10 sm:px-6 md:pt-16 lg:grid-cols-12 lg:gap-16 lg:pb-16 lg:pt-20"
        >
          <div className="lg:col-span-7">
            <p className="text-sm font-semibold text-ink-muted">{t("landing.hero.eyebrow")}</p>
            <h1 id="hero-title" className="mt-4 font-display text-display font-semibold text-brand">
              {t("landing.hero.title")}
            </h1>
            <p className="mt-6 max-w-xl text-h3 text-ink">{t("landing.hero.sub")}</p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap">
              <Link
                to="/signin?next=/buyer/new"
                className="inline-flex h-13 items-center justify-center gap-2 rounded-md bg-brand px-6 font-semibold text-on-brand transition-colors duration-150 hover:bg-brand-hover"
              >
                {t("landing.hero.cta")}
                <ArrowRight aria-hidden className="size-5" />
              </Link>
              {DEV_AUTH_ENABLED && (
                <Link
                  to="/demo"
                  className="inline-flex h-13 items-center justify-center gap-2 rounded-md border border-line-strong bg-surface px-6 font-semibold text-brand transition-colors duration-150 hover:bg-brand-soft"
                >
                  <PlayCircle aria-hidden className="size-5" />
                  {t("landing.hero.secondary")}
                </Link>
              )}
            </div>
            <p className="mt-4 text-sm text-ink-muted">{t("landing.hero.note")}</p>
          </div>
          <div className="relative lg:col-span-5">
            <div
              aria-hidden
              className="lathe-rings pointer-events-none absolute left-1/2 top-1/2 w-[140%] max-w-[640px] -translate-x-1/2 -translate-y-1/2"
            />
            <CapacityCard clusterName={clusters.data?.find((c) => c.id === "channapatna")?.name ?? clusters.data?.[0]?.name} />
          </div>
        </section>

        <Divider />

        {/* How it works */}
        <section id="how" aria-labelledby="how-title" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-12 sm:px-6 lg:py-16">
          <SectionHead id="how-title" eyebrow={t("landing.how.eyebrow")} title={t("landing.how.title")} />
          <ol className="mt-12 grid gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2 lg:grid-cols-4">
            {steps.map(({ key, Icon }, i) => (
              <li key={key} className="flex flex-col bg-surface p-6">
                <div className="flex items-center justify-between">
                  <span className="font-display text-h1 font-semibold text-data tabular" aria-hidden>
                    {String(i + 1).padStart(2, "0")}
                  </span>
                  <span className="grid size-11 place-items-center rounded-full bg-brand-soft text-brand">
                    <Icon aria-hidden className="size-5" strokeWidth={1.75} />
                  </span>
                </div>
                <h3 className="mt-6 text-h3 font-semibold text-ink">
                  <span className="sr-only">{i + 1}. </span>
                  {t(`landing.how.steps.${key}.title`)}
                </h3>
                <p className="mt-2 text-sm text-ink-muted">{t(`landing.how.steps.${key}.body`)}</p>
                {key === "sign" && (
                  <ul className="mt-4 flex flex-wrap gap-2">
                    {signTerms.map((term) => (
                      <li key={term} className="rounded-full bg-surface-sunken px-3 py-1 text-xs font-semibold text-ink">
                        {term}
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ol>
        </section>

        <Divider />

        {/* Cluster map */}
        <section aria-labelledby="map-title" className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-16">
          <SectionHead id="map-title" eyebrow={t("landing.map.eyebrow")} title={t("landing.map.title")}>
            {t("landing.map.body")}
          </SectionHead>
          <div className="mt-10">
            <ClusterSection />
          </div>
        </section>

        <Divider />

        {/* AI talks. A rule-checker approves. */}
        <section aria-labelledby="explainer-title" className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-16">
          <SectionHead id="explainer-title" eyebrow={t("landing.explainer.eyebrow")} title={t("landing.explainer.title")} />
          <div className="mt-12 grid items-start gap-6 lg:grid-cols-2">
            <div className="rounded-lg bg-surface-sunken p-6 sm:p-8">
              <div className="flex items-center gap-3">
                <span className="grid size-11 place-items-center rounded-full bg-data-soft text-data">
                  <Bot aria-hidden className="size-5" strokeWidth={1.75} />
                </span>
                <h3 className="text-h3 font-semibold text-ink">{t("landing.explainer.ai.title")}</h3>
              </div>
              <p className="mt-4 font-semibold text-ink">{t("landing.explainer.ai.lede")}</p>
              <ul className="mt-4 space-y-3">
                {t("landing.explainer.ai.items")
                  .split("|")
                  .map((s) => (
                    <li key={s} className="flex gap-3 text-ink-muted">
                      <MessageSquareText aria-hidden className="mt-0.5 size-4 shrink-0 text-data" />
                      {s}
                    </li>
                  ))}
              </ul>
            </div>
            <div className="rounded-lg border border-line bg-surface p-6 shadow-sm sm:p-8">
              <div className="flex items-center gap-3">
                <span className="grid size-11 place-items-center rounded-full bg-brand-soft text-brand">
                  <ShieldCheck aria-hidden className="size-5" strokeWidth={1.75} />
                </span>
                <h3 className="text-h3 font-semibold text-ink">{t("landing.explainer.guard.title")}</h3>
              </div>
              <p className="mt-4 font-semibold text-ink">{t("landing.explainer.guard.lede")}</p>
              <ul className="mt-4 space-y-3">
                {t("landing.explainer.guard.items")
                  .split("|")
                  .map((s) => (
                    <li key={s} className="flex gap-3 text-ink-muted">
                      <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-live-ink" />
                      {s}
                    </li>
                  ))}
              </ul>
              <figure className="mt-8">
                <div className="mb-2 flex items-center gap-2">
                  <span className="rounded-full border border-line-strong px-2 py-0.5 text-xs font-semibold text-ink">
                    {t("landing.explainer.example")}
                  </span>
                  <figcaption className="text-xs text-ink-muted">{t("landing.explainer.exampleCaption")}</figcaption>
                </div>
                <GuardResultCard
                  view={{
                    status: "refused",
                    decision: "SHORT",
                    reason: "only 240 of 300 are signed for 2027-02-14",
                    body: <p className="text-sm text-ink-muted">{t("landing.explainer.exampleBody")}</p>,
                  }}
                />
              </figure>
            </div>
          </div>
        </section>

        <Divider />

        {/* Makers */}
        <section id="makers" aria-labelledby="makers-title" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-12 sm:px-6 lg:py-16">
          <div className="grid gap-12 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <SectionHead id="makers-title" eyebrow={t("landing.makers.eyebrow")} title={t("landing.makers.title")}>
                {t("landing.makers.body")}
              </SectionHead>
              <ul className="mt-10 grid gap-6 sm:grid-cols-2">
                {makerPoints.map(({ key, Icon }) => (
                  <li key={key}>
                    <Icon aria-hidden className="size-6 text-brand" strokeWidth={1.75} />
                    <h3 className="mt-3 font-semibold text-ink">{t(`landing.makers.points.${key}.title`)}</h3>
                    <p className="mt-1 text-sm text-ink-muted">{t(`landing.makers.points.${key}.body`)}</p>
                  </li>
                ))}
              </ul>
            </div>
            <figure className="rounded-lg border border-line bg-surface p-6 shadow-sm sm:p-8 lg:col-span-6">
              <div className="flex items-center gap-3">
                <span className="grid size-11 place-items-center rounded-full bg-brand text-on-brand">
                  <PhoneCall aria-hidden className="size-5" strokeWidth={1.75} />
                </span>
                <div>
                  <p className="font-semibold text-ink">{t("landing.makers.callTitle")}</p>
                  <figcaption className="text-sm text-ink-muted">{t("landing.makers.callCaption")}</figcaption>
                </div>
              </div>
              <ol className="mt-6 space-y-4">
                {CALL.map((l, i) => (
                  <li key={i} className="border-l-[3px] border-line-strong pl-4">
                    <p lang="kn" className="text-ink">
                      {l.kn}
                    </p>
                    <p lang="en" className="mt-1 text-sm text-ink-muted">
                      {l.en}
                    </p>
                  </li>
                ))}
              </ol>
              <p className="mt-6 text-xs text-ink-muted">{t("landing.makers.callNote")}</p>
            </figure>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
