import "./strings";
import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link, Route, Routes, useParams } from "react-router-dom";
import { AlertCircle, ArrowLeft, Check, ChevronRight, FileSignature, Pause, Play, X } from "lucide-react";
import { useAction, newKey } from "../../api/useAction";
import { Button } from "../../components/Button";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Textarea } from "../../components/Field";
import { CardSkeleton } from "../../components/Skeleton";
import { SegmentedControl } from "../../components/SegmentedControl";
import { speak, canSpeak } from "../../components/maker/speech";
import { day, num, rupees } from "../../lib/format";
import { isNative } from "../../native/platform";
import { DECLINE_REASONS, ask, decline, getOne, listMine, readBack, sign, withdraw, type Detail, type Summary } from "./api";

import { DemoBanner, PdfButton, StatusChip, VerifyBox } from "./parts";

function List() {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: ["omandate", "mine"], queryFn: ({ signal }) => listMine(signal), refetchInterval: 30_000 });
  return (
    <section aria-labelledby="om-h" className="pb-8 pt-4">
      <Link to="/maker" className="inline-flex min-h-12 items-center gap-2 text-brand">
        <ArrowLeft aria-hidden className="size-6" />
        {t("omandate.back")}
      </Link>
      <h1 id="om-h" tabIndex={-1} className="mt-2 font-display text-h2 font-semibold text-ink">
        {t("omandate.listTitle")}
      </h1>
      <div className="mt-3">
        <DemoBanner />
      </div>
      <div className="mt-4">
        {q.isPending ? (
          <CardSkeleton lines={3} />
        ) : q.isError ? (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("omandate.error")} />
        ) : q.data.length === 0 ? (
          <EmptyState icon={<FileSignature aria-hidden />} title={t("omandate.listTitle")} body={t("omandate.empty")} />
        ) : (
          <ul className="space-y-3">
            {q.data.map((m) => (
              <li key={m.id}>
                <Link
                  to={`/maker/agreements/${m.id}`}
                  className="flex min-h-[72px] items-center gap-3 rounded-lg border border-line bg-surface p-4 shadow-sm"
                >
                  <span className="min-w-0 flex-1">
                    <span className="block font-semibold text-ink">{m.product}</span>
                    <span className="block text-ink-muted">
                      {t("omandate.ofTotal", { qty: num(m.qty, i18n.language), of: num(m.of, i18n.language) })} ·{" "}
                      {t("omandate.version", { n: m.version })}
                    </span>
                    <span className="mt-1 block">
                      <StatusChip status={m.status} />
                    </span>
                  </span>
                  <ChevronRight aria-hidden className="size-6 shrink-0 text-ink-muted" />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}

export function kannadaVoice(): boolean {
  if (isNative) return true; // the device engine falls back to English itself; checked on a real phone: UNVERIFIED
  return typeof speechSynthesis !== "undefined" && speechSynthesis.getVoices().some((v) => v.lang.toLowerCase().startsWith("kn"));
}

function Row({ k, children }: { k: string; children: React.ReactNode }) {
  return (
    <div className="py-3">
      <dt className="text-ink-muted">{k}</dt>
      <dd className="mt-0.5 font-semibold text-ink">{children}</dd>
    </div>
  );
}

function Terms({ d, lang, staff }: { d: Detail; lang: string; staff: boolean }) {
  const { t } = useTranslation();
  const x = d.terms;
  const spec = Object.entries(x.order.spec).map(([k, v]) => `${k}: ${v}`);
  return (
    <div className="mt-4 space-y-4">
      <section aria-labelledby="t-order" className="rounded-lg border border-line bg-surface px-4 shadow-sm">
        <h2 id="t-order" className="pt-3 font-display text-h3 font-semibold">
          {t("omandate.s.order")}
        </h2>
        <dl className="divide-y divide-line">
          <Row k={t("omandate.f.product")}>{x.order.product}</Row>
          {spec.length > 0 && <Row k={t("omandate.f.spec")}>{spec.join(", ")}</Row>}
          {x.order.notes && <Row k={t("omandate.f.notes")}>{x.order.notes}</Row>}
          {x.order.buyer.place && <Row k={t("omandate.f.place")}>{x.order.buyer.first_name || x.order.buyer.place}</Row>}
          <Row k={t("omandate.f.orderQty")}>{num(x.order.order_qty, lang)}</Row>
        </dl>
      </section>
      <section aria-labelledby="t-share" className="rounded-lg border border-line bg-surface px-4 shadow-sm">
        <h2 id="t-share" className="pt-3 font-display text-h3 font-semibold">
          {staff ? t("omandate.s.makerShare") : t("omandate.s.share")}
        </h2>
        <dl className="divide-y divide-line">
          <Row k={staff ? t("omandate.f.makerQty") : t("omandate.f.yourQty")}>
            {t("omandate.ofTotal", { qty: num(x.share.qty, lang), of: num(x.share.of, lang) })}
          </Row>
        </dl>
      </section>
      {x.money && (
        <section aria-labelledby="t-money" className="rounded-lg border border-line bg-surface px-4 shadow-sm">
          <h2 id="t-money" className="pt-3 font-display text-h3 font-semibold">
            {t("omandate.s.money")}
          </h2>
          <dl className="divide-y divide-line">
            <Row k={t("omandate.f.perPiece")}>
              {x.money.unit_min_paise === x.money.unit_max_paise
                ? rupees(x.money.unit_min_paise, lang)
                : `${rupees(x.money.unit_min_paise, lang)} – ${rupees(x.money.unit_max_paise, lang)}`}
            </Row>
            <Row k={t("omandate.f.total")}>{rupees(x.money.total_paise, lang)}</Row>
          </dl>
          <p className="flex items-center gap-2 pb-3 text-ink-muted">
            <Check aria-hidden className="size-5 shrink-0 text-live-ink" />
            {t("omandate.f.minimumOk")}
          </p>
          <p className="pb-3 text-ink-muted">{t("omandate.f.testMoney")}</p>
          <p className="pb-3 text-ink-muted">{t("omandate.f.fee")}</p>
        </section>
      )}
      <section aria-labelledby="t-time" className="rounded-lg border border-line bg-surface px-4 shadow-sm">
        <h2 id="t-time" className="pt-3 font-display text-h3 font-semibold">
          {t("omandate.s.time")}
        </h2>
        <dl className="divide-y divide-line">
          <Row k={t("omandate.f.startBy")}>
            <time dateTime={x.time.start_by}>{day(x.time.start_by, lang)}</time>
          </Row>
          <Row k={t("omandate.f.readyBy")}>
            <time dateTime={x.time.ready_by}>{day(x.time.ready_by, lang)}</time>
          </Row>
          <Row k={t("omandate.f.deliverBy")}>
            <time dateTime={x.time.deliver_by}>{day(x.time.deliver_by, lang)}</time>
          </Row>
        </dl>
      </section>
      <section aria-labelledby="t-terms" className="rounded-lg border border-line bg-surface px-4 shadow-sm">
        <h2 id="t-terms" className="pt-3 font-display text-h3 font-semibold">
          {t("omandate.s.terms")}
        </h2>
        <dl className="divide-y divide-line">
          <Row k={t("omandate.f.payment")}>{x.payment.when}</Row>
          {x.payment.if_withdrawn && <Row k={t("omandate.f.withdrawal")}>{x.payment.if_withdrawn}</Row>}
          <Row k={t("omandate.f.quality")}>
            <ul className="list-disc pl-5 font-normal">
              {x.quality.map((q) => (
                <li key={q}>{q}</li>
              ))}
            </ul>
          </Row>
          <Row k={t("omandate.f.packaging")}>{x.packaging}</Row>
          <Row k={t("omandate.f.contact")}>{x.contact}</Row>
        </dl>
      </section>
      {x.capacity && (
        <section aria-labelledby="t-cap" className="rounded-lg border border-line bg-surface px-4 pb-3 shadow-sm">
          <h2 id="t-cap" className="pt-3 font-display text-h3 font-semibold">
            {t("omandate.s.capacity")}
          </h2>
          <p className="mt-2 text-ink">
            {t("omandate.f.capacityText", {
              signed: num(x.capacity.signed_qty, lang),
              share: num(x.capacity.this_share, lang),
              left: num(x.capacity.remaining_after, lang),
            })}
          </p>
        </section>
      )}
    </div>
  );
}

function ReadBackStep({ d, onHeard }: { d: Detail; onHeard: () => void }) {
  const { t, i18n } = useTranslation();
  const [lang, setLang] = useState<"kn" | "en">(i18n.language === "kn" ? "kn" : "en");
  const [text, setText] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);
  const [voices, setVoices] = useState(0);
  useEffect(() => {
    if (typeof speechSynthesis === "undefined") return;
    const f = () => setVoices(speechSynthesis.getVoices().length);
    f();
    speechSynthesis.addEventListener?.("voiceschanged", f);
    return () => speechSynthesis.removeEventListener?.("voiceschanged", f);
  }, []);
  const noKn = lang === "kn" && !kannadaVoice();
  const noVoice = !canSpeak();
  void voices;

  const get = useAction<"kn" | "en", { text: string }>({
    run: (l) => readBack(d.id, l, newKey()),
    onSuccess: (r) => {
      setText(r.text);
      onHeard();
    },
  });

  async function listen() {
    if (playing) {
      speechSynthesis?.cancel();
      setPlaying(false);
      return;
    }
    setFailed(false);
    const shown = await get.run(lang);
    if (!shown || noVoice) return;
    let spoken = shown.text;
    if (noKn) {
      // A Kannada sentence read by an English voice would be noise: speak the fixed English template instead.
      const en = await readBack(d.id, "en", newKey()).catch(() => null);
      if (!en) return;
      spoken = en.text;
    }
    setPlaying(true);
    try {
      await speak(spoken, noKn ? "en" : lang);
    } catch {
      setFailed(true);
    } finally {
      setPlaying(false);
    }
  }

  return (
    <section aria-labelledby="rb-h" className="mt-6 rounded-lg border border-line bg-surface p-4 shadow-sm">
      <h2 id="rb-h" className="font-display text-h3 font-semibold text-ink">
        {t("omandate.readback.title")}
      </h2>
      <p className="mt-1 text-ink-muted">{t("omandate.readback.hint")}</p>
      <SegmentedControl
        className="mt-3"
        size="maker"
        label={t("omandate.readback.language")}
        value={lang}
        onChange={(v) => {
          speechSynthesis?.cancel();
          setPlaying(false);
          setText(null);
          setLang(v);
        }}
        items={[
          { value: "kn", label: "ಕನ್ನಡ", lang: "kn" },
          { value: "en", label: "English", lang: "en" },
        ]}
      />
      <Button
        size="maker"
        className="mt-3"
        icon={playing ? <Pause aria-hidden className="size-6" /> : <Play aria-hidden className="size-6" />}
        aria-pressed={playing}
        pending={get.pending}
        pendingLabel={t("omandate.loading")}
        onClick={() => void listen()}
      >
        {playing ? t("omandate.readback.stop") : t("omandate.readback.listen")}
      </Button>
      {noVoice ? (
        <p role="status" className="mt-3 text-warn-ink">
          {t("omandate.readback.noVoice")}
        </p>
      ) : noKn ? (
        <p role="status" className="mt-3 text-warn-ink">
          {t("omandate.readback.noKannada")}
        </p>
      ) : null}
      {failed && (
        <p role="status" className="mt-3 text-danger">
          {t("omandate.readback.failed")}
        </p>
      )}
      {get.error && (
        <p role="alert" className="mt-3 flex items-start gap-2 text-danger">
          <AlertCircle aria-hidden className="mt-1 size-6 shrink-0" />
          {get.error.message}
        </p>
      )}
      {text && (
        <figure className="mt-4">
          <figcaption className="text-sm text-ink-muted">{t("omandate.readback.textLabel")}</figcaption>
          <blockquote lang={lang} className="mt-1 rounded-md bg-surface-sunken p-3 text-[20px] leading-relaxed text-ink">
            {text}
          </blockquote>
        </figure>
      )}
    </section>
  );
}

function SignStep({ d, heard, onSigned }: { d: Detail; heard: boolean; onSigned: () => void }) {
  const { t } = useTranslation();
  const [code, setCode] = useState("");
  const [agree, setAgree] = useState(false);
  const act = useAction<void, unknown>({
    run: (_a, key) => sign(d.id, code.trim(), key),
    invalidate: [["omandate"], ["maker"]],
    onSuccess: onSigned,
    onConflict: "show", // a wrong code is the maker's to retry; the screen says so, with no "this changed" toast
  });
  const reason = !heard
    ? t("omandate.sign.needListen")
    : !/^\d{4}$/.test(code.trim())
      ? t("omandate.sign.needCode")
      : !agree
        ? t("omandate.sign.needAgree")
        : null;
  return (
    <section aria-labelledby="sg-h" className="mt-6 rounded-lg border border-line bg-surface p-4 shadow-sm">
      <h2 id="sg-h" className="font-display text-h3 font-semibold text-ink">
        {t("omandate.sign.title")}
      </h2>
      <label htmlFor="om-code" className="mt-3 block font-semibold text-ink">
        {t("omandate.sign.code")}
      </label>
      <input
        id="om-code"
        inputMode="numeric"
        autoComplete="one-time-code"
        maxLength={4}
        pattern="[0-9]{4}"
        value={code}
        onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 4))}
        aria-describedby="om-code-hint"
        className="mt-1 h-16 w-48 rounded-md border border-line-strong bg-surface px-4 text-center font-mono text-[28px] tracking-[0.4em] text-ink"
      />
      <p id="om-code-hint" className="mt-1 text-sm text-ink-muted">
        {t("omandate.sign.codeHint")}
      </p>
      <label className="mt-4 flex min-h-12 items-start gap-3 text-ink">
        <input
          type="checkbox"
          checked={agree}
          onChange={(e) => setAgree(e.target.checked)}
          className="mt-1 size-6 shrink-0 accent-[var(--color-brand)]"
        />
        <span>{t("omandate.sign.agree")}</span>
      </label>
      <Button
        size="maker"
        className="mt-4"
        icon={<FileSignature aria-hidden className="size-6" />}
        pending={act.pending}
        pendingLabel={t("omandate.sign.signing")}
        disabledReason={reason}
        onClick={() => void act.run()}
      >
        {t("omandate.sign.button")}
      </Button>
      {act.error && (
        <p role="alert" className="mt-3 flex items-start gap-2 text-danger">
          <AlertCircle aria-hidden className="mt-1 size-6 shrink-0" />
          {act.error.status === 409 ? t("omandate.sign.wrong") : t("omandate.sign.failed", { reason: act.error.message })}
        </p>
      )}
    </section>
  );
}

