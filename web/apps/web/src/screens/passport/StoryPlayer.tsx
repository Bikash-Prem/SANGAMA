import { useEffect, useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { AlertCircle, Loader2, Pause, Play } from "lucide-react";
import type WaveSurferType from "wavesurfer.js";
import { cn } from "../../lib/cn";
import type { Cue } from "./schema";

function cssVar(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function clock(s: number): string {
  const t = Math.max(0, Math.floor(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
}

type Status = "loading" | "ready" | "error";

/**
 * One maker's recorded story. WaveSurfer is imported on demand so it lands in its own chunk.
 * The transcript highlights the current sentence only when the API sends timed cues; plain text
 * subtitles are shown with an honest "not time-synced" note.
 */
export function StoryPlayer({ url, label, subtitles }: { url: string; label: string; subtitles: string | Cue[] | null | undefined }) {
  const { t } = useTranslation();
  const host = useRef<HTMLDivElement>(null);
  const ws = useRef<WaveSurferType | null>(null);
  const [status, setStatus] = useState<Status>("loading");
  const [playing, setPlaying] = useState(false);
  const [now, setNow] = useState(0);
  const [length, setLength] = useState(0);
  const transcriptId = useId();

  useEffect(() => {
    let alive = true;
    let inst: WaveSurferType | null = null;
    setStatus("loading");
    import("wavesurfer.js")
      .then(({ default: WaveSurfer }) => {
        if (!alive || !host.current) return;
        inst = WaveSurfer.create({
          container: host.current,
          url,
          height: 56,
          barWidth: 2,
          barGap: 2,
          barRadius: 2,
          cursorWidth: 0,
          waveColor: cssVar("--color-line-strong"),
          progressColor: cssVar("--color-brand"),
        });
        ws.current = inst;
        inst.on("ready", (d) => {
          if (!alive) return;
          setLength(d);
          setStatus("ready");
        });
        inst.on("timeupdate", (s) => alive && setNow(s));
        inst.on("play", () => alive && setPlaying(true));
        inst.on("pause", () => alive && setPlaying(false));
        inst.on("finish", () => alive && setPlaying(false));
        inst.on("error", () => alive && setStatus("error"));
      })
      .catch(() => alive && setStatus("error"));
    return () => {
      alive = false;
      inst?.destroy();
      ws.current = null;
    };
  }, [url]);

  const cues = Array.isArray(subtitles) ? subtitles : null;
  const text = typeof subtitles === "string" ? subtitles : null;
  const current = cues ? cues.findIndex((c) => now >= c.start && now < c.end) : -1;

  return (
    <div className="rounded-lg border border-line bg-surface p-4 shadow-sm sm:p-6">
      <div className="flex items-center gap-4">
        <button
          type="button"
          onClick={() => void ws.current?.playPause()}
          aria-disabled={status !== "ready" || undefined}
          aria-label={playing ? t("passport.story.pause", { name: label }) : t("passport.story.play", { name: label })}
          className={cn(
            "grid size-12 shrink-0 place-items-center rounded-full transition-colors duration-150",
            status === "ready" ? "bg-brand text-on-brand hover:bg-brand-hover" : "cursor-not-allowed bg-surface-sunken text-ink-disabled",
          )}
        >
          {status === "loading" ? (
            <Loader2 aria-hidden className="size-5 animate-spin motion-reduce:animate-none" />
          ) : playing ? (
            <Pause aria-hidden className="size-5" />
          ) : (
            <Play aria-hidden className="size-5" />
          )}
        </button>
        <div className="min-w-0 flex-1">
          <div ref={host} aria-hidden className={cn(status === "error" && "hidden")} />
          {status === "error" && (
            <p role="alert" className="flex items-center gap-2 text-sm text-danger">
              <AlertCircle aria-hidden className="size-4" />
              {t("passport.story.audioError")}
            </p>
          )}
        </div>
        <p className="shrink-0 text-xs text-ink-muted">
          <time className="text-data">{clock(now)}</time> / <time className="text-data">{status === "ready" ? clock(length) : "—"}</time>
        </p>
      </div>
      {status === "loading" && (
        <p role="status" className="mt-2 text-xs text-ink-muted">
          {t("passport.story.loadingAudio")}
        </p>
      )}

      <div className="mt-4 border-t border-line pt-4">
        <h4 id={transcriptId} className="text-xs font-semibold text-ink-muted">
          {t("passport.story.transcript")}
        </h4>
        {cues && cues.length > 0 ? (
          <ol aria-labelledby={transcriptId} lang="kn" className="mt-2 space-y-1">
            {cues.map((c, i) => (
              <li
                key={i}
                aria-current={i === current || undefined}
                className={cn(
                  "rounded-sm px-2 py-1 transition-colors duration-200",
                  i === current ? "bg-accent-soft text-ink" : "text-ink-muted",
                )}
              >
                {c.text}
              </li>
            ))}
          </ol>
        ) : text ? (
          <>
            <p lang="kn" className="mt-2 text-ink">
              {text}
            </p>
            <p className="mt-2 text-xs text-ink-muted">{t("passport.story.notSynced")}</p>
          </>
        ) : (
          <p className="mt-2 text-sm text-ink-muted">{t("passport.story.noTranscript")}</p>
        )}
      </div>
    </div>
  );
}
