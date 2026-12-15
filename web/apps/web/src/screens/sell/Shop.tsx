import "./strings";
import { lazy, Suspense, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Hand, IndianRupee, PackageCheck, Plus } from "lucide-react";
import { useAction } from "../../api/useAction";
import { AppShell, type NavItem } from "../../components/AppShell";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { DateField } from "../../components/DateField";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Input } from "../../components/Field";
import { CardSkeleton } from "../../components/Skeleton";
import { cn } from "../../lib/cn";
import { day, rupees } from "../../lib/format";
import { getMyShop, listingAction, newCapacity, type Listing } from "./api";
import { PhotoThumb } from "./PhotoThumb";

const SellerReviews = lazy(() => import("../reviews/SellerReviews").then((m) => ({ default: m.SellerReviews })));

export const SHOP_KEY = ["sell", "shop"];
const isoIn = (d: number) => {
  const x = new Date();
  x.setDate(x.getDate() + d);
  return x.toISOString().slice(0, 10);
};

function Bar({ cap }: { cap: NonNullable<Listing["capacity"]> }) {
  const pct = (n: number) => (cap.qty ? Math.round((n / cap.qty) * 100) : 0);
  return (
    <div role="img" aria-label={`${cap.reserved} / ${cap.qty}`} className="flex h-3 overflow-hidden rounded-full bg-surface-sunken">
      <span className="bg-brand" style={{ width: `${pct(cap.reserved)}%` }} />
      <span className="bg-live" style={{ width: `${pct(cap.remaining)}%` }} />
    </div>
  );
}

function NewCapacity({ l, onDone }: { l: Listing; onDone: () => void }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [qty, setQty] = useState(l.capacity ? String(l.capacity.qty) : "");
  const [date, setDate] = useState(l.capacity?.ready_by ?? isoIn(14));
  const [price, setPrice] = useState(l.capacity ? String(l.capacity.floor_paise / 100) : "");
  const [ok, setOk] = useState(false);
  const save = useAction({
    run: (_: void, key: string) =>
      newCapacity(l.listing_id, { qty: Number(qty), ready_by: date, floor_paise: Math.round(Number(price) * 100), confirm: true }, key),
    invalidate: [SHOP_KEY],
    onSuccess: onDone,
    onConflict: "show",
  });
  const valid = /^\d+$/.test(qty) && Number(qty) > 0 && date > isoIn(0) && Number(price) >= 1;
  return (
    <div className="mt-4 space-y-4 rounded-lg border border-line p-4">
      <h3 className="text-[18px] font-semibold text-ink">{t("sell.shop.cap.title")}</h3>
      <div className="grid gap-4 sm:grid-cols-3">
        <Input label={t("sell.shop.cap.qty")} inputMode="numeric" value={qty} onChange={(e) => setQty(e.target.value)} />
        <DateField label={t("sell.shop.cap.date")} value={date} onChange={setDate} min={isoIn(1)} />
        <Input label={t("sell.shop.cap.price")} inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value)} />
      </div>
      {valid && (
        <p className="rounded-md bg-surface-sunken p-3 text-[17px] text-ink">
          {t("sell.listing.readBack", { qty, date: day(date, lang), price: rupees(Math.round(Number(price) * 100), lang) })}
        </p>
      )}
      <p className="text-sm text-ink-muted">{t("sell.shop.cap.oldKept")}</p>
      <label className="flex min-h-12 cursor-pointer items-center gap-3">
        <input type="checkbox" checked={ok} onChange={(e) => setOk(e.target.checked)} className="size-6 accent-[var(--color-brand)]" />
        <span className="text-ink">{t("sell.listing.agree")}</span>
      </label>
      {save.error && (
        <p role="alert" className="text-sm text-danger">
          {save.error.message}
        </p>
      )}
      <div className="flex gap-3">
        <Button
          size="lg"
          pending={save.pending}
          disabledReason={!valid || !ok ? t("sell.listing.errAgree") : null}
          onClick={() => void save.run()}
        >
          {t("sell.shop.cap.sign")}
        </Button>
        <Button size="lg" variant="ghost" onClick={onDone}>
          {t("sell.shop.cap.cancel")}
        </Button>
      </div>
    </div>
  );
}

