import "./strings";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Banknote, CreditCard, Smartphone } from "lucide-react";
import { placeShopOrder } from "./api";
import type { ShopAddress } from "./api";
import { useAction } from "../../api/useAction";
import { Banner } from "../../components/Banner";
import { Button } from "../../components/Button";
import { day, rupees } from "../../lib/format";
import { cn } from "../../lib/cn";
import { ShopShell } from "./ShopShell";
import { cart, cartCount, cartTotal, deliveryBy, saveAddress, savedAddress, useCart } from "./cartStore";
import { mediaUrl } from "../../lib/media";

const EMPTY: ShopAddress = { name: "", phone: "", line1: "", line2: "", city: "", state: "Karnataka", pincode: "" };

function Input({
  id,
  label,
  value,
  onChange,
  error,
  ...rest
}: {
  id: keyof ShopAddress;
  label: string;
  value: string;
  onChange: (v: string) => void;
  error?: string;
} & Omit<React.InputHTMLAttributes<HTMLInputElement>, "onChange" | "value" | "id">) {
  return (
    <div>
      <label htmlFor={`addr-${id}`} className="text-sm font-semibold text-ink">
        {label}
      </label>
      <input
        id={`addr-${id}`}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={!!error}
        aria-describedby={error ? `addr-${id}-err` : undefined}
        className={cn(
          "mt-1 h-11 w-full rounded-md border bg-surface px-3 text-body text-ink",
          error ? "border-danger" : "border-line-strong",
        )}
        {...rest}
      />
      {error && (
        <p id={`addr-${id}-err`} className="mt-1 text-sm text-danger">
          {error}
        </p>
      )}
    </div>
  );
}