function DeclineStep({ d, onDone }: { d: Detail; onDone: () => void }) {
  const { t } = useTranslation();
  const [reason, setReason] = useState<string>("");
  const act = useAction<void, unknown>({
    run: (_a, key) => decline(d.id, reason, key),
    invalidate: [["omandate"], ["maker"]],
    onSuccess: onDone,
  });
  return (
    <fieldset className="mt-4 rounded-lg border border-line bg-surface p-4">
      <legend className="px-1 font-display text-h3 font-semibold text-ink">{t("omandate.decline.title")}</legend>
      <p className="text-ink-muted">{t("omandate.decline.hint")}</p>
      <div className="mt-2 space-y-1">
        {DECLINE_REASONS.map((r) => (
          <label key={r} className="flex min-h-12 items-center gap-3 text-ink">
            <input
              type="radio"
              name="om-reason"
              value={r}
              checked={reason === r}
              onChange={() => setReason(r)}
              className="size-6 accent-[var(--color-brand)]"
            />
            {t(`omandate.decline.reason.${r}`)}
          </label>
        ))}
      </div>
      <Button
        size="maker"
        variant="danger"
        className="mt-3"
        icon={<X aria-hidden className="size-6" />}
        pending={act.pending}
        pendingLabel={t("omandate.decline.sending")}
        disabledReason={reason ? null : t("omandate.decline.hint")}
        onClick={() => void act.run()}
      >
        {t("omandate.decline.button")}
      </Button>
      {act.error && (
        <p role="alert" className="mt-3 text-danger">
          {t("omandate.decline.failed", { reason: act.error.message })}
        </p>
      )}
    </fieldset>
  );
}

