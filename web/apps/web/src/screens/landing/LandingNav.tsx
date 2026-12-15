import { useEffect, useId, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Menu, X } from "lucide-react";
import { Wordmark } from "../../components/Wordmark";
import { LanguageSwitch } from "../../components/LanguageSwitch";
import { cn } from "../../lib/cn";
import { DEV_AUTH_ENABLED, homeFor, useSession } from "../../auth/session";
import { CurrentUser } from "../../components/CurrentUser";

const linkCls =
  "inline-flex h-11 items-center rounded-sm px-1 text-sm font-medium text-ink-muted transition-colors duration-150 hover:text-ink";

/** Sticky landing nav: transparent at the top, cream glass with a hairline once scrolled. */
export function LandingNav() {
  const { t } = useTranslation();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const provider = useSession((s) => s.provider);

  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 8);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  const close = () => setOpen(false);
  const links = (
    <>
      <a className={linkCls} href="#how" onClick={close}>
        {t("landing.nav.how")}
      </a>
      <a className={linkCls} href="#makers" onClick={close}>
        {t("landing.nav.makers")}
      </a>
      <Link className={linkCls} to="/become-a-seller" onClick={close}>
        {t("common.sellOnSangama")}
      </Link>
      {DEV_AUTH_ENABLED && (
        <Link className={linkCls} to="/demo" onClick={close}>
          {t("landing.nav.demo")}
        </Link>
      )}
    </>
  );

  return (
    <header
      className={cn(
        "sticky top-0 z-40 transition-[background-color,border-color] duration-150",
        scrolled || open ? "border-b border-line bg-bg/90 backdrop-blur-md backdrop-saturate-[1.2]" : "border-b border-transparent",
      )}
    >
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4 sm:px-6">
        <Wordmark />
        <nav aria-label={t("landing.nav.label")} className="hidden items-center gap-6 lg:flex">
          {links}
        </nav>
        <div className="ml-auto hidden items-center gap-4 lg:flex">
          <LanguageSwitch />
          <Link
            to={provider ? homeFor(provider.role) : "/signin"}
            className="inline-flex h-11 items-center rounded-md border border-line-strong bg-surface px-4 text-sm font-semibold text-brand transition-colors duration-150 hover:bg-brand-soft"
          >
            {provider ? <CurrentUser className="text-brand" /> : t("landing.nav.signin")}
          </Link>
        </div>
        <button
          type="button"
          className="ml-auto grid size-11 place-items-center rounded-md text-ink hover:bg-surface-sunken lg:hidden"
          aria-expanded={open}
          aria-controls={panelId}
          aria-label={open ? t("landing.nav.closeMenu") : t("landing.nav.menu")}
          onClick={() => setOpen((o) => !o)}
        >
          {open ? <X aria-hidden className="size-5" /> : <Menu aria-hidden className="size-5" />}
        </button>
      </div>
      {open && (
        <div id={panelId} className="border-t border-line px-4 pb-6 pt-2 lg:hidden">
          <nav aria-label={t("landing.nav.label")} className="flex flex-col">
            {links}
            <Link className={linkCls} to={provider ? homeFor(provider.role) : "/signin"} onClick={close}>
              {provider ? <CurrentUser /> : t("landing.nav.signin")}
            </Link>
          </nav>
          <div className="mt-4">
            <LanguageSwitch />
          </div>
        </div>
      )}
    </header>
  );
}
