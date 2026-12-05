import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./en.json";
import kn from "./kn.json";

export const LANGS = [
  { code: "en", label: "EN", name: "English" },
  { code: "kn", label: "ಕನ್ನಡ", name: "Kannada" },
] as const;
export type Lang = (typeof LANGS)[number]["code"];

const KEY = "sangama.lang";

function initial(): Lang {
  try {
    const s = localStorage.getItem(KEY);
    if (s === "en" || s === "kn") return s;
  } catch {
    /* no storage */
  }
  // The maker surface starts in Kannada; everything else in English.
  return location.pathname.startsWith("/maker") ? "kn" : "en";
}

/** Strings still waiting for a native-speaker check carry this prefix in kn.json; it is not shown. */
const REVIEW = "[needs-review] ";

void i18n
  .use({
    type: "postProcessor",
    name: "stripReview",
    process: (value: string) => (value.startsWith(REVIEW) ? value.slice(REVIEW.length) : value),
  })
  .use(initReactI18next)
  .init({
    resources: { en: { translation: en }, kn: { translation: kn } },
    lng: initial(),
    fallbackLng: "en",
    interpolation: { escapeValue: false },
    postProcess: ["stripReview"],
  });

function applyLang(l: string) {
  document.documentElement.lang = l;
}
applyLang(i18n.language);
i18n.on("languageChanged", (l) => {
  applyLang(l);
  try {
    localStorage.setItem(KEY, l);
  } catch {
    /* no storage */
  }
});

export default i18n;
