import "./styles.css";

import {
  Button,
  Icon,
  type IconName,
  ErrorState,
  I18nProvider,
  LanguageToggle,
  Loading,
  NumberPad,
  OfflineBanner,
  SpeakButton,
  api,
  day,
  getIdentity,
  rupees,
  setIdentity,
  useI18n,
} from "@sangama/ds";
import { StrictMode, useCallback, useEffect, useState, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { dicts, IVR_NUMBER } from "./i18n";
import { flush, installFlushers, queued, send } from "./outbox";

type Screen = { name: "home" } | { name: "work" } | { name: "progress" } | { name: "market" } | { name: "done"; msg: string };

function useMakerId(): string | null {
  const id = getIdentity();
  return id?.kind === "dev" ? id.actorId : id?.kind === "token" ? ((id as any).makerId ?? null) : null;
}

/** One action per screen. Every screen has a Listen button that reads it aloud. */
function Frame({ title, say, children, onBack }: { title: string; say: string; children: ReactNode; onBack?: () => void }) {
  const { t, lang, setLang } = useI18n();
  const [n, setN] = useState(0);
  useEffect(() => {
    queued()
      .then(setN)
      .catch(() => setN(0));
  }, [title]);
  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col bg-cream">
      <OfflineBanner message={t("offline")} queued={n} />
      <header className="flex items-center gap-3 bg-rust px-4 pt-5 pb-6 text-cream">
        {onBack ? (
          <button
            type="button"
            onClick={onBack}
            aria-label={t("back")}
            className="flex min-h-[var(--size-touch)] min-w-[var(--size-touch)] items-center justify-center rounded-full bg-white/15"
          >
            <Icon name="back" size={26} />
          </button>
        ) : (
          <span aria-hidden="true" className="flex h-12 w-12 items-center justify-center rounded-full bg-white/15">
            <Icon name="hand" size={26} />
          </span>
        )}
        <h1 className="flex-1 font-display text-2xl leading-tight font-bold">{title}</h1>
        <SpeakButton text={say} lang={lang} label={t("listen")} />
      </header>
      <main className="-mt-3 flex flex-1 flex-col gap-4 rounded-t-2xl bg-cream p-4">{children}</main>
      <footer className="flex flex-col gap-3 p-4">
        <a
          href={`tel:${IVR_NUMBER.replace(/D/g, "")}`}
          className="flex items-center gap-3 rounded-[var(--radius-control)] border-2 border-navy/20 bg-white px-4 py-3 text-navy no-underline"
        >
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-navy text-cream">
            <Icon name="phone" />
          </span>
          <span className="text-base leading-snug">
            {t("nodata")} <strong className="whitespace-nowrap">{IVR_NUMBER}</strong>
          </span>
        </a>
        <LanguageToggle lang={lang} onChange={setLang} labels={{ kn: "ಕನ್ನಡ", en: "English", group: "Language" }} />
      </footer>
    </div>
  );
}

