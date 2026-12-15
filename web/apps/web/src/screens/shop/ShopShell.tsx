import { BellSlot } from "../../components/BellSlot";
import "./strings";
import { useState, type FormEvent, type ReactNode } from "react";
import { Link, NavLink, useNavigate, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Home, Package, Search, ShoppingCart, Sparkles, User } from "lucide-react";
import { useSession } from "../../auth/session";
import { cn } from "../../lib/cn";
import { Wordmark } from "../../components/Wordmark";
import { LanguageSwitch } from "../../components/LanguageSwitch";
import { cartCount, useCart } from "./cartStore";

export const CATEGORIES = [
  { id: "toys", image: "/products/stacking-rings.jpg" },
  { id: "decor", image: "/products/water-carrier-doll.jpg" },
  { id: "sarees", image: "/products/ilkal-blue-green.jpg" },
] as const;

function SearchBar({ className }: { className?: string }) {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const [q, setQ] = useState(params.get("q") ?? "");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    nav(`/search?q=${encodeURIComponent(q.trim())}`);
  };
  return (
    <form role="search" onSubmit={submit} className={cn("flex h-11 overflow-hidden rounded-md bg-surface shadow-sm", className)}>
      <label htmlFor="shop-search" className="sr-only">
        {t("shop.search.label")}
      </label>
      <input
        id="shop-search"
        type="search"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder={t("shop.search.placeholder")}
        maxLength={80}
        className="min-w-0 flex-1 bg-transparent px-3 text-body text-ink placeholder:text-ink-muted focus:outline-none"
      />
      <button
        type="submit"
        aria-label={t("shop.search.go")}
        className="grid w-12 place-items-center bg-accent text-ink hover:brightness-95"
      >
        <Search aria-hidden className="size-5" />
      </button>
    </form>
  );
}

function CartLink({ className }: { className?: string }) {
  const { t } = useTranslation();
  const n = useCart((s) => cartCount(s.lines));
  return (
    <Link to="/cart" className={cn("relative inline-flex h-11 items-center gap-2 rounded-md px-2 font-semibold", className)}>
      <ShoppingCart aria-hidden className="size-6" />
      <span className="hidden sm:inline">{t("shop.nav.cart")}</span>
      <span
        aria-label={t("shop.nav.cartCount", { count: n })}
        className="absolute -top-0.5 left-5 min-w-5 rounded-full bg-accent px-1 text-center text-xs font-bold leading-5 text-ink"
      >
        {n}
      </span>
    </Link>
  );
}

function AccountLink() {
  const { t } = useTranslation();
  const provider = useSession((s) => s.provider);
  return (
    <Link
      to={provider ? "/account" : "/signin?next=%2Faccount"}
      className="hidden h-11 flex-col justify-center rounded-md px-2 leading-tight sm:flex"
    >
      <span className="text-xs opacity-90">{provider ? t("shop.nav.hello") : t("shop.nav.helloSignIn")}</span>
      <span className="text-sm font-semibold">{t("shop.nav.account")}</span>
    </Link>
  );
}

const TABS = [
  { to: "/", icon: Home, key: "home", end: true },
  { to: "/custom", icon: Sparkles, key: "custom", end: false },
  { to: "/orders", icon: Package, key: "orders", end: false },
  { to: "/cart", icon: ShoppingCart, key: "cart", end: false },
  { to: "/account", icon: User, key: "account", end: false },
] as const;

