import "./strings";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ArrowRight, CalendarCheck, ClipboardList, Users } from "lucide-react";
import { ShopShell } from "./ShopShell";

/** Custom bulk orders: a separate way to buy, kept apart from the shop's ready-made items. */
export default function Custom() {
  const { t } = useTranslation();
  const steps = [
    { Icon: ClipboardList, title: t("shop.customPage.s1"), body: t("shop.customPage.s1b") },
    { Icon: Users, title: t("shop.customPage.s2"), body: t("shop.customPage.s2b") },
    { Icon: CalendarCheck, title: t("shop.customPage.s3"), body: t("shop.customPage.s3b") },
  ];
  return (
    <ShopShell>
      <section className="relative overflow-hidden rounded-xl bg-ink">
        <img src="/products/classic-toy-box.jpg" alt="" className="h-56 w-full object-cover opacity-60 sm:h-72" />
        <div className="absolute inset-0 flex flex-col justify-end gap-2 p-5 text-on-brand sm:p-8">
          <p className="text-sm font-semibold opacity-90">{t("shop.custom.eyebrow")}</p>
          <h1 className="max-w-xl font-display text-[26px] font-semibold leading-tight !text-on-brand sm:text-[36px]">
            {t("shop.customPage.title")}
          </h1>
          <p className="max-w-xl text-sm opacity-90 sm:text-body">{t("shop.customPage.body")}</p>
        </div>
      </section>
      <ol className="mt-4 grid gap-3 sm:grid-cols-3">
        {steps.map(({ Icon, title, body }, i) => (
          <li key={title} className="rounded-lg border border-line bg-surface p-4">
            <Icon aria-hidden className="size-6 text-brand" />
            <p className="mt-2 font-semibold text-ink">
              {i + 1}. {title}
            </p>
            <p className="mt-1 text-sm text-ink-muted">{body}</p>
          </li>
        ))}
      </ol>
      <div className="mt-4 flex flex-wrap gap-3">
        <Link
          to="/custom/new"
          className="inline-flex h-12 items-center gap-2 rounded-md bg-brand px-6 font-semibold text-on-brand hover:bg-brand-hover"
        >
          {t("shop.custom.cta")} <ArrowRight aria-hidden className="size-4" />
        </Link>
        <Link
          to="/orders?tab=custom"
          className="inline-flex h-12 items-center rounded-md border border-line-strong bg-surface px-6 font-semibold text-brand hover:bg-brand-soft"
        >
          {t("shop.customPage.mine")}
        </Link>
      </div>
    </ShopShell>
  );
}