const Tile = ({
  icon,
  label,
  note,
  onClick,
  tone = "plain",
}: {
  icon: IconName;
  label: string;
  note?: string;
  onClick: () => void;
  tone?: "plain" | "attention";
}) => (
  <button
    type="button"
    onClick={onClick}
    className="flex min-h-28 items-center gap-4 rounded-2xl border-2 border-navy/15 bg-white px-4 text-left active:bg-cream-deep"
  >
    <span
      aria-hidden="true"
      className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl ${tone === "attention" ? "bg-rust text-cream" : "bg-cream-deep text-navy"}`}
    >
      <Icon name={icon} size={34} />
    </span>
    <span className="flex min-w-0 flex-1 flex-col">
      <span className="font-display text-xl leading-snug font-bold break-words">{label}</span>
      {note ? (
        <span className="mt-1 inline-flex self-start rounded-full bg-orange px-3 py-0.5 text-base font-semibold text-navy">{note}</span>
      ) : null}
    </span>
    <Icon name="arrow" size={22} className="shrink-0 text-navy-soft" />
  </button>
);

function Home({ go, pending }: { go: (s: Screen) => void; pending: number }) {
  const { t } = useI18n();
  return (
    <Frame title={t("home.title")} say={t("home.say", { n: pending })}>
      <Tile
        icon="work"
        tone={pending ? "attention" : "plain"}
        label={t("home.work")}
        note={pending ? t("home.waiting", { n: pending }) : undefined}
        onClick={() => go({ name: "work" })}
      />
      <Tile icon="layers" label={t("home.progress")} onClick={() => go({ name: "progress" })} />
      <Tile icon="scale" label={t("home.market")} onClick={() => go({ name: "market" })} />
    </Frame>
  );
}

function Work({ maker, data, go, reload }: { maker: string; data: any; go: (s: Screen) => void; reload: () => void }) {
  const { t, lang } = useI18n();
  const [err, setErr] = useState<string | null>(null);
  const line = data?.lines?.[0];
  if (!line)
    return (
      <Frame title={t("approve.title")} say={t("approve.none")} onBack={() => go({ name: "home" })}>
        <p className="text-xl">{t("approve.none")}</p>
      </Frame>
    );
  const detail = t("approve.detail", {
    qty: line.qty,
    date: day(line.deadline, lang),
    pay: rupees(line.unit_pay_paise, { decimals: true, lang }),
  });
  const decide = async (yes: boolean) => {
    try {
      await api("POST", `/v1/orders/${line.order_id}/makers/${maker}/${yes ? "approve" : "decline"}`);
      reload();
      go({ name: "done", msg: t(yes ? "approve.done" : "approve.declined") });
    } catch {
      setErr(t("error"));
    }
  };
  return (
    <Frame title={t("approve.title")} say={detail} onBack={() => go({ name: "home" })}>
      <p className="font-display text-4xl font-bold leading-tight">
        {line.qty} <span className="text-2xl">{t("pieces")}</span>
      </p>
      <p className="text-2xl">{detail}</p>
      {err ? <ErrorState title={err} /> : null}
      <Button size="maker" onClick={() => decide(true)}>
        {t("approve.yes")}
      </Button>
      <Button size="maker" variant="secondary" onClick={() => decide(false)}>
        {t("approve.no")}
      </Button>
    </Frame>
  );
}

function Progress({ maker, data, go }: { maker: string; data: any; go: (s: Screen) => void }) {
  const { t, lang } = useI18n();
  const order = data?.active?.find((a: any) => ["IN_PRODUCTION", "QUALITY_CHECK", "RE_PLANNING"].includes(a.state));
  const [i, setI] = useState(0);
  const [counts, setCounts] = useState<Record<string, number>>({});
  if (!order)
    return (
      <Frame title={t("home.progress")} say={t("progress.none")} onBack={() => go({ name: "home" })}>
        <p className="text-xl">{t("progress.none")}</p>
      </Frame>
    );
  const stage: string = order.stages[i];
  const q = t("progress.stage", { stage });
  return (
    <Frame title={t("home.progress")} say={q} onBack={() => go({ name: "home" })}>
      <NumberPad
        key={stage}
        label={q}
        speakPrefix={stage}
        lang={lang}
        max={order.qty}
        unit={t("pieces")}
        confirmLabel={t("ok")}
        clearLabel={t("clear")}
        onConfirm={async (n) => {
          const next = { ...counts, [stage]: n };
          setCounts(next);
          if (i + 1 < order.stages.length) return setI(i + 1);
          const r = await send("POST", `/v1/orders/${order.order_id}/makers/${maker}/checkin`, { stages: next });
          go({ name: "done", msg: t(r === "sent" ? "progress.saved" : "progress.queued") });
        }}
      />
    </Frame>
  );
}

function Market({ go }: { go: (s: Screen) => void }) {
  const { t, lang } = useI18n();
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState(false);
  useEffect(() => {
    api("GET", "/v1/signals/channapatna-rattle-v1")
      .then(setD)
      .catch(() => setErr(true));
  }, []);
  const lines = d
    ? ([
        d.price_range
          ? t("market.range", { low: rupees(d.price_range.low_paise, { lang }), high: rupees(d.price_range.high_paise, { lang }) })
          : t("market.suppressed"),
        d.my_floor_paise != null ? t("market.floor", { floor: rupees(d.my_floor_paise, { lang }) }) : null,
        t("market.demand", { band: t(`band.${d.headroom}`) }),
      ].filter(Boolean) as string[])
    : [];
  return (
    <Frame title={t("market.title")} say={lines.join(". ")} onBack={() => go({ name: "home" })}>
      {!d && !err ? <Loading label="..." /> : null}
      {err ? <ErrorState title={t("error")} /> : null}
      {lines.map((l) => (
        <p key={l} className="text-2xl">
          {l}
        </p>
      ))}
      {d ? <p className="text-lg text-navy-soft">{t("market.note")}</p> : null}
    </Frame>
  );
}

function SignIn({ onDone, demo }: { onDone: () => void; demo: boolean }) {
  const { t, lang } = useI18n();
  const [phone, setPhone] = useState<string | null>(null);
  const [challenge, setChallenge] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  return (
    <Frame title="ಸಂಗಮ" say={t(challenge ? "signin.code" : "signin.phone")}>
      {err ? <ErrorState title={err} /> : null}
      {!challenge ? (
        <NumberPad
          key="phone"
          label={t("signin.phone")}
          lang={lang}
          max={9999999999}
          confirmLabel={t("ok")}
          clearLabel={t("clear")}
          onConfirm={async (n) => {
            try {
              const p = String(n);
              const r = await api("POST", "/v1/auth/otp", { body: { login: p } });
              setPhone(p);
              setChallenge(r.challenge_id);
            } catch {
              setErr(t("error"));
            }
          }}
        />
      ) : (
        <NumberPad
          key="code"
          label={t("signin.code")}
          lang={lang}
          max={999999}
          confirmLabel={t("ok")}
          clearLabel={t("clear")}
          onConfirm={async (n) => {
            try {
              const r = await api("POST", "/v1/auth/token", {
                body: { challenge_id: challenge, code: String(n).padStart(6, "0"), login: phone },
              });
              const me = await fetch("/v1/auth/me", { headers: { Authorization: `Bearer ${r.access_token}` } }).then((x) => x.json());
              setIdentity({
                kind: "token",
                accessToken: r.access_token,
                refreshToken: r.refresh_token,
                role: r.role,
                makerId: me.actor_id,
              } as any);
              onDone();
            } catch {
              setErr(t("error"));
            }
          }}
        />
      )}
      {demo ? (
        <Button
          variant="secondary"
          onClick={() => {
            setIdentity({ kind: "dev", role: "maker", actorId: "maker1" });
            onDone();
          }}
        >
          {t("signin.demo")}
        </Button>
      ) : null}
    </Frame>
  );
}

function App() {
  const { t } = useI18n();
  const [screen, go] = useState<Screen>({ name: "home" });
  const [, force] = useState(0);
  const [demo, setDemo] = useState(false);
  const maker = useMakerId();
  const [data, setData] = useState<any>(null);
  const reload = useCallback(() => {
    if (maker)
      api("GET", `/v1/makers/${maker}/pending`)
        .then(setData)
        .catch(() => undefined);
  }, [maker]);
  useEffect(() => {
    fetch("/v1/meta")
      .then((r) => r.json())
      .then((m) => setDemo(!!m.dev_sign_in))
      .catch(() => undefined);
  }, []);
  useEffect(() => {
    reload();
    installFlushers(reload);
    flush().catch(() => undefined);
  }, [reload]);
  if (!maker) return <SignIn demo={demo} onDone={() => force((x) => x + 1)} />;
  switch (screen.name) {
    case "work":
      return <Work maker={maker} data={data} go={go} reload={reload} />;
    case "progress":
      return <Progress maker={maker} data={data} go={go} />;
    case "market":
      return <Market go={go} />;
    case "done":
      return (
        <Frame title="✓" say={screen.msg}>
          <p className="text-3xl font-bold">{screen.msg}</p>
          <Button size="maker" onClick={() => go({ name: "home" })}>
            {t("ok")}
          </Button>
        </Frame>
      );
    default:
      return <Home go={go} pending={data?.lines?.length ?? 0} />;
  }
}

if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => undefined);
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <I18nProvider dicts={dicts} initial="kn">
      <App />
    </I18nProvider>
  </StrictMode>,
);
