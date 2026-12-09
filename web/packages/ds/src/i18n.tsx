import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

export type Lang = "kn" | "en";
export type Dict = Record<string, string>;

type Ctx = { lang: Lang; setLang: (l: Lang) => void; t: (key: string, vars?: Record<string, string | number>) => string };

const LangContext = createContext<Ctx | null>(null);

/** Tiny i18n: flat keys, {var} interpolation, English fallback, missing keys shown as the key. */
export function I18nProvider({ dicts, initial, children }: { dicts: Record<Lang, Dict>; initial?: Lang; children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(() => {
    const saved = typeof localStorage !== "undefined" ? (localStorage.getItem("sangama.lang") as Lang | null) : null;
    return saved ?? initial ?? "kn";
  });
  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    try {
      localStorage.setItem("sangama.lang", l);
    } catch {
      /* private mode: keep in memory */
    }
    document.documentElement.lang = l;
  }, []);
  const t = useCallback(
    (key: string, vars?: Record<string, string | number>) => {
      const raw = dicts[lang][key] ?? dicts.en[key] ?? key;
      return vars ? raw.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? `{${k}}`)) : raw;
    },
    [dicts, lang],
  );
  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t]);
  return <LangContext.Provider value={value}>{children}</LangContext.Provider>;
}

export function useI18n(): Ctx {
  const ctx = useContext(LangContext);
  if (!ctx) throw new Error("useI18n must be used inside <I18nProvider>");
  return ctx;
}