function AskStep({ d }: { d: Detail }) {
  const { t } = useTranslation();
  const [text, setText] = useState("");
  const [sent, setSent] = useState(false);
  const act = useAction<void, unknown>({
    run: (_a, key) => ask(d.id, text.trim(), key),
    onSuccess: () => {
      setSent(true);
      setText("");
    },
  });
  return (
    <section aria-labelledby="ask-h" className="mt-4 rounded-lg border border-line bg-surface p-4">
      <h3 id="ask-h" className="font-display text-h3 font-semibold text-ink">
        {t("omandate.ask.title")}
      </h3>
      <p className="text-ink-muted">{t("omandate.ask.hint")}</p>
      <Textarea label={t("omandate.ask.label")} className="mt-2" maxLength={500} value={text} onChange={(e) => setText(e.target.value)} />
      <Button
        size="maker"
        variant="secondary"
        className="mt-3"
        pending={act.pending}
        pendingLabel={t("omandate.ask.sending")}
        disabledReason={text.trim() ? null : t("omandate.ask.label")}
        onClick={() => void act.run()}
      >
        {t("omandate.ask.send")}
      </Button>
      {sent && (
        <p role="status" className="mt-2 flex items-center gap-2 text-live-ink">
          <Check aria-hidden className="size-5" />
          {t("omandate.ask.done")}
        </p>
      )}
      {act.error && (
        <p role="alert" className="mt-2 text-danger">
          {t("omandate.ask.failed", { reason: act.error.message })}
        </p>
      )}
    </section>
  );
}