/** Store layout: brand bar with search and cart, a category strip, and a bottom tab bar on phones. */
export function ShopShell({ children, bare = false }: { children: ReactNode; bare?: boolean }) {
  const { t } = useTranslation();
  const n = useCart((s) => cartCount(s.lines));
  return (
    <div className="flex min-h-dvh flex-col bg-bg pb-16 lg:pb-0">
      <a href="#main" className="skip-link">
        {t("common.skip")}
      </a>
      <header className="sticky top-0 z-30 bg-brand text-on-brand shadow-md" style={{ paddingTop: "env(safe-area-inset-top)" }}>
        <div className="mx-auto flex h-14 max-w-[1280px] items-center gap-3 px-3 sm:h-16 sm:gap-5 sm:px-6">
          <div className="rounded-md bg-surface px-1.5 py-1">
            <Wordmark to="/" />
          </div>
          <SearchBar className="hidden flex-1 md:flex" />
          <div className="ml-auto flex items-center gap-1 sm:gap-3 md:ml-0">
            <div className="hidden lg:block">
              <LanguageSwitch />
            </div>
            <BellSlot />
            <AccountLink />
            <Link to="/orders" className="hidden h-11 flex-col justify-center rounded-md px-2 leading-tight sm:flex">
              <span className="text-xs opacity-90">{t("shop.nav.returns")}</span>
              <span className="text-sm font-semibold">{t("shop.nav.orders")}</span>
            </Link>
            <CartLink />
          </div>
        </div>
        <div className="px-3 pb-2 md:hidden">
          <SearchBar />
        </div>
        {!bare && (
          <nav aria-label={t("shop.nav.categories")} className="bg-brand-hover">
            <ul className="mx-auto flex max-w-[1280px] gap-1 overflow-x-auto px-3 py-1.5 text-sm font-medium sm:px-6 [scrollbar-width:none]">
              <li>
                <Link to="/search" className="block whitespace-nowrap rounded px-2.5 py-1.5 hover:bg-on-brand/15">
                  {t("shop.cat.all")}
                </Link>
              </li>
              {CATEGORIES.map((c) => (
                <li key={c.id}>
                  <Link to={`/search?category=${c.id}`} className="block whitespace-nowrap rounded px-2.5 py-1.5 hover:bg-on-brand/15">
                    {t(`shop.cat.${c.id}`)}
                  </Link>
                </li>
              ))}
              <li>
                <Link to="/custom" className="block whitespace-nowrap rounded px-2.5 py-1.5 hover:bg-on-brand/15">
                  {t("shop.cat.custom")}
                </Link>
              </li>
              <li>
                <Link to="/search?deals=1" className="block whitespace-nowrap rounded px-2.5 py-1.5 hover:bg-on-brand/15">
                  {t("shop.cat.deals")}
                </Link>
              </li>
              <li className="ml-auto">
                <Link to="/become-a-seller" className="block whitespace-nowrap rounded px-2.5 py-1.5 font-semibold hover:bg-on-brand/15">
                  {t("common.sellOnSangama")}
                </Link>
              </li>
            </ul>
          </nav>
        )}
      </header>
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-[1280px] flex-1 px-3 py-4 sm:px-6 sm:py-6">
        {children}
      </main>
      <footer className="hidden border-t border-line bg-surface-sunken lg:block">
        <div className="mx-auto flex max-w-[1280px] flex-wrap items-center justify-between gap-4 px-6 py-6 text-sm text-ink-muted">
          <p>
            <span className="font-display font-semibold text-brand">SANGAMA</span> · {t("shop.footer.tagline")}
          </p>
          <nav aria-label={t("shop.footer.links")} className="flex gap-4">
            <Link to="/become-a-seller" className="hover:underline">
              {t("common.sellOnSangama")}
            </Link>
            <Link to="/about" className="hover:underline">
              {t("shop.footer.about")}
            </Link>
            <Link to="/privacy" className="hover:underline">
              {t("shop.footer.privacy")}
            </Link>
          </nav>
        </div>
      </footer>
      <nav
        aria-label={t("shop.nav.tabs")}
        className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface lg:hidden"
        style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
      >
        <ul className="grid grid-cols-5">
          {TABS.map(({ to, icon: Icon, key, end }) => (
            <li key={key}>
              <NavLink
                to={to}
                end={end}
                className={({ isActive }) =>
                  cn(
                    "relative flex h-14 flex-col items-center justify-center gap-0.5 text-[11px] font-medium",
                    isActive ? "text-brand" : "text-ink-muted",
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive && <span aria-hidden className="absolute inset-x-4 top-0 h-0.5 rounded-full bg-brand" />}
                    <Icon aria-hidden className="size-5" />
                    {t(`shop.tab.${key}`)}
                    {key === "cart" && n > 0 && (
                      <span
                        aria-hidden
                        className="absolute right-[calc(50%-18px)] top-1.5 min-w-4 rounded-full bg-brand px-1 text-[10px] font-bold leading-4 text-on-brand"
                      >
                        {n}
                      </span>
                    )}
                  </>
                )}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}