function ListingCard({ l }: { l: Listing }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [editing, setEditing] = useState(false);
  const pause = useAction({ run: () => listingAction(l.listing_id, "pause"), invalidate: [SHOP_KEY] });
  const resume = useAction({ run: () => listingAction(l.listing_id, "resume"), invalidate: [SHOP_KEY] });
  const archive = useAction({ run: () => listingAction(l.listing_id, "archive"), invalidate: [SHOP_KEY] });
  const tone =
    l.status === "LIVE"
      ? "bg-live-soft text-live-ink"
      : l.status === "PENDING_REVIEW"
        ? "bg-data-soft text-data"
        : l.status === "PAUSED"
          ? "bg-warn-soft text-warn-ink"
          : "bg-surface-sunken text-ink-muted";
  return (
    <li>
      <Card className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 className="text-[20px] font-semibold text-ink">{l.title}</h2>
            <p className="text-sm text-ink-muted">{l.mode === "READY" ? t("sell.listing.READY") : t("sell.listing.MTO")}</p>
          </div>
          <span className={cn("rounded-full px-3 py-1 text-sm font-semibold", tone)}>{t(`sell.shop.status.${l.status}`)}</span>
        </div>
        {l.status_reason && l.status !== "LIVE" && <p className="mt-2 rounded-md bg-surface-sunken p-3 text-ink">{l.status_reason}</p>}
        <ul className="mt-3 flex flex-wrap gap-3">
          {l.photos.map((p, i) => (
            <li key={p.photo_id} className="text-center">
              <PhotoThumb id={p.photo_id} alt={`${l.title} ${i + 1}`} />
              <span
                className={cn(
                  "mt-1 block text-xs",
                  p.status === "APPROVED" ? "text-live-ink" : p.status === "REJECTED" ? "text-danger" : "text-ink-muted",
                )}
              >
                {p.status === "APPROVED"
                  ? t("sell.shop.photoOk")
                  : p.status === "REJECTED"
                    ? t("sell.shop.photoNo")
                    : t("sell.shop.photoWait")}
              </span>
            </li>
          ))}
        </ul>
        {l.capacity && (
          <div className="mt-4 space-y-2">
            <Bar cap={l.capacity} />
            <dl className="grid grid-cols-3 gap-2 text-center">
              {[
                [t("sell.shop.signed"), l.capacity.qty],
                [t("sell.shop.reserved"), l.capacity.reserved],
                [t("sell.shop.left"), l.capacity.remaining],
              ].map(([k, v]) => (
                <div key={String(k)} className="rounded-md bg-surface-sunken p-2">
                  <dt className="text-sm text-ink-muted">{k}</dt>
                  <dd className="text-[22px] font-semibold text-ink">{v}</dd>
                </div>
              ))}
            </dl>
            <p className="text-sm text-ink-muted">
              {t("sell.shop.by", { date: day(l.capacity.ready_by, lang) })} · {t("sell.shop.lowest")}:{" "}
              {rupees(l.capacity.floor_paise, lang)}
            </p>
          </div>
        )}
        {(pause.error || resume.error || archive.error) && (
          <p role="alert" className="mt-2 text-sm text-danger">
            {(pause.error ?? resume.error ?? archive.error)?.message}
          </p>
        )}
        <div className="mt-4 flex flex-wrap gap-3">
          {l.status === "LIVE" && (
            <Button
              size="lg"
              variant="secondary"
              icon={<Hand aria-hidden className="size-5" />}
              pending={pause.pending}
              onClick={() => void pause.run()}
            >
              {t("sell.shop.full")}
            </Button>
          )}
          {l.status === "PAUSED" && (
            <Button size="lg" pending={resume.pending} onClick={() => void resume.run()}>
              {t("sell.shop.resume")}
            </Button>
          )}
          {["LIVE", "PAUSED", "PENDING_REVIEW"].includes(l.status) && (
            <Button size="lg" variant="ghost" onClick={() => setEditing((v) => !v)}>
              {t("sell.shop.newCap")}
            </Button>
          )}
          {l.status !== "ARCHIVED" && (
            <Button size="lg" variant="ghost" pending={archive.pending} onClick={() => void archive.run()}>
              {t("sell.shop.archive")}
            </Button>
          )}
        </div>
        {editing && <NewCapacity l={l} onDone={() => setEditing(false)} />}
      </Card>
    </li>
  );
}

