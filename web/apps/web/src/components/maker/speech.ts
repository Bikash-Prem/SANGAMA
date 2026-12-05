/**
 * Speak a number with Web Speech (kn-IN first, then en-IN). There are no recorded number clips in
 * the repo yet, so when no voice exists the caller shows "Could not play sound" (see REPORT.md).
 */
export function canSpeak(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function speak(text: string, lang: "kn" | "en"): Promise<void> {
  return new Promise((resolve, reject) => {
    if (!canSpeak()) return reject(new Error("no speech"));
    const voices = speechSynthesis.getVoices();
    const want = lang === "kn" ? ["kn-IN", "kn", "en-IN"] : ["en-IN", "en-GB", "en"];
    const voice = want.map((w) => voices.find((v) => v.lang.toLowerCase().startsWith(w.toLowerCase()))).find(Boolean);
    const u = new SpeechSynthesisUtterance(text);
    u.lang = voice?.lang ?? (lang === "kn" ? "kn-IN" : "en-IN");
    if (voice) u.voice = voice;
    u.rate = 0.9;
    u.onend = () => resolve();
    u.onerror = (e) => reject(new Error(e.error));
    speechSynthesis.cancel();
    speechSynthesis.speak(u);
  });
}
