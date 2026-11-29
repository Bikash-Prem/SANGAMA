import { LanguageToggle, OfflineBanner, getIdentity, setIdentity, useI18n } from "@sangama/ds";
import type { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";

const links: Record<string, [string, string][]> = {
  buyer: [
    ["/buyer", "nav.orders"],
    ["/buyer/new", "nav.new"],
  ],
  coordinator: [
    ["/coordinator", "nav.board"],
    ["/coordinator/quality", "nav.quality"],
    ["/coordinator/makers", "nav.makers"],
  ],
  admin: [
    ["/coordinator", "nav.board"],
    ["/admin", "nav.admin"],
  ],
};

export function Shell({ children, synthetic }: { children: ReactNode; synthetic: boolean }) {
  const { t, lang, setLang } = useI18n();
  const nav = useNavigate();
  const id = getIdentity();
  const role = id?.role ?? "";
  return (
    <div className="min-h-screen">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:bg-cream focus:p-2">
        Skip to content
      </a>
      <OfflineBanner message={t("offline")} />
      {synthetic ? <p className="m-0 bg-cream-deep px-4 py-1 text-sm">{t("app.synthetic")}</p> : null}
      <header className="border-b-4 border-rust">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3">
          <span className="font-display text-2xl font-bold text-rust">{t("app.name")}</span>
          <nav aria-label="Main" className="flex flex-1 flex-wrap gap-1">
            {(links[role] ?? []).map(([to, key]) => (
              <NavLink
                key={to}
                to={to}
                end
                className={({ isActive }) =>
                  `inline-flex min-h-12 items-center rounded-[var(--radius-control)] px-3 font-semibold no-underline ${isActive ? "bg-navy text-cream" : "text-navy hover:bg-cream-deep"}`
                }
              >
                {t(key)}
              </NavLink>
            ))}
          </nav>
          <LanguageToggle lang={lang} onChange={setLang} labels={{ kn: "ಕನ್ನಡ", en: "English", group: t("lang.group") }} />
          {id ? (
            <button
              type="button"
              className="min-h-12 px-3 font-semibold text-navy underline underline-offset-4"
              onClick={() => {
                setIdentity(null);
                nav("/signin");
              }}
            >
              {t("nav.signout")}
            </button>
          ) : null}
        </div>
      </header>
      <main id="main" className="mx-auto max-w-6xl px-4 py-6">
        {children}
      </main>
    </div>
  );
}
