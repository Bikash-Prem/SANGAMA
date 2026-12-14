import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ArrowRight, Banknote, Hand, Truck } from "lucide-react";
import { listProducts } from "../../api/endpoints";
import type { Product } from "../../api/schemas";
import { ErrorState } from "../../components/EmptyState";
import { CATEGORIES, ShopShell } from "./ShopShell";
import { CardSkeletons, GRID, ProductCard, off } from "./ProductCard";

export const PRODUCTS_KEY = ["shop", "products"] as const;

function Hero() {
  const { t } = useTranslation();
  const slides = [
    {
      img: "/products/village-figurines.jpg",
      title: t("shop.hero.toysTitle"),
      body: t("shop.hero.toysBody"),
      to: "/search?category=decor",
    },
    {
      img: "/products/ilkal-blue-green.jpg",
      title: t("shop.hero.sareesTitle"),
      body: t("shop.hero.sareesBody"),
      to: "/search?category=sarees",
    },
    { img: "/products/classic-toy-box.jpg", title: t("shop.hero.customTitle"), body: t("shop.hero.customBody"), to: "/custom" },
  ];
  return (
    <section aria-label={t("shop.hero.label")} className="-mx-3 sm:mx-0">
      <ul className="flex snap-x snap-mandatory gap-3 overflow-x-auto px-3 [scrollbar-width:none] sm:px-0">
        {slides.map((s) => (
          <li key={s.to} className="relative w-[88%] shrink-0 snap-center overflow-hidden rounded-xl bg-ink sm:w-[70%] lg:w-[60%]">
            <img src={s.img} alt="" className="h-52 w-full object-cover opacity-80 sm:h-72" />
            <div className="absolute inset-0 bg-gradient-to-r from-ink/90 via-ink/60 to-ink/10" />
            <div className="absolute inset-0 flex max-w-md flex-col justify-end gap-2 p-5 text-on-brand sm:p-8">
              <h2 className="font-display text-[24px] font-semibold leading-tight !text-on-brand sm:text-[32px]">{s.title}</h2>
              <p className="text-sm opacity-90 sm:text-body">{s.body}</p>
              <Link
                to={s.to}
                className="mt-1 inline-flex h-10 w-fit items-center gap-2 rounded-md bg-accent px-4 text-sm font-semibold text-ink"
              >
                {t("shop.hero.cta")} <ArrowRight aria-hidden className="size-4" />
              </Link>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Promises() {
  const { t } = useTranslation();
  const items = [
    { Icon: Banknote, text: t("shop.promise.cod") },
    { Icon: Truck, text: t("shop.promise.delivery") },
    { Icon: Hand, text: t("shop.promise.direct") },
  ];
  return (
    <ul className="grid grid-cols-3 gap-2 rounded-lg border border-line bg-surface p-3 text-center text-xs text-ink sm:text-sm">
      {items.map(({ Icon, text }) => (
        <li key={text} className="flex flex-col items-center gap-1 sm:flex-row sm:justify-center sm:gap-2">
          <Icon aria-hidden className="size-5 text-brand" />
          {text}
        </li>
      ))}
    </ul>
  );
}

function Categories() {
  const { t } = useTranslation();
  return (
    <section aria-labelledby="cats" className="rounded-lg bg-surface p-4">
      <h2 id="cats" className="text-h3 font-semibold text-ink">
        {t("shop.home.shopByCategory")}
      </h2>
      <ul className="mt-3 grid grid-cols-4 gap-3 sm:gap-6 lg:max-w-3xl">
        {[...CATEGORIES, { id: "custom", image: "/products/classic-toy-box.jpg" }].map((c) => (
          <li key={c.id}>
            <Link to={c.id === "custom" ? "/custom" : `/search?category=${c.id}`} className="group block text-center">
              <span className="block aspect-square overflow-hidden rounded-full border border-line bg-surface-sunken">
                <img src={c.image} alt="" loading="lazy" className="size-full object-cover transition-transform group-hover:scale-105" />
              </span>
              <span className="mt-1.5 block text-xs font-medium text-ink sm:text-sm">{t(`shop.cat.${c.id}`)}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Row({ title, items, to }: { title: string; items: Product[]; to: string }) {
  const { t } = useTranslation();
  if (!items.length) return null;
  return (
    <section aria-label={title} className="rounded-lg bg-surface p-4">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="text-h3 font-semibold text-ink">{title}</h2>
        <Link to={to} className="text-sm font-medium text-data hover:underline">
          {t("shop.home.seeAll")}
        </Link>
      </div>
      <ul className="-mx-4 mt-3 flex gap-3 overflow-x-auto px-4 pb-1 [scrollbar-width:thin]">
        {items.map((p) => (
          <ProductCard key={p.product_id} p={p} compact />
        ))}
      </ul>
    </section>
  );
}

function CustomPromo() {
  const { t } = useTranslation();
  return (
    <section className="grid items-center gap-4 overflow-hidden rounded-lg border border-line bg-brand-soft p-5 sm:grid-cols-[1fr_auto]">
      <div>
        <p className="text-sm font-semibold text-brand">{t("shop.custom.eyebrow")}</p>
        <h2 className="mt-1 font-display text-h2 font-semibold text-ink">{t("shop.custom.title")}</h2>
        <p className="mt-1 text-sm text-ink-muted">{t("shop.custom.body")}</p>
      </div>
      <Link
        to="/custom"
        className="inline-flex h-11 items-center justify-center gap-2 rounded-md bg-brand px-5 font-semibold text-on-brand hover:bg-brand-hover"
      >
        {t("shop.custom.cta")} <ArrowRight aria-hidden className="size-4" />
      </Link>
    </section>
  );
}

export default function ShopHome() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: PRODUCTS_KEY, queryFn: ({ signal }) => listProducts({}, signal) });
  const all = q.data?.items ?? [];
  const deals = all.filter((p) => off(p) > 0).sort((a, b) => off(b) - off(a));
  return (
    <ShopShell>
      <div className="space-y-4">
        <Hero />
        <Promises />
        <Categories />
        {q.isError ? (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("shop.home.errorTitle")} />
        ) : q.isPending ? (
          <ul className={GRID} aria-busy>
            <CardSkeletons />
          </ul>
        ) : (
          <>
            <Row title={t("shop.home.deals")} items={deals} to="/search?deals=1" />
            <Row title={t("shop.home.toys")} items={all.filter((p) => p.category === "toys")} to="/search?category=toys" />
            <CustomPromo />
            <Row title={t("shop.home.sarees")} items={all.filter((p) => p.category === "sarees")} to="/search?category=sarees" />
            <Row title={t("shop.home.decor")} items={all.filter((p) => p.category === "decor")} to="/search?category=decor" />
            <section aria-labelledby="all" className="rounded-lg bg-surface p-4">
              <h2 id="all" className="text-h3 font-semibold text-ink">
                {t("shop.home.all")}
              </h2>
              <ul className={`mt-3 ${GRID}`}>
                {all.map((p) => (
                  <ProductCard key={p.product_id} p={p} />
                ))}
              </ul>
            </section>
          </>
        )}
      </div>
    </ShopShell>
  );
}
