import { BellSlot } from "./BellSlot";
import { useEffect, useState, type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { LogOut, Menu } from "lucide-react";
import { session, useSession } from "../auth/session";
import { cn } from "../lib/cn";
import { LanguageSwitch } from "./LanguageSwitch";
import { DevRoleSwitcher } from "./DevRoleSwitcher";
import { CurrentUser } from "./CurrentUser";
import { Wordmark } from "./Wordmark";
import { Drawer } from "./Drawer";
import { Footer } from "./Footer";

export type NavItem = { to: string; label: string; end?: boolean };

function useScrolled() {
  const [s, setS] = useState(false);
  useEffect(() => {
    const on = () => setS(window.scrollY > 4);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
  return s;
}

export function SignOutButton() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const provider = useSession((s) => s.provider);
  if (!provider) return null;
  return (
    <button
      type="button"
      onClick={() => {
        session.getState().signOut();
        nav("/");
      }}
      className="inline-flex h-11 items-center gap-2 rounded-md px-3 text-sm font-medium text-ink hover:bg-surface-sunken"
    >
      <LogOut aria-hidden className="size-4" />
      {t("common.signOut")}
    </button>
  );
}

/** Sticky top nav + main landmark + footer, used by every signed-in desktop surface. */
export function AppShell({
  nav = [],
  right,
  children,
  wide = false,
}: {
  nav?: NavItem[];
  right?: ReactNode;
  children: ReactNode;
  wide?: boolean;
}) {
  const { t } = useTranslation();
  const scrolled = useScrolled();
  const [menu, setMenu] = useState(false);
  const provider = useSession((s) => s.provider);
  const links = (cls: string) =>
    nav.map((n) => (
      <NavLink
        key={n.to}
        to={n.to}
        end={n.end}
        onClick={() => setMenu(false)}
        className={({ isActive }) =>
          cn(cls, isActive ? "text-ink underline decoration-brand decoration-2 underline-offset-[6px]" : "text-ink-muted hover:text-ink")
        }
      >
        {n.label}
      </NavLink>
    ));
  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#main" className="skip-link">
        {t("common.skip")}
      </a>
      <header
        className={cn(
          "sticky top-0 z-30 transition-[background-color,border-color] duration-150",
          scrolled ? "border-b border-line bg-bg/90 backdrop-blur-[8px] backdrop-saturate-[1.2]" : "border-b border-transparent",
        )}
      >
        <div className={cn("mx-auto flex h-16 items-center gap-6 px-4 sm:px-6", wide ? "max-w-[1440px]" : "max-w-6xl")}>
          <Wordmark to={provider ? `/${provider.role}` : "/"} />
          <nav aria-label="Main" className="hidden items-center gap-5 lg:flex">
            {links("text-sm font-medium")}
          </nav>
          <div className="ml-auto hidden items-center gap-3 lg:flex">
            {right}
            <BellSlot />
            <LanguageSwitch />
            <DevRoleSwitcher />
            <CurrentUser />
            <SignOutButton />
          </div>
          <button
            type="button"
            aria-label="Open menu"
            onClick={() => setMenu(true)}
            className="ml-auto grid size-11 place-items-center rounded-md text-ink hover:bg-surface-sunken lg:hidden"
          >
            <Menu aria-hidden className="size-5" />
          </button>
        </div>
      </header>
      <Drawer open={menu} onOpenChange={setMenu} title="Menu">
        <nav aria-label="Main" className="flex flex-col gap-1">
          {links("flex h-11 items-center rounded-md px-2 text-body font-medium")}
        </nav>
        <div className="mt-6 flex flex-col items-start gap-3 border-t border-line pt-6">
          <CurrentUser />
          {right}
          <BellSlot />
          <LanguageSwitch />
          <DevRoleSwitcher />
          <SignOutButton />
        </div>
      </Drawer>
      <main
        id="main"
        tabIndex={-1}
        className={cn("mx-auto w-full flex-1 px-4 py-8 sm:px-6 sm:py-10", wide ? "max-w-[1440px]" : "max-w-6xl")}
      >
        {children}
      </main>
      <Footer />
    </div>
  );
}
