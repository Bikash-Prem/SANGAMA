import "./strings";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { Package, Plus, Store } from "lucide-react";
import { useSession } from "../../auth/session";
import { useAction } from "../../api/useAction";
import { AppShell, type NavItem } from "../../components/AppShell";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { SegmentedControl } from "../../components/SegmentedControl";
import { CardSkeleton } from "../../components/Skeleton";
import { day, rupees } from "../../lib/format";
import { mediaUrl } from "../../lib/media";
import { cn } from "../../lib/cn";
import { listMyProducts, listSellerOrders, updateProduct, type SellerProduct } from "./api";
import { ProductForm, SELLER_KEY } from "./ProductForm";

const ORDERS_KEY = ["seller", "orders"];

function useNav(): NavItem[] {
  const { t } = useTranslation();
  const role = useSession((s) => s.provider?.role);
  if (role === "maker") {
    return [
      { to: "/maker", label: t("seller.nav.work"), end: true },
      { to: "/sell", label: t("seller.nav.sell") },
    ];
  }
  if (role === "admin") {
    return [
      { to: "/admin", label: t("admin.nav.clusters"), end: true },
      { to: "/sell", label: t("seller.nav.products") },
    ];
  }
  return [
    { to: "/coordinator", label: t("kanban.nav"), end: true },
    { to: "/coordinator/shop", label: t("kanban.shopNav") },
    { to: "/sell", label: t("seller.nav.products") },
  ];
}

function ProductRow({ p, onEdit }: { p: SellerProduct; onEdit: () => void }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const toggle = useAction({
    run: (_: void, key: string) => updateProduct(p.product_id, { active: !p.active }, key),
    invalidate: [SELLER_KEY],
  });
  return (
    <li className="grid grid-cols-[4rem_minmax(0,1fr)] gap-4 rounded-lg border border-line bg-surface p-4 sm:grid-cols-[5rem_minmax(0,1fr)_auto] sm:items-center">
      <img src={mediaUrl(p.images[0])} alt="" className="size-16 rounded-md bg-white object-cover sm:size-20" />
      <div className="min-w-0">
        <p className="line-clamp-2 font-semibold text-ink">{p.title}</p>
        <p className="mt-1 text-sm text-ink">
          {rupees(p.price_paise, lang)}
          {p.mrp_paise && p.mrp_paise > p.price_paise && (
            <span className="ml-2 text-ink-muted line-through">{rupees(p.mrp_paise, lang)}</span>
          )}
        </p>
        <p className={cn("mt-1 text-sm font-semibold", !p.active ? "text-ink-muted" : p.stock > 0 ? "text-live-ink" : "text-danger")}>
          {!p.active ? t("seller.list.hidden") : p.stock > 0 ? t("seller.list.inStock", { n: p.stock }) : t("seller.list.soldOut")}
        </p>
      </div>
      <div className="col-span-2 flex flex-wrap gap-2 sm:col-span-1 sm:justify-end">
        <Button size="sm" variant="secondary" onClick={onEdit}>
          {t("seller.list.edit")}
        </Button>
        <Button size="sm" variant="ghost" pending={toggle.pending} onClick={() => void toggle.run()}>
          {p.active ? t("seller.list.hide") : t("seller.list.show")}
        </Button>
      </div>
    </li>
  );
}

function Products() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  // Arriving from a signed mandate (/sell?new=1&title=...): open the new-product form already filled in.
  const prefill = params.get("new")
    ? Object.fromEntries(["title", "category", "price", "stock"].map((k) => [k, params.get(k) ?? ""]))
    : undefined;
  const [editing, setEditing] = useState<SellerProduct | "new" | null>(prefill ? "new" : null);
  const done = () => {
    setEditing(null);
    if (prefill) setParams({}, { replace: true });
  };
  const q = useQuery({ queryKey: SELLER_KEY, queryFn: ({ signal }) => listMyProducts(signal) });

  if (editing) {
    return (
      <Card className="p-5 sm:p-6">
        <h2 className="font-display text-h2 font-semibold text-ink">
          {editing === "new" ? t("seller.form.newTitle") : t("seller.form.editTitle")}
        </h2>
        <div className="mt-5">
          <ProductForm product={editing === "new" ? undefined : editing} prefill={editing === "new" ? prefill : undefined} onDone={done} />
        </div>
      </Card>
    );
  }
  return (
    <div>
      <Button icon={<Plus aria-hidden className="size-5" />} onClick={() => setEditing("new")}>
        {t("seller.list.add")}
      </Button>
      <div className="mt-5">
        {q.isPending ? (
          <CardSkeleton lines={4} />
        ) : q.isError ? (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("seller.list.error")} />
        ) : !q.data.items.length ? (
          <EmptyState icon={<Store aria-hidden />} title={t("seller.list.emptyTitle")} body={t("seller.list.emptyBody")} />
        ) : (
          <ul className="space-y-3">
            {q.data.items.map((p) => (
              <ProductRow key={p.product_id} p={p} onEdit={() => setEditing(p)} />
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

function Orders() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const q = useQuery({ queryKey: ORDERS_KEY, queryFn: ({ signal }) => listSellerOrders(signal), refetchInterval: 30_000 });
  if (q.isPending) return <CardSkeleton lines={4} />;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("seller.orders.error")} />;
  if (!q.data.items.length) {
    return <EmptyState icon={<Package aria-hidden />} title={t("seller.orders.emptyTitle")} body={t("seller.orders.emptyBody")} />;
  }
  return (
    <ul className="space-y-3">
      {q.data.items.map((o) => (
        <li key={o.order_id} className="rounded-lg border border-line bg-surface p-4">
          <p className="font-semibold text-ink">{t(`seller.status.${o.status}`, { defaultValue: o.status })}</p>
          <ul className="mt-2 space-y-1 text-sm text-ink">
            {o.items.map((x) => (
              <li key={x.product_id}>
                {x.qty} × {x.title}
              </li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-ink-muted">
            {o.order_id} · {day(o.created_at, lang)} · {rupees(o.total_paise, lang)}
          </p>
        </li>
      ))}
    </ul>
  );
}

/** Makers (and cluster staff for them) sell ready-made products in the shop. */
export default function Seller() {
  const { t } = useTranslation();
  const nav = useNav();
  const [tab, setTab] = useState<"products" | "orders">("products");
  return (
    <AppShell nav={nav}>
      <h1 className="font-display text-h1 font-semibold text-brand">{t("seller.title")}</h1>
      <p className="mt-2 max-w-2xl text-ink-muted">{t("seller.lede")}</p>
      <SegmentedControl
        className="mt-6"
        label={t("seller.tabs.label")}
        value={tab}
        onChange={setTab}
        items={[
          { value: "products", label: t("seller.tabs.products") },
          { value: "orders", label: t("seller.tabs.orders") },
        ]}
      />
      <div className="mt-6">{tab === "products" ? <Products /> : <Orders />}</div>
    </AppShell>
  );
}