export default function Checkout() {
  const { t, i18n } = useTranslation();
  const nav = useNavigate();
  const lines = useCart((s) => s.lines);
  const [a, setA] = useState<ShopAddress>(() => savedAddress() ?? EMPTY);
  const [errors, setErrors] = useState<Partial<Record<keyof ShopAddress, string>>>({});
  const lang = i18n.language;
  const place = useAction({
    run: (_: void, key: string) =>
      placeShopOrder({ items: lines.map((l) => ({ product_id: l.product_id, qty: l.qty })), address: a, payment: "cod" }, key),
    invalidate: [["shop"]],
    onConflict: "show",
    onSuccess: (o) => {
      saveAddress(a);
      cart.getState().clear();
      nav(`/orders/${encodeURIComponent(o.order_id)}?placed=1`, { replace: true });
    },
  });

  if (!lines.length && !place.pending) {
    return (
      <ShopShell bare>
        <p className="text-body text-ink">
          {t("shop.cart.emptyTitle")}{" "}
          <Link to="/" className="text-data underline">
            {t("shop.cart.continue")}
          </Link>
        </p>
      </ShopShell>
    );
  }

  const set = (k: keyof ShopAddress) => (v: string) => setA((x) => ({ ...x, [k]: v }));
  const validate = () => {
    const e: Partial<Record<keyof ShopAddress, string>> = {};
    if (a.name.trim().length < 2) e.name = t("shop.checkout.err.name");
    if (!/^[6-9][0-9]{9}$/.test(a.phone.trim())) e.phone = t("shop.checkout.err.phone");
    if (a.line1.trim().length < 3) e.line1 = t("shop.checkout.err.line1");
    if (a.city.trim().length < 2) e.city = t("shop.checkout.err.city");
    if (!/^[1-9][0-9]{5}$/.test(a.pincode.trim())) e.pincode = t("shop.checkout.err.pincode");
    setErrors(e);
    return Object.keys(e).length === 0;
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (validate()) void place.run();
  };
  const total = cartTotal(lines);
  const pay = [
    { id: "cod", Icon: Banknote, label: t("shop.checkout.cod"), hint: t("shop.checkout.codHint"), on: true },
    { id: "upi", Icon: Smartphone, label: t("shop.checkout.upi"), hint: t("shop.checkout.soon"), on: false },
    { id: "card", Icon: CreditCard, label: t("shop.checkout.card"), hint: t("shop.checkout.soon"), on: false },
  ];

  return (
    <ShopShell bare>
      <h1 className="text-h2 font-semibold text-ink">{t("shop.checkout.title")}</h1>
      <form onSubmit={submit} noValidate className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="space-y-4">
          <section aria-labelledby="addr" className="rounded-lg border border-line bg-surface p-4">
            <h2 id="addr" className="text-h3 font-semibold text-ink">
              1. {t("shop.checkout.address")}
            </h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              <Input
                id="name"
                label={t("shop.checkout.name")}
                value={a.name}
                onChange={set("name")}
                error={errors.name}
                autoComplete="name"
              />
              <Input
                id="phone"
                label={t("shop.checkout.phone")}
                value={a.phone}
                onChange={set("phone")}
                error={errors.phone}
                inputMode="numeric"
                autoComplete="tel-national"
                maxLength={10}
              />
              <div className="sm:col-span-2">
                <Input
                  id="line1"
                  label={t("shop.checkout.line1")}
                  value={a.line1}
                  onChange={set("line1")}
                  error={errors.line1}
                  autoComplete="address-line1"
                />
              </div>
              <div className="sm:col-span-2">
                <Input
                  id="line2"
                  label={t("shop.checkout.line2")}
                  value={a.line2 ?? ""}
                  onChange={set("line2")}
                  autoComplete="address-line2"
                />
              </div>
              <Input
                id="city"
                label={t("shop.checkout.city")}
                value={a.city}
                onChange={set("city")}
                error={errors.city}
                autoComplete="address-level2"
              />
              <Input
                id="pincode"
                label={t("shop.checkout.pincode")}
                value={a.pincode}
                onChange={set("pincode")}
                error={errors.pincode}
                inputMode="numeric"
                autoComplete="postal-code"
                maxLength={6}
              />
              <Input
                id="state"
                label={t("shop.checkout.state")}
                value={a.state ?? ""}
                onChange={set("state")}
                autoComplete="address-level1"
              />
            </div>
          </section>

          <fieldset className="rounded-lg border border-line bg-surface p-4">
            <legend className="px-1 text-h3 font-semibold text-ink">2. {t("shop.checkout.payment")}</legend>
            <ul className="mt-2 space-y-2">
              {pay.map(({ id, Icon, label, hint, on }) => (
                <li key={id}>
                  <label
                    className={cn(
                      "flex items-center gap-3 rounded-md border p-3",
                      on ? "cursor-pointer border-brand bg-brand-soft" : "cursor-not-allowed border-line text-ink-disabled",
                    )}
                  >
                    <input type="radio" name="pay" value={id} checked={on} disabled={!on} readOnly className="size-4 accent-brand" />
                    <Icon aria-hidden className="size-5" />
                    <span className="flex-1">
                      <span className="block font-medium">{label}</span>
                      <span className="block text-xs">{hint}</span>
                    </span>
                  </label>
                </li>
              ))}
            </ul>
          </fieldset>

          <section aria-labelledby="items" className="rounded-lg border border-line bg-surface p-4">
            <h2 id="items" className="text-h3 font-semibold text-ink">
              3. {t("shop.checkout.review")}
            </h2>
            <p className="mt-1 text-sm text-live-ink">
              {t("shop.product.deliveryBy")} {day(deliveryBy(), lang)}
            </p>
            <ul className="mt-2 divide-y divide-line">
              {lines.map((l) => (
                <li key={l.product_id} className="flex items-center gap-3 py-2">
                  <img src={mediaUrl(l.image)} alt="" className="size-14 rounded-md object-cover" />
                  <span className="min-w-0 flex-1 text-sm text-ink">
                    <span className="line-clamp-1">{l.title}</span>
                    <span className="text-ink-muted">{t("shop.checkout.qty", { n: l.qty })}</span>
                  </span>
                  <span className="text-sm font-semibold">{rupees(l.qty * l.price_paise, lang)}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <aside className="h-fit space-y-3 rounded-lg border border-line bg-surface p-4 lg:sticky lg:top-24">
          {place.error && (
            <Banner variant="retry">{place.error.kind === "network" ? t("shop.checkout.err.network") : place.error.message}</Banner>
          )}
          <Button type="submit" pending={place.pending} pendingLabel={t("shop.checkout.placing")} className="w-full rounded-full">
            {t("shop.checkout.place")}
          </Button>
          <dl className="space-y-1 text-sm text-ink">
            <div className="flex justify-between">
              <dt>{t("shop.checkout.items", { count: cartCount(lines) })}</dt>
              <dd>{rupees(total, lang)}</dd>
            </div>
            <div className="flex justify-between">
              <dt>{t("shop.checkout.delivery")}</dt>
              <dd className="text-live-ink">{t("shop.checkout.free")}</dd>
            </div>
            <div className="flex justify-between border-t border-line pt-2 text-h3 font-semibold text-danger">
              <dt>{t("shop.checkout.total")}</dt>
              <dd>{rupees(total, lang)}</dd>
            </div>
          </dl>
          <p className="text-xs text-ink-muted">{t("shop.checkout.payOnDelivery", { amount: rupees(total, lang) })}</p>
        </aside>
      </form>
    </ShopShell>
  );
}
