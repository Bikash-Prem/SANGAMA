import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./en.json";
import kn from "./kn.json";

// Each screen owns src/screens/<screen>/i18n.en.json and i18n.kn.json, merged here under its namespace
// (the folder name), so builders never edit the same file.
type Dict = Record<string, unknown>;
// The shop's and seller's strings load with their pages (screens/{shop,seller,mandate,sell}/strings.ts), not in the entry bundle.
const screenFiles = import.meta.glob<Dict>(
  [
    "../screens/*/i18n.*.json",
    "!../screens/shop/*",
    "!../screens/seller/*",
    "!../screens/mandate/*",
    "!../screens/sell/*",
    "!../screens/orderMandate/*",
    "!../screens/reviews/*",
    "!../screens/radio/*",
    "!../screens/advance/*",
  ],
  {
    eager: true,
    import: "default",
  },
);
for (const [path, dict] of Object.entries(screenFiles)) {
  const m = /screens\/([^/]+)\/i18n\.(en|kn)\.json$/.exec(path);
  if (!m) continue;
  const target = (m[2] === "en" ? en : kn) as Dict;
  target[m[1]] = dict;
}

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
  return location.pathname.startsWith("/maker") || location.pathname.startsWith("/seller") ? "kn" : "en";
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
