import "./strings";
import { Link, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Minus, Plus, ShoppingCart, Trash2 } from "lucide-react";
import { EmptyState } from "../../components/EmptyState";
import { rupees } from "../../lib/format";
import { ShopShell } from "./ShopShell";
import { cart, cartCount, cartTotal, MAX_QTY, useCart } from "./cartStore";
import { mediaUrl } from "../../lib/media";

export default function CartPage() {
  const { t, i18n } = useTranslation();
  const nav = useNavigate();
  const lines = useCart((s) => s.lines);
  const n = cartCount(lines);
  const total = cartTotal(lines);
  const lang = i18n.language;

  if (!lines.length) {
    return (
      <ShopShell>
        <EmptyState
          icon={<ShoppingCart aria-hidden />}
          title={t("shop.cart.emptyTitle")}
          body={t("shop.cart.emptyBody")}
          action={
            <Link to="/" className="inline-flex h-11 items-center rounded-md bg-brand px-5 font-semibold text-on-brand">
              {t("shop.cart.continue")}
            </Link>
          }
        />
      </ShopShell>
    );
  }

  const checkout = (
    <div className="rounded-lg border border-line bg-surface p-4">
      <p className="text-h3 text-ink">
        {t("shop.cart.subtotal", { count: n })} <span className="font-semibold">{rupees(total, lang)}</span>
      </p>
      <p className="mt-1 text-sm text-live-ink">{t("shop.cart.freeDelivery")}</p>
      <button
        type="button"
        onClick={() => nav("/checkout")}
        className="mt-3 h-11 w-full rounded-full bg-accent font-semibold text-ink hover:brightness-95"
      >
        {t("shop.cart.proceed", { count: n })}
      </button>
    </div>
  );

  return (
    <ShopShell>
      <h1 className="text-h2 font-semibold text-ink">{t("shop.cart.title")}</h1>
      <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="lg:hidden">{checkout}</div>
        <ul className="divide-y divide-line rounded-lg border border-line bg-surface">
          {lines.map((l) => (
            <li key={l.product_id} className="flex gap-3 p-3 sm:gap-4 sm:p-4">
              <Link
                to={`/item/${encodeURIComponent(l.product_id)}`}
                className="size-24 shrink-0 overflow-hidden rounded-md bg-surface-sunken sm:size-32"
              >
                <img src={mediaUrl(l.image)} alt="" className="size-full object-cover" />
              </Link>
              <div className="min-w-0 flex-1">
                <Link to={`/item/${encodeURIComponent(l.product_id)}`} className="line-clamp-2 font-medium text-ink hover:text-brand">
                  {l.title}
                </Link>
                <p className="mt-1 text-h3 font-semibold text-ink">{rupees(l.price_paise, lang)}</p>
                <p className="text-xs text-live-ink">{t("shop.cart.inStock")}</p>
                <div className="mt-2 flex items-center gap-3">
                  <div className="inline-flex items-center rounded-full border-2 border-accent">
                    <button
                      type="button"
                      aria-label={l.qty === 1 ? t("shop.cart.remove") : t("shop.cart.less")}
                      onClick={() => (l.qty === 1 ? cart.getState().remove(l.product_id) : cart.getState().setQty(l.product_id, l.qty - 1))}
                      className="grid size-9 place-items-center"
                    >
                      {l.qty === 1 ? <Trash2 aria-hidden className="size-4" /> : <Minus aria-hidden className="size-4" />}
                    </button>
                    <span className="w-8 text-center font-semibold" aria-live="polite" aria-label={t("shop.cart.qtyOf", { n: l.qty })}>
                      {l.qty}
                    </span>
                    <button
                      type="button"
                      aria-label={t("shop.cart.more")}
                      disabled={l.qty >= MAX_QTY}
                      onClick={() => cart.getState().setQty(l.product_id, l.qty + 1)}
                      className="grid size-9 place-items-center disabled:opacity-40"
                    >
                      <Plus aria-hidden className="size-4" />
                    </button>
                  </div>
                  <button type="button" onClick={() => cart.getState().remove(l.product_id)} className="text-sm text-data hover:underline">
                    {t("shop.cart.delete")}
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>
        <div className="hidden lg:block">{checkout}</div>
      </div>
    </ShopShell>
  );
}
