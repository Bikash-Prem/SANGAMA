/**
 * Speak a number with Web Speech (kn-IN first, then en-IN). There are no recorded number clips in
 * the repo yet, so when no voice exists the caller shows "Could not play sound" (see REPORT.md).
 */
import { isNative } from "../../native/platform";

export type SpeakLang = "kn" | "en" | "hi" | "mr";

const TAG: Record<Exclude<SpeakLang, "en">, string> = { kn: "kn-IN", hi: "hi-IN", mr: "mr-IN" };

export function canSpeak(): boolean {
  return isNative || (typeof window !== "undefined" && "speechSynthesis" in window);
}

/**
 * Android WebView has no speechSynthesis, so the app uses the device's text-to-speech engine
 * through the Capacitor plugin. Kannada first; English (India) when no Kannada voice is installed.
 */
async function speakNative(text: string, lang: SpeakLang): Promise<void> {
  const { TextToSpeech } = await import("@capacitor-community/text-to-speech");
  const order = lang === "en" ? ["en-IN"] : [TAG[lang], "en-IN"];
  for (const l of order) {
    const { supported } = await TextToSpeech.isLanguageSupported({ lang: l }).catch(() => ({ supported: false }));
    if (!supported) continue;
    await TextToSpeech.speak({ text, lang: l, rate: 0.9 });
    return;
  }
  throw new Error("no speech");
}

export function speak(text: string, lang: SpeakLang): Promise<void> {
  if (isNative) return speakNative(text, lang);
  return new Promise((resolve, reject) => {
    if (!canSpeak()) return reject(new Error("no speech"));
    const voices = speechSynthesis.getVoices();
    const want = lang === "en" ? ["en-IN", "en-GB", "en"] : [TAG[lang], lang, "en-IN"];
    const voice = want.map((w) => voices.find((v) => v.lang.toLowerCase().startsWith(w.toLowerCase()))).find(Boolean);
    const u = new SpeechSynthesisUtterance(text);
    u.lang = voice?.lang ?? (lang === "en" ? "en-IN" : TAG[lang]);
    if (voice) u.voice = voice;
    u.rate = 0.9;
    u.onend = () => resolve();
    u.onerror = (e) => reject(new Error(e.error));
    speechSynthesis.cancel();
    speechSynthesis.speak(u);
  });
}
