import "./strings";
import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ArrowLeft, Play, Square } from "lucide-react";
import { Button } from "../../components/Button";
import { ErrorState } from "../../components/EmptyState";
import { CardSkeleton } from "../../components/Skeleton";
import { SegmentedControl } from "../../components/SegmentedControl";
import { speak, canSpeak } from "../../components/maker/speech";
import { isNative } from "../../native/platform";
import { day } from "../../lib/format";
import { getRadio } from "./api";

type Lang = "kn" | "en" | "hi" | "mr";
const NAME: Record<Lang, string> = { kn: "Kannada", hi: "Hindi", mr: "Marathi", en: "English" };
const TITLE = { kn: "title_kn", en: "title_en", hi: "title_hi", mr: "title_mr" } as const;
const LABEL = { kn: "label_kn", en: "label_en", hi: "label_hi", mr: "label_mr" } as const;

/** Does this phone or browser have a voice for the language? English always counts. */
function hasVoice(lang: Lang): boolean {
  if (lang === "en") return true;
  if (isNative) return true; // the device engine falls back to English itself; checked on a real phone: UNVERIFIED
  return typeof speechSynthesis !== "undefined" && speechSynthesis.getVoices().some((v) => v.lang.toLowerCase().startsWith(lang));
}

export default function Radio({ back = "/maker" }: { back?: string }) {
  const { t } = useTranslation();
  const [lang, setLang] = useState<Lang>("kn");
  const [now, setNow] = useState<string | null>(null); // the segment being read
  const [failed, setFailed] = useState(false);
  const stopped = useRef(true);
  const q = useQuery({ queryKey: ["radio"], queryFn: ({ signal }) => getRadio(signal) });
  const [, setVoices] = useState(0);
  useEffect(() => {
    if (typeof speechSynthesis === "undefined") return;
    const f = () => setVoices(speechSynthesis.getVoices().length);
    f();
    speechSynthesis.addEventListener?.("voiceschanged", f);
    return () => {
      speechSynthesis.removeEventListener?.("voiceschanged", f);
      stopped.current = true;
      speechSynthesis.cancel();
    };
  }, []);
  const noLangVoice = !hasVoice(lang); // read the English words instead, and say so
  const noVoice = !canSpeak();

  function stop() {
    stopped.current = true;
    if (typeof speechSynthesis !== "undefined") speechSynthesis.cancel();
    setNow(null);
  }

  async function play(ids: string[]) {
    if (!q.data || noVoice) return;
    stopped.current = false;
    setFailed(false);
    for (const id of ids) {
      const s = q.data.segments.find((x) => x.id === id);
      if (!s || stopped.current) break;
      setNow(id);
      try {
        // A Kannada sentence read by an English voice would be noise: speak the English template instead.
        await speak(noLangVoice ? s.en : s[lang], noLangVoice ? "en" : lang);
      } catch {
        if (!stopped.current) setFailed(true);
        break;
      }
    }
    stopped.current = true;
    setNow(null);
  }

  return (
    <section aria-labelledby="radio-h" className="pb-10">
      <Link to={back} className="mt-2 inline-flex min-h-12 items-center gap-2 font-semibold text-link">
        <ArrowLeft aria-hidden className="size-5" />
        {t("radio.back")}
      </Link>
      <h1 id="radio-h" className="mt-2 font-display text-h2 font-semibold text-ink">
        {t("radio.title")}
      </h1>
      {q.isPending ? (
        <div role="status" aria-label={t("radio.loading")}>
          <CardSkeleton />
        </div>
      ) : q.isError ? (
        <ErrorState title={t("radio.error")} error={q.error} onRetry={() => void q.refetch()} />
      ) : (
        <>
          <p className="text-ink-muted">
            {t("radio.cluster", { name: q.data.cluster })} · {t("radio.week", { date: day(q.data.week) })}
          </p>
          <p className="mt-2 text-ink-muted">{t("radio.hint")}</p>
          <p className="mt-2 rounded-md bg-surface-sunken px-3 py-2 text-ink-muted" lang={lang}>
            {q.data[LABEL[lang]]}
          </p>
          <SegmentedControl
            className="mt-3"
            size="maker"
            label={t("radio.language")}
            value={lang}
            onChange={(v) => {
              stop();
              setLang(v);
            }}
            items={[
              { value: "kn", label: "ಕನ್ನಡ", lang: "kn" },
              { value: "hi", label: "हिन्दी", lang: "hi" },
              { value: "mr", label: "मराठी", lang: "mr" },
              { value: "en", label: "English", lang: "en" },
            ]}
          />
          {noVoice ? (
            <p role="status" className="mt-3 rounded-md bg-warn-soft px-3 py-2 text-warn-ink">
              {t("radio.noVoice")}
            </p>
          ) : noLangVoice ? (
            <p role="status" className="mt-3 rounded-md bg-warn-soft px-3 py-2 text-warn-ink">
              {t("radio.noVoiceFor", { language: NAME[lang] })}
            </p>
          ) : null}
          {failed && (
            <p role="alert" className="mt-3 rounded-md bg-danger-soft px-3 py-2 text-danger">
              {t("radio.failed")}
            </p>
          )}
          <div className="mt-3">
            {now ? (
              <Button size="maker" variant="secondary" onClick={stop} icon={<Square aria-hidden />}>
                {t("radio.stop")}
              </Button>
            ) : (
              <Button
                size="maker"
                onClick={() => void play(q.data.segments.map((s) => s.id))}
                disabledReason={noVoice ? t("radio.noVoice") : null}
                icon={<Play aria-hidden />}
              >
                {t("radio.playAll")}
              </Button>
            )}
          </div>
          <p role="status" className="sr-only">
            {now
              ? t("radio.reading", {
                  title: q.data.segments.find((s) => s.id === now)?.[TITLE[lang]],
                })
              : ""}
          </p>
          <ol className="mt-4 space-y-3" aria-label={t("radio.transcript")}>
            {q.data.segments.map((s) => (
              <li
                key={s.id}
                className={`rounded-lg border p-4 ${now === s.id ? "border-brand bg-brand-soft" : "border-line bg-surface"}`}
                aria-current={now === s.id ? "true" : undefined}
              >
                <h2 lang={lang} className="font-display text-h3 font-semibold text-ink">
                  {s[TITLE[lang]]}
                </h2>
                <p lang={lang} className="mt-1 text-ink">
                  {s[lang]}
                </p>
                <Button
                  className="mt-2"
                  size="maker"
                  variant="secondary"
                  disabledReason={noVoice ? t("radio.noVoice") : null}
                  onClick={() => (now === s.id ? stop() : void play([s.id]))}
                  icon={<Play aria-hidden />}
                >
                  {t("radio.listen")}
                </Button>
              </li>
            ))}
          </ol>
        </>
      )}
    </section>
  );
}
