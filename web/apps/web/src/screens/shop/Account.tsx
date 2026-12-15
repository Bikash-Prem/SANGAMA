import "./strings";
import { Link, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ChevronRight, LogOut, MapPin, Package, Sparkles, Store } from "lucide-react";
import { homeFor, session, useSession } from "../../auth/session";
import { CurrentUser } from "../../components/CurrentUser";
import { LanguageSwitch } from "../../components/LanguageSwitch";
import { ShopShell } from "./ShopShell";
import { savedAddress } from "./cartStore";

export default function Account() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const provider = useSession((s) => s.provider);
  const addr = savedAddress();
  const links = [
    { to: "/orders", Icon: Package, label: t("shop.account.orders") },
    { to: "/orders?tab=custom", Icon: Sparkles, label: t("shop.account.custom") },
    ...(provider && provider.role !== "buyer" ? [{ to: homeFor(provider.role), Icon: Store, label: t("shop.account.workspace") }] : []),
    {
      to: provider?.role === "maker" ? "/seller/shop" : "/become-a-seller",
      Icon: Store,
      label: provider?.role === "maker" ? t("maker.cards.shop") : t("common.sellOnSangama"),
    },
  ];
  return (
    <ShopShell bare>
      <h1 className="text-h2 font-semibold text-ink">{t("shop.account.title")}</h1>
      {provider ? (
        <CurrentUser className="mt-1 max-w-none" />
      ) : (
        <div className="mt-3 rounded-lg border border-line bg-surface p-4">
          <p className="text-ink">{t("shop.account.signInPrompt")}</p>
          <Link
            to="/signin?next=%2Faccount"
            className="mt-3 inline-flex h-11 items-center rounded-full bg-accent px-6 font-semibold text-ink"
          >
            {t("common.signIn")}
          </Link>
        </div>
      )}
      <ul className="mt-4 divide-y divide-line rounded-lg border border-line bg-surface">
        {links.map(({ to, Icon, label }) => (
          <li key={to}>
            <Link to={to} className="flex h-14 items-center gap-3 px-4 text-ink hover:bg-surface-sunken">
              <Icon aria-hidden className="size-5 text-brand" />
              <span className="flex-1 font-medium">{label}</span>
              <ChevronRight aria-hidden className="size-5 text-ink-muted" />
            </Link>
          </li>
        ))}
        {addr && (
          <li className="flex items-start gap-3 px-4 py-3 text-sm text-ink">
            <MapPin aria-hidden className="mt-0.5 size-5 text-brand" />
            <span>
              <span className="block font-medium">{t("shop.account.address")}</span>
              {addr.name}, {addr.line1}, {addr.city} {addr.pincode}
            </span>
          </li>
        )}
        <li className="flex h-14 items-center gap-3 px-4">
          <span className="flex-1 font-medium text-ink">{t("common.language")}</span>
          <LanguageSwitch />
        </li>
      </ul>
      {provider && (
        <button
          type="button"
          onClick={() => {
            session.getState().signOut();
            nav("/");
          }}
          className="mt-4 inline-flex h-11 items-center gap-2 rounded-md border border-line-strong bg-surface px-4 font-medium text-ink hover:bg-surface-sunken"
        >
          <LogOut aria-hidden className="size-4" />
          {t("common.signOut")}
        </button>
      )}
    </ShopShell>
  );
}
