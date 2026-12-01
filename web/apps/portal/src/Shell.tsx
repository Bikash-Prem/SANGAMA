import { Icon, LanguageToggle, OfflineBanner, getIdentity, setIdentity, useI18n, type IconName } from "@sangama/ds";
import { useEffect, useState, type ReactNode } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";

const NAV: Record<string, [string, string, IconName][]> = {
  buyer: [
    ["/buyer", "nav.orders", "orders"],
    ["/buyer/new", "nav.new", "plus"],
  ],
  coordinator: [
    ["/coordinator", "nav.board", "board"],
    ["/coordinator/quality", "nav.quality", "quality"],
    ["/coordinator/makers", "nav.makers", "makers"],
  ],
  admin: [
    ["/coordinator", "nav.board", "board"],
    ["/coordinator/makers", "nav.makers", "makers"],
    ["/admin", "nav.admin", "settings"],
  ],
};
const ROLE_NAME: Record<string, string> = { buyer: "Buyer", coordinator: "Cluster coordinator", admin: "Administrator" };

export function Logo({ tone = "light" }: { tone?: "light" | "dark" }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill="#A13E26" />
        <rect x="6" y="9" width="20" height="3.5" rx="1.75" fill="#FFF4EF" />
        <rect x="6" y="14.25" width="20" height="3.5" rx="1.75" fill="#F4702A" />
        <rect x="6" y="19.5" width="20" height="3.5" rx="1.75" fill="#47FFAA" />
      </svg>
      <span className={`font-display text-xl font-bold tracking-tight ${tone === "light" ? "text-cream" : "text-navy"}`}>SANGAMA</span>
    </span>
  );
}

export function Shell({ children, synthetic }: { children: ReactNode; synthetic: boolean }) {
  const { t, lang, setLang } = useI18n();
  const nav = useNavigate();
  const loc = useLocation();
  const id = getIdentity();
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [loc.pathname]);
  if (!id || loc.pathname === "/" || loc.pathname === "/signin") return <>{children}</>; // public pages draw their own chrome
  const role = id.role;
  const who = id.kind === "dev" ? id.actorId : role;

  const sidebar = (
    <nav aria-label="Main" className="flex h-full flex-col gap-1 bg-navy px-3 py-5 text-cream">
      <Link to="/" className="mb-6 px-2 no-underline">
        <Logo />
      </Link>
      {(NAV[role] ?? []).map(([to, key, icon]) => (
        <NavLink
          key={to}
          to={to}
          end
          className={({ isActive }) =>
            `flex min-h-11 items-center gap-3 rounded-[var(--radius-control)] px-3 font-semibold no-underline transition-colors ${isActive ? "bg-cream text-navy" : "text-cream/85 hover:bg-white/10 hover:text-cream"}`
          }
        >
          <Icon name={icon} />
          {t(key)}
        </NavLink>
      ))}
      <div className="mt-auto flex flex-col gap-3 border-t border-white/15 pt-4">
        <div className="flex items-center gap-3 px-2">
          <span aria-hidden="true" className="flex h-9 w-9 items-center justify-center rounded-full bg-rust font-bold uppercase">
            {who.slice(0, 1)}
          </span>
          <span className="min-w-0">
            <span className="block truncate text-sm font-semibold">{who}</span>
            <span className="block text-xs text-cream/70">{ROLE_NAME[role] ?? role}</span>
          </span>
        </div>
        <div className="[&_button]:min-h-9 [&_div]:ring-cream/40 [&_button[aria-pressed=false]]:text-cream [&_button[aria-pressed=true]]:bg-cream [&_button[aria-pressed=true]]:text-navy">
          <LanguageToggle lang={lang} onChange={setLang} labels={{ kn: "ಕನ್ನಡ", en: "English", group: t("lang.group") }} />
        </div>
        <button
          type="button"
          onClick={() => {
            setIdentity(null);
            nav("/");
          }}
          className="flex min-h-11 items-center gap-3 rounded-[var(--radius-control)] px-3 text-left font-semibold text-cream/85 hover:bg-white/10"
        >
          <Icon name="logout" />
          {t("nav.signout")}
        </button>
      </div>
    </nav>
  );

  return (
    <div className="min-h-screen bg-cream lg:grid lg:grid-cols-[15rem_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:bg-cream focus:p-2">
        Skip to content
      </a>
      <aside className="sticky top-0 hidden h-screen lg:block">{sidebar}</aside>
      <div className="flex items-center justify-between bg-navy px-4 py-3 lg:hidden">
        <Logo />
        <button
          type="button"
          aria-expanded={open}
          aria-controls="mobile-nav"
          onClick={() => setOpen(!open)}
          className="flex h-11 w-11 items-center justify-center rounded-[var(--radius-control)] text-cream"
          aria-label="Menu"
        >
          <Icon name={open ? "close" : "menu"} size={24} />
        </button>
      </div>
      {open ? (
        <div id="mobile-nav" className="fixed inset-0 top-[68px] z-40 lg:hidden">
          {sidebar}
        </div>
      ) : null}
      <div className="min-w-0">
        <OfflineBanner message={t("offline")} />
        {synthetic ? <p className="m-0 border-b border-line bg-cream-deep px-6 py-1.5 text-sm">{t("app.synthetic")}</p> : null}
        <main id="main" className="mx-auto max-w-7xl px-4 py-8 sm:px-8">
          {children}
        </main>
      </div>
    </div>
  );
}