function Detail_({ staff = false }: { staff?: boolean }) {
  const { id = "" } = useParams();
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["omandate", "one", id], queryFn: ({ signal }) => getOne(id, signal) });
  const [heard, setHeard] = useState(false);
  const [panel, setPanel] = useState<"none" | "decline" | "withdraw">("none");
  const [note, setNote] = useState<string | null>(null);
  const h1 = useRef<HTMLHeadingElement>(null);
  useEffect(() => h1.current?.focus(), [q.isSuccess]);
  const wd = useAction<void, unknown>({
    run: (_a, key) => withdraw(id, key),
    invalidate: [["omandate"], ["maker"]],
    onSuccess: () => {
      setNote(t("omandate.withdraw.done"));
      setPanel("none");
    },
  });

  const back = (
    <Link to={staff ? "/coordinator" : "/maker/agreements"} className="inline-flex min-h-12 items-center gap-2 text-brand">
      <ArrowLeft aria-hidden className="size-6" />
      {staff ? t("omandate.staff.title") : t("omandate.backList")}
    </Link>
  );
  if (q.isPending)
    return (
      <div className="pt-4">
        {back}
        <CardSkeleton lines={5} />
      </div>
    );
  if (q.isError)
    return (
      <div className="pt-4">
        {back}
        <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("omandate.error")} />
      </div>
    );
  const d = q.data;
  const open = !staff && d.status === "SENT";
  const done = (msg: string) => {
    setNote(msg);
    void qc.invalidateQueries({ queryKey: ["omandate"] });
  };
  return (
    <article aria-labelledby="om-h" className="pb-10 pt-4">
      {back}
      <h1 id="om-h" ref={h1} tabIndex={-1} className="mt-2 font-display text-h2 font-semibold text-ink outline-none">
        {t("omandate.title")}
      </h1>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <StatusChip status={d.status} />
        <span className="text-ink-muted">{t("omandate.version", { n: d.version })}</span>
      </div>
      {open && <p className="mt-2 text-ink">{t("omandate.expiresBy", { date: day(d.expires_at, lang) })}</p>}
      {d.signed_at && <p className="mt-2 text-ink">{t("omandate.signedOn", { date: day(d.signed_at, lang) })}</p>}
      {d.status_note && d.status !== "SIGNED" && <p className="mt-1 text-ink-muted">{d.status_note}</p>}
      <div className="mt-3">
        <DemoBanner />
      </div>
      {note && (
        <p role="status" className="mt-3 flex items-center gap-2 rounded-md bg-live-soft p-3 text-live-ink">
          <Check aria-hidden className="size-5 shrink-0" />
          {note}
        </p>
      )}
      <Terms d={d} lang={lang} staff={staff} />

      {open && (
        <>
          <ReadBackStep d={d} onHeard={() => setHeard(true)} />
          <SignStep d={d} heard={heard || d.read_back_heard} onSigned={() => done(t("omandate.sign.done"))} />
          <div className="mt-6">
            {panel === "decline" ? (
              <DeclineStep
                d={d}
                onDone={() => {
                  setPanel("none");
                  done(t("omandate.decline.done"));
                }}
              />
            ) : (
              <Button
                size="maker"
                variant="ghost"
                className="border border-line-strong"
                icon={<X aria-hidden className="size-6" />}
                onClick={() => setPanel("decline")}
              >
                {t("omandate.decline.open")}
              </Button>
            )}
          </div>
          <AskStep d={d} />
        </>
      )}

      {d.status === "SIGNED" && (
        <section aria-labelledby="sd-h" className="mt-6 rounded-lg border border-line bg-surface p-4 shadow-sm">
          <h2 id="sd-h" className="flex items-center gap-2 font-display text-h3 font-semibold text-live-ink">
            <Check aria-hidden className="size-6" />
            {lang === "kn" ? d.signature_label_kn : d.signature_label}
          </h2>
          <p className="mt-1 text-ink-muted">{t("omandate.verify.method")}</p>
          <p className="mt-2 break-all text-sm text-ink-muted">
            {t("omandate.verify.hash")}: <span className="font-mono">{d.terms_hash.slice(0, 16)}</span>
          </p>
          <VerifyBox id={d.id} signed />
          <PdfButton id={d.id} />
          {!staff && <AskStep d={d} />}
          {staff ? null : panel === "withdraw" ? (
            <div className="mt-4 rounded-md border border-line p-4">
              <h3 className="font-display text-h3 font-semibold">{t("omandate.withdraw.title")}</h3>
              <p className="mt-1 text-ink-muted">{t("omandate.withdraw.lines")}</p>
              <Button
                size="maker"
                variant="danger"
                className="mt-3"
                pending={wd.pending}
                pendingLabel={t("omandate.withdraw.pending")}
                onClick={() => void wd.run()}
              >
                {t("omandate.withdraw.button")}
              </Button>
              <Button size="maker" variant="ghost" className="mt-2" onClick={() => setPanel("none")}>
                {t("maker.goBack")}
              </Button>
              {wd.error && (
                <p role="alert" className="mt-2 text-danger">
                  {t("omandate.withdraw.failed", { reason: wd.error.message })}
                </p>
              )}
            </div>
          ) : (
            <Button
              size="maker"
              variant="ghost"
              className="mt-4 border border-line-strong text-danger"
              icon={<X aria-hidden className="size-6" />}
              onClick={() => setPanel("withdraw")}
            >
              {t("omandate.withdraw.open")}
            </Button>
          )}
        </section>
      )}
      {d.status !== "SENT" && d.status !== "SIGNED" && (
        <>
          <VerifyBox id={d.id} signed={!!d.signed_at} />
          <PdfButton id={d.id} />
        </>
      )}
    </article>
  );
}

/** Coordinator and admin: the same page, read-only and without the maker's money. */
export function StaffAgreement() {
  return <Detail_ staff />;
}

export default function OrderMandates() {
  return (
    <Routes>
      <Route index element={<List />} />
      <Route path=":id" element={<Detail_ />} />
    </Routes>
  );
}

export type { Summary };
