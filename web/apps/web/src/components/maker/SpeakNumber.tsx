import { useState } from "react";
import { Volume2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { cn } from "../../lib/cn";
import { speak } from "./speech";

export function SpeakNumber({ value, unit, spoken, display }: { value: number; unit: string; spoken?: string; display?: string }) {
  const { i18n } = useTranslation();
  const lang = i18n.language === "kn" ? "kn" : "en";
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);
  const text = spoken ?? `${value} ${unit}`;
  return (
    <div>
      <div className="flex items-center gap-4">
        <p className="flex items-baseline gap-2">
          <data value={value} className="text-maker-number font-bold tabular-nums text-data">
            {display ?? new Intl.NumberFormat(lang === "kn" ? "kn-IN" : "en-IN").format(value)}
          </data>
          <span className="text-[18px] text-ink-muted">{unit}</span>
        </p>
        <button
          type="button"
          aria-label={`${lang === "kn" ? "ಕೇಳಿ" : "Listen"}: ${text}`}
          aria-pressed={playing}
          onClick={async () => {
            setFailed(false);
            setPlaying(true);
            try {
              await speak(text, lang);
            } catch {
              setFailed(true);
            } finally {
              setPlaying(false);
            }
          }}
          className={cn(
            "ml-auto grid size-16 shrink-0 place-items-center rounded-full border border-line-strong bg-surface text-brand",
            playing && "ring-2 ring-brand",
          )}
        >
          <Volume2 aria-hidden className="size-8" />
        </button>
      </div>
      {failed && (
        <p role="status" className="mt-2 text-[18px] text-danger">
          {lang === "kn" ? "ಧ್ವನಿ ಬರಲಿಲ್ಲ" : "Could not play sound"}
        </p>
      )}
    </div>
  );
}