/** "My shop": my products, what I signed, what is reserved, what is left, and the way to the rest of my work. */
export default function Shop() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: SHOP_KEY, queryFn: ({ signal }) => getMyShop(signal), refetchInterval: 30_000 });
  const nav: NavItem[] = [
    { to: "/maker", label: t("maker.cards.job"), end: true },
    { to: "/seller/shop", label: t("sell.shop.title") },
  ];
  const verified = q.data?.status === "VERIFIED";
  return (
    <AppShell nav={nav}>
      <div className="mx-auto max-w-3xl">
        <h1 className="font-display text-h1 font-semibold text-brand">{t("sell.shop.title")}</h1>
        <p className="mt-2 text-ink-muted">{t("sell.shop.lede")}</p>
        <div className="mt-5 grid gap-3 sm:grid-cols-3">
          {[
            ["/maker", t("sell.shop.links.orders"), <PackageCheck key="o" aria-hidden className="size-6" />],
            ["/maker/earnings", t("sell.shop.links.earn"), <IndianRupee key="e" aria-hidden className="size-6" />],
            ["/maker/mandate", t("sell.shop.links.mandate"), <Plus key="m" aria-hidden className="size-6" />],
          ].map(([to, label, icon]) => (
            <Link
              key={String(to)}
              to={String(to)}
              className="flex min-h-16 items-center gap-3 rounded-lg border border-line bg-surface p-3 font-semibold text-brand hover:bg-brand-soft"
            >
              {icon}
              {label}
            </Link>
          ))}
        </div>
        {q.isPending ? (
          <div className="mt-6">
            <CardSkeleton lines={4} />
          </div>
        ) : q.isError ? (
          <ErrorState className="mt-6" error={q.error} onRetry={() => void q.refetch()} title="" />
        ) : (
          <div className="mt-6">
            {q.data.status === "SUSPENDED" && (
              <p role="status" className="mb-4 rounded-md bg-warn-soft p-3 text-warn-ink">
                {t("sell.shop.suspended", { reason: q.data.status_reason })}
              </p>
            )}
            {!verified && q.data.status !== "SUSPENDED" && (
              <p className="mb-4 rounded-md bg-data-soft p-3 text-ink">{t("sell.shop.notVerified")}</p>
            )}
            {verified && (
              <Link
                to="/seller/listing/new"
                className="inline-flex min-h-16 items-center gap-3 rounded-lg bg-brand px-6 text-[18px] font-semibold text-on-brand hover:bg-brand-hover"
              >
                <Plus aria-hidden className="size-6" />
                {t("sell.shop.add")}
              </Link>
            )}
            {!q.data.listings.length ? (
              <div className="mt-6">
                <EmptyState icon={<PackageCheck aria-hidden />} title={t("sell.shop.empty")} body={t("sell.shop.emptyBody")} />
              </div>
            ) : (
              <ul className="mt-6 space-y-4">
                {q.data.listings.map((l) => (
                  <ListingCard key={l.listing_id} l={l} />
                ))}
              </ul>
            )}
            {verified && (
              <Suspense fallback={null}>
                <SellerReviews />
              </Suspense>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
