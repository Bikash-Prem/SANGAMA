import "./strings";
import { lazy, Suspense, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Banknote, Check, MapPin, PackageX, ShieldCheck, Truck } from "lucide-react";
import { getProduct, listProducts } from "./api";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Skeleton } from "../../components/Skeleton";
import { notify } from "../../api/query";
import { day } from "../../lib/format";
import { cn } from "../../lib/cn";
import { ShopShell } from "./ShopShell";
import { PRODUCTS_KEY } from "./Home";
import { Price, ProductCard } from "./ProductCard";
import { cart, deliveryBy, MAX_QTY } from "./cartStore";
import { mediaUrl } from "../../lib/media";
import { RatingLine } from "../reviews/Rating";

const ReviewsSection = lazy(() => import("../reviews/Reviews").then((m) => ({ default: m.ReviewsSection })));

const CLUSTER_NAME: Record<string, string> = { channapatna: "Channapatna", ilkal: "Ilkal" };

export default function ProductPage() {
  const { t, i18n } = useTranslation();
  const { productId = "" } = useParams();
  const nav = useNavigate();
  const [img, setImg] = useState(0);
  const [qty, setQty] = useState(1);
  const q = useQuery({ queryKey: ["shop", "product", productId], queryFn: ({ signal }) => getProduct(productId, signal) });
  const all = useQuery({ queryKey: PRODUCTS_KEY, queryFn: ({ signal }) => listProducts({}, signal) });
  const p = q.data;

  if (q.isError) {
    const missing = (q.error as { kind?: string }).kind === "not_found";
    return (
      <ShopShell>
        {missing ? (
          <EmptyState icon={<PackageX aria-hidden />} title={t("shop.product.goneTitle")} body={t("shop.product.goneBody")} />
        ) : (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("shop.product.errorTitle")} />
        )}
      </ShopShell>
    );
  }
  if (!p) {
    return (
      <ShopShell>
        <div className="grid gap-6 md:grid-cols-2" aria-busy>
          <Skeleton className="aspect-square w-full" />
          <div className="space-y-3">
            <Skeleton shape="title" className="w-3/4" />
            <Skeleton className="w-1/3" />
            <Skeleton className="h-11 w-full" />
          </div>
        </div>
      </ShopShell>
    );
  }

  const similar = (all.data?.items ?? []).filter((x) => x.category === p.category && x.product_id !== p.product_id);
  const add = () => {
    cart.getState().add(p, qty);
    notify({ tone: "success", text: t("shop.product.added", { title: p.title }) });
  };

  return (
    <ShopShell>
      <nav aria-label={t("shop.product.breadcrumb")} className="mb-3 text-sm text-ink-muted">
        <Link to="/" className="hover:underline">
          {t("shop.tab.home")}
        </Link>{" "}
        ›{" "}
        <Link to={`/search?category=${p.category}`} className="hover:underline">
          {t(`shop.cat.${p.category}`)}
        </Link>
      </nav>
      <div className="grid gap-6 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)_320px]">
        <div>
          <div className="aspect-square overflow-hidden rounded-lg border border-line bg-surface">
            <img src={mediaUrl(p.images[img])} alt={p.title} className="size-full object-contain" />
          </div>
          {p.images.length > 1 && (
            <ul className="mt-2 flex gap-2 overflow-x-auto" aria-label={t("shop.product.photos")}>
              {p.images.map((src, i) => (
                <li key={src}>
                  <button
                    type="button"
                    onClick={() => setImg(i)}
                    aria-label={t("shop.product.photoN", { n: i + 1 })}
                    aria-current={i === img}
                    className={cn("size-16 overflow-hidden rounded-md border-2", i === img ? "border-brand" : "border-line")}
                  >
                    <img src={mediaUrl(src)} alt="" className="size-full object-cover" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div>
          <h1 className="text-h2 font-semibold leading-snug text-ink">{p.title}</h1>
          <RatingLine summary={p.rating} href="#reviews" />
          <p className="mt-1 text-sm text-data">{t("shop.product.from", { cluster: CLUSTER_NAME[p.cluster_id] ?? p.cluster_id })}</p>
          <hr className="my-3 border-line" />
          <Price p={p} size="lg" />
          <p className="text-sm text-ink-muted">{t("shop.product.taxes")}</p>
          <ul className="mt-4 grid grid-cols-3 gap-2 text-center text-xs text-ink">
            <li className="flex flex-col items-center gap-1">
              <Banknote aria-hidden className="size-6 text-brand" />
              {t("shop.product.cod")}
            </li>
            <li className="flex flex-col items-center gap-1">
              <Truck aria-hidden className="size-6 text-brand" />
              {t("shop.product.freeDelivery")}
            </li>
            <li className="flex flex-col items-center gap-1">
              <ShieldCheck aria-hidden className="size-6 text-brand" />
              {t("shop.product.handmade")}
            </li>
          </ul>
          <hr className="my-4 border-line" />
          <h2 className="font-semibold text-ink">{t("shop.product.about")}</h2>
          <ul className="mt-2 space-y-1.5 text-sm text-ink">
            {p.highlights.map((h) => (
              <li key={h} className="flex gap-2">
                <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-live-ink" />
                {h}
              </li>
            ))}
          </ul>
          <p className="mt-4 text-body text-ink">{p.description}</p>
        </div>

        <aside
          aria-label={t("shop.product.buyBox")}
          className="h-fit rounded-lg border border-line bg-surface p-4 md:col-span-2 lg:col-span-1"
        >
          <Price p={p} />
          <p className="mt-2 text-sm text-ink">
            {t("shop.product.deliveryBy")}{" "}
            <time dateTime={deliveryBy()} className="font-semibold">
              {day(deliveryBy(), i18n.language)}
            </time>
          </p>
          <p className="mt-1 flex items-center gap-1 text-sm text-ink-muted">
            <MapPin aria-hidden className="size-4" /> {t("shop.product.shipsFrom", { cluster: CLUSTER_NAME[p.cluster_id] ?? p.cluster_id })}
          </p>
          {p.in_stock ? (
            <p className={cn("mt-3 text-h3 font-semibold", p.stock_left <= 5 ? "text-danger" : "text-live-ink")}>
              {p.stock_left <= 5 ? t("shop.card.onlyLeft", { count: p.stock_left }) : t("shop.product.inStock")}
            </p>
          ) : (
            <p className="mt-3 text-h3 font-semibold text-danger">{t("shop.card.out")}</p>
          )}
          {p.in_stock && (
            <>
              <label className="mt-3 flex items-center gap-2 text-sm text-ink">
                {t("shop.product.qty")}
                <select
                  value={qty}
                  onChange={(e) => setQty(Number(e.target.value))}
                  className="h-10 rounded-md border border-line-strong bg-surface-sunken px-2"
                >
                  {Array.from({ length: Math.min(MAX_QTY, p.stock_left) }, (_, i) => i + 1).map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </label>
              <button
                type="button"
                onClick={add}
                className="mt-3 h-11 w-full rounded-full bg-accent font-semibold text-ink hover:brightness-95"
              >
                {t("shop.product.addToCart")}
              </button>
              <button
                type="button"
                onClick={() => {
                  cart.getState().add(p, qty);
                  nav("/checkout");
                }}
                className="mt-2 h-11 w-full rounded-full bg-brand font-semibold text-on-brand hover:bg-brand-hover"
              >
                {t("shop.product.buyNow")}
              </button>
            </>
          )}
          <p className="mt-3 text-xs text-ink-muted">{t("shop.product.bulkHint")}</p>
          <Link to="/custom" className="text-sm font-medium text-data hover:underline">
            {t("shop.custom.cta")}
          </Link>
        </aside>
      </div>

      <Suspense fallback={null}>
        <ReviewsSection productId={p.product_id} />
      </Suspense>

      {similar.length > 0 && (
        <section aria-labelledby="similar" className="mt-8">
          <h2 id="similar" className="text-h3 font-semibold text-ink">
            {t("shop.product.similar")}
          </h2>
          <ul className="mt-3 flex gap-3 overflow-x-auto pb-1">
            {similar.map((x) => (
              <ProductCard key={x.product_id} p={x} compact />
            ))}
          </ul>
        </section>
      )}
    </ShopShell>
  );
}
