/** Reads text aloud with the phone's own speech engine (no network). Hidden if unsupported. */
export function SpeakButton({ text, lang = "kn", label }: { text: string; lang?: "kn" | "en"; label?: string }) {
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;
  if (!supported) return null;
  const speak = () => {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang === "kn" ? "kn-IN" : "en-IN";
    u.rate = 0.9;
    window.speechSynthesis.speak(u);
  };
  return (
    <button
      type="button"
      onClick={speak}
      aria-label={label ?? (lang === "kn" ? "ಕೇಳಿ" : "Listen")}
      className="inline-flex min-h-[var(--size-touch)] min-w-[var(--size-touch)] items-center justify-center rounded-[var(--radius-pill)] bg-navy text-cream"
    >
      <svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="currentColor">
        <path d="M3 9v6h4l5 4V5L7 9H3zm13.5 3a4.5 4.5 0 0 0-2.5-4v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z" />
      </svg>
    </button>
  );
}
