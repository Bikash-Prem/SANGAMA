import "./strings";
import { useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ArrowLeft, Calculator, Check, FileSignature, Store, TrendingUp } from "lucide-react";
import { getCatalog, getMakerMandates, getMe } from "../../api/endpoints";
import { listProducts } from "../shop/api";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { DateField } from "../../components/DateField";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Input } from "../../components/Field";
import { PhotoPlaceholder } from "../../components/PhotoPlaceholder";
import { SegmentedControl } from "../../components/SegmentedControl";
import { CardSkeleton } from "../../components/Skeleton";
import { DESIGN_PHOTOS } from "../../lib/designPhotos";
import { mediaUrl } from "../../lib/media";
import { day, rupees } from "../../lib/format";
import { cn } from "../../lib/cn";
import { getSignals, revokeMandate, signMandate } from "./api";
import { costPrice, workDays } from "./price";

const VALIDITY = ["7", "14", "30"] as const;
const CATEGORY_OF_CRAFT: Record<string, string> = { channapatna: "toys", ilkal: "sarees" };

const isoIn = (days: number) => {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
};

function Section({ n, title, children }: { n: number; title: string; children: React.ReactNode }) {
  return (
    <Card className="p-5">
      <h2 className="flex items-center gap-3 text-[20px] font-semibold text-ink">
        <span aria-hidden className="grid size-8 shrink-0 place-items-center rounded-full bg-brand text-base text-on-brand">
          {n}
        </span>
        {title}
      </h2>
      <div className="mt-4 space-y-4">{children}</div>
    </Card>
  );
}

/** Her signed mandates: what is still open, what is already promised to orders, and a way to withdraw. */
function MyMandates({ makerId, names }: { makerId: string; names: Map<string, string> }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const q = useQuery({ queryKey: ["maker", "mandates", makerId], queryFn: ({ signal }) => getMakerMandates(makerId, signal) });
  if (q.isPending) return <CardSkeleton lines={3} />;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => void q.refetch()} title={t("mandate.mine.error")} />;
  const items = q.data.items;
  if (!items.length) return <p className="text-ink-muted">{t("mandate.mine.empty")}</p>;
  return (
    <ul className="space-y-3">
      {items.map((m) => (
        <MandateRow key={m.mandate_id} m={m} name={names.get(m.design_class) ?? m.design_class} makerId={makerId} lang={lang} />
      ))}
    </ul>
  );
}

function MandateRow({
  m,
  name,
  makerId,
  lang,
}: {
  m: {
    mandate_id: string;
    design_class: string;
    qty: number;
    committed_qty: number;
    ready_by: string;
    floor_paise: number;
    expires_at: string;
    revoked: boolean;
  };
  name: string;
  makerId: string;
  lang: string;
}) {
  const { t } = useTranslation();
  const expired = new Date(m.expires_at) < new Date();
  const withdraw = useAction({
    run: (_: void, key: string) => revokeMandate(m.mandate_id, key),
    invalidate: [["maker", "mandates", makerId]],
    onConflict: "show",
  });
  return (
    <li className="rounded-lg border border-line bg-surface p-4">
      <div className="flex items-start justify-between gap-3">
        <p className="font-semibold text-ink">{name}</p>
        <span
          className={cn(
            "shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold",
            m.revoked ? "bg-surface-sunken text-ink-muted" : expired ? "bg-warn-soft text-warn-ink" : "bg-live-soft text-live-ink",
          )}
        >
          {m.revoked ? t("mandate.mine.withdrawn") : expired ? t("mandate.mine.ended") : t("mandate.mine.active")}
        </span>
      </div>
      <dl className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
        <dt className="text-ink-muted">{t("mandate.mine.pieces")}</dt>
        <dd className="text-ink">{t("mandate.mine.promised", { qty: m.qty, used: m.committed_qty })}</dd>
        <dt className="text-ink-muted">{t("mandate.mine.lowest")}</dt>
        <dd className="text-ink">{rupees(m.floor_paise, lang)}</dd>
        <dt className="text-ink-muted">{t("mandate.mine.readyBy")}</dt>
        <dd className="text-ink">{day(m.ready_by, lang)}</dd>
        <dt className="text-ink-muted">{t("mandate.mine.until")}</dt>
        <dd className="text-ink">{day(m.expires_at, lang)}</dd>
      </dl>
      {!m.revoked && !expired && (
        <div className="mt-3">
          <Button size="sm" variant="ghost" pending={withdraw.pending} onClick={() => void withdraw.run()}>
            {t("mandate.mine.withdraw")}
          </Button>
          {withdraw.error && (
            <p role="alert" className="mt-1 text-sm text-danger">
              {withdraw.error.message}
            </p>
          )}
        </div>
      )}
    </li>
  );
}

export default function MandateForm({ makerId }: { makerId: string }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const qc = useQueryClient();
  const me = useQuery({ queryKey: ["auth", "me"], queryFn: ({ signal }) => getMe(signal) });
  const catalog = useQuery({ queryKey: ["catalog"], queryFn: ({ signal }) => getCatalog(signal) });

  const [design, setDesign] = useState("");
  const [qty, setQty] = useState("");
  const [readyBy, setReadyBy] = useState(isoIn(14));
  const [floor, setFloor] = useState("");
  const [valid, setValid] = useState<(typeof VALIDITY)[number]>("14");
  const [helper, setHelper] = useState(false);
  const [material, setMaterial] = useState("");
  const [perDay, setPerDay] = useState("");
  const [dayPay, setDayPay] = useState("");
  const [retail, setRetail] = useState(false);
  const [retailPrice, setRetailPrice] = useState("");
  const [retailQty, setRetailQty] = useState("");
  const [agreed, setAgreed] = useState(false);
  const [tried, setTried] = useState(false); // errors show after the first Sign press, then update as she types

  const designs = useMemo(() => {
    const all = catalog.data?.designs ?? [];
    const cluster = me.data?.cluster;
    return cluster ? all.filter((d) => d.cluster_id === cluster) : all;
  }, [catalog.data, me.data]);
  const names = useMemo(() => new Map((catalog.data?.designs ?? []).map((d) => [d.design_class, d.name])), [catalog.data]);
  const chosen = designs.find((d) => d.design_class === design);
  const category = chosen ? (CATEGORY_OF_CRAFT[chosen.craft_id] ?? "decor") : "";

  const signals = useQuery({ queryKey: ["signals", design], queryFn: ({ signal }) => getSignals(design, signal), enabled: !!design });
  const shop = useQuery({
    queryKey: ["shop", "products", category],
    queryFn: ({ signal }) => listProducts({ category }, signal),
    enabled: retail && !!category,
  });
  const shopRange = useMemo(() => {
    const prices = (shop.data?.items ?? []).map((p) => p.price_paise);
    return prices.length ? { low: Math.min(...prices), high: Math.max(...prices), n: prices.length } : null;
  }, [shop.data]);

  const cost = costPrice(Number(material), Number(perDay), Number(dayPay));
  const days = workDays(Number(qty), Number(perDay));
  const floorPaise = Math.round(Number(floor) * 100);
  const validUntil = isoIn(Number(valid));

  const sign = useAction({
    run: (_: void, key: string) =>
      signMandate(
        {
          maker_id: makerId,
          design_class: design,
          qty: Number(qty),
          ready_by: readyBy,
          floor_paise: floorPaise,
          valid_days: Number(valid),
        },
        key,
      ),
    invalidate: [
      ["maker", "mandates", makerId],
      ["maker", "pending", makerId],
    ],
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["signals", design] }),
  });

  function check(): Record<string, string> {
    const e: Record<string, string> = {};
    if (!design) e.design = t("mandate.err.design");
    if (!/^\d+$/.test(qty) || Number(qty) < 1) e.qty = t("mandate.err.qty");
    if (!readyBy || readyBy < isoIn(0)) e.readyBy = t("mandate.err.readyBy");
    if (!(Number(floor) >= 1)) e.floor = t("mandate.err.floor");
    if (retail) {
      if (!(Number(retailPrice) >= 1)) e.retailPrice = t("mandate.err.retailPrice");
      else if (Number(retailPrice) < Number(floor)) e.retailPrice = t("mandate.err.retailBelow");
      if (!/^\d+$/.test(retailQty) || Number(retailQty) < 1) e.retailQty = t("mandate.err.retailQty");
    }
    if (!agreed) e.agree = t("mandate.err.agree");
    return e;
  }
  const errors = tried ? check() : {};

  if (sign.result?.status === "CONFIRMED") {
    const sell = new URLSearchParams({
      new: "1",
      title: chosen?.name ?? "",
      category,
      price: retailPrice,
      stock: retailQty,
    });
    return (
      <div className="space-y-5">
        <Card className="p-6 text-center">
          <span aria-hidden className="mx-auto grid size-16 place-items-center rounded-full bg-live-soft text-live-ink">
            <Check className="size-9" />
          </span>
          <h1 className="mt-4 font-display text-h2 font-semibold text-ink">{t("mandate.done.title")}</h1>
          <p className="mt-2 text-ink">
            {t("mandate.done.body", { qty, name: chosen?.name ?? design, price: rupees(floorPaise, lang), date: day(validUntil, lang) })}
          </p>
          <p className="mt-1 text-xs text-ink-muted">{sign.result.mandate_id}</p>
        </Card>
        {retail && (
          <Link
            to={`/sell?${sell.toString()}`}
            className="flex min-h-16 items-center justify-center gap-3 rounded-lg bg-brand px-6 text-[18px] font-semibold text-on-brand hover:bg-brand-hover"
          >
            <Store aria-hidden className="size-6" />
            {t("mandate.done.sell", { qty: retailQty, price: rupees(Math.round(Number(retailPrice) * 100), lang) })}
          </Link>
        )}
        <Link to="/maker" className="block text-center font-semibold text-brand underline-offset-4 hover:underline">
          {t("mandate.done.home")}
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <Link to="/maker" className="inline-flex min-h-12 items-center gap-2 font-semibold text-brand">
        <ArrowLeft aria-hidden className="size-5" />
        {t("mandate.back")}
      </Link>
      <div>
        <h1 className="font-display text-h1 font-semibold text-brand">{t("mandate.title")}</h1>
        <p className="mt-2 text-ink-muted">{t("mandate.lede")}</p>
      </div>

      <form
        noValidate
        onSubmit={(ev) => {
          ev.preventDefault();
          setTried(true);
          if (!Object.keys(check()).length) void sign.run();
        }}
        className="space-y-5"
      >
        <Section n={1} title={t("mandate.s1")}>
          {catalog.isPending ? (
            <CardSkeleton lines={2} />
          ) : catalog.isError ? (
            <ErrorState error={catalog.error} onRetry={() => void catalog.refetch()} title={t("mandate.err.catalog")} />
          ) : !designs.length ? (
            <EmptyState icon={<FileSignature aria-hidden />} title={t("mandate.noDesigns")} body={t("mandate.noDesignsBody")} />
          ) : (
            <fieldset>
              <legend className="sr-only">{t("mandate.s1")}</legend>
              <div className="grid grid-cols-2 gap-3">
                {designs.map((d) => {
                  const sel = d.design_class === design;
                  return (
                    <label
                      key={d.design_class}
                      className={cn(
                        "cursor-pointer rounded-lg bg-surface p-2 has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent",
                        sel ? "border-2 border-brand" : "border border-line",
                      )}
                    >
                      <input
                        type="radio"
                        name="design"
                        value={d.design_class}
                        checked={sel}
                        onChange={() => setDesign(d.design_class)}
                        className="sr-only"
                      />
                      {d.photo || DESIGN_PHOTOS[d.design_class] ? (
                        <img
                          src={mediaUrl(d.photo) ?? DESIGN_PHOTOS[d.design_class]}
                          alt=""
                          className="aspect-[4/3] w-full rounded-md bg-white object-contain"
                        />
                      ) : (
                        <PhotoPlaceholder ratio="4/3" label={d.name} />
                      )}
                      <span className="mt-2 flex items-center justify-between gap-2 px-1 pb-1">
                        <span className="text-base font-semibold text-ink">{d.name}</span>
                        {sel && <Check aria-hidden className="size-5 shrink-0 text-brand" />}
                      </span>
                    </label>
                  );
                })}
              </div>
              {errors.design && (
                <p role="alert" className="mt-2 text-sm text-danger">
                  {errors.design}
                </p>
              )}
            </fieldset>
          )}
        </Section>

        <Section n={2} title={t("mandate.s2")}>
          <p className="text-sm text-ink-muted">{t("mandate.s2Hint")}</p>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label={t("mandate.qty")}
              inputMode="numeric"
              value={qty}
              onChange={(e) => setQty(e.target.value)}
              error={errors.qty}
              required
            />
            <DateField label={t("mandate.readyBy")} value={readyBy} onChange={setReadyBy} min={isoIn(1)} error={errors.readyBy} required />
          </div>
          <Input
            label={t("mandate.floor")}
            helper={t("mandate.floorHint")}
            inputMode="decimal"
            value={floor}
            onChange={(e) => setFloor(e.target.value)}
            error={errors.floor}
            required
          />

          {design && signals.data && (
            <div className="space-y-1 rounded-md bg-data-soft p-3 text-sm text-ink">
              <p className="flex items-center gap-2 font-semibold">
                <TrendingUp aria-hidden className="size-4" />
                {t("mandate.market.title")}
              </p>
              <p>
                {signals.data.price_range
                  ? t("mandate.market.range", {
                      low: rupees(signals.data.price_range.low_paise, lang),
                      high: rupees(signals.data.price_range.high_paise, lang),
                    })
                  : t("mandate.market.noRange")}
              </p>
              <p>{t(`mandate.market.headroom.${signals.data.headroom}`, { defaultValue: "" })}</p>
              {signals.data.my_floor_paise != null && (
                <p>{t("mandate.market.mine", { price: rupees(signals.data.my_floor_paise, lang) })}</p>
              )}
            </div>
          )}

          <div className="rounded-md border border-line">
            <button
              type="button"
              aria-expanded={helper}
              onClick={() => setHelper((h) => !h)}
              className="flex min-h-12 w-full items-center gap-2 px-3 text-left font-semibold text-brand"
            >
              <Calculator aria-hidden className="size-5" />
              {t("mandate.helper.toggle")}
            </button>
            {helper && (
              <div className="space-y-3 border-t border-line p-3">
                <div className="grid gap-3 sm:grid-cols-3">
                  <Input
                    label={t("mandate.helper.material")}
                    inputMode="decimal"
                    value={material}
                    onChange={(e) => setMaterial(e.target.value)}
                  />
                  <Input
                    label={t("mandate.helper.perDay")}
                    inputMode="numeric"
                    value={perDay}
                    onChange={(e) => setPerDay(e.target.value)}
                  />
                  <Input
                    label={t("mandate.helper.dayPay")}
                    inputMode="decimal"
                    value={dayPay}
                    onChange={(e) => setDayPay(e.target.value)}
                  />
                </div>
                {cost != null && (
                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-md bg-surface-sunken p-3">
                    <p className="text-ink">
                      {t("mandate.helper.result", { price: rupees(cost * 100, lang) })}
                      {days != null && <span className="block text-sm text-ink-muted">{t("mandate.helper.days", { days, qty })}</span>}
                    </p>
                    <Button type="button" size="sm" variant="secondary" onClick={() => setFloor(String(cost))}>
                      {t("mandate.helper.use")}
                    </Button>
                  </div>
                )}
              </div>
            )}
          </div>

          <SegmentedControl
            label={t("mandate.valid")}
            value={valid}
            onChange={setValid}
            items={VALIDITY.map((v) => ({ value: v, label: t("mandate.days", { n: v }) }))}
          />
          <p className="-mt-2 text-sm text-ink-muted">{t("mandate.validHint", { date: day(validUntil, lang) })}</p>
        </Section>

        <Section n={3} title={t("mandate.s3")}>
          <label className="flex min-h-12 cursor-pointer items-center gap-3">
            <input
              type="checkbox"
              checked={retail}
              onChange={(e) => setRetail(e.target.checked)}
              className="size-6 accent-[var(--color-brand)]"
            />
            <span className="text-ink">{t("mandate.retail.toggle")}</span>
          </label>
          {retail && (
            <>
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label={t("mandate.retail.price")}
                  helper={floor ? t("mandate.retail.priceHint", { floor: rupees(floorPaise, lang) }) : undefined}
                  inputMode="decimal"
                  value={retailPrice}
                  onChange={(e) => setRetailPrice(e.target.value)}
                  error={errors.retailPrice}
                />
                <Input
                  label={t("mandate.retail.qty")}
                  inputMode="numeric"
                  value={retailQty}
                  onChange={(e) => setRetailQty(e.target.value)}
                  error={errors.retailQty}
                />
              </div>
              {shopRange && (
                <p className="rounded-md bg-data-soft p-3 text-sm text-ink">
                  {t("mandate.retail.shopRange", {
                    n: shopRange.n,
                    category: t(`mandate.category.${category}`),
                    low: rupees(shopRange.low, lang),
                    high: rupees(shopRange.high, lang),
                  })}
                </p>
              )}
            </>
          )}
        </Section>

        <Section n={4} title={t("mandate.s4")}>
          <div className="rounded-md bg-surface-sunken p-4 text-[17px] leading-relaxed text-ink">
            {design && qty && floor ? (
              <p>
                {t("mandate.readBack", {
                  qty,
                  name: chosen?.name ?? design,
                  date: day(readyBy, lang),
                  price: rupees(floorPaise, lang),
                  until: day(validUntil, lang),
                })}
              </p>
            ) : (
              <p className="text-ink-muted">{t("mandate.readBackEmpty")}</p>
            )}
            {retail && retailPrice && retailQty && (
              <p className="mt-2">
                {t("mandate.readBackRetail", { qty: retailQty, price: rupees(Math.round(Number(retailPrice) * 100), lang) })}
              </p>
            )}
          </div>
          <label className="flex cursor-pointer items-start gap-3">
            <input
              type="checkbox"
              checked={agreed}
              onChange={(e) => setAgreed(e.target.checked)}
              className="mt-1 size-6 shrink-0 accent-[var(--color-brand)]"
            />
            <span className="text-ink">{t("mandate.agree")}</span>
          </label>
          {errors.agree && (
            <p role="alert" className="text-sm text-danger">
              {errors.agree}
            </p>
          )}
          {sign.error && (
            <p role="alert" className="text-sm text-danger">
              {sign.error.message}
            </p>
          )}
          <Button
            type="submit"
            size="maker"
            pending={sign.pending}
            pendingLabel={t("mandate.signing")}
            icon={<FileSignature aria-hidden className="size-6" />}
          >
            {t("mandate.sign")}
          </Button>
          <p className="text-sm text-ink-muted">{t("mandate.privacy")}</p>
        </Section>
      </form>

      <section aria-labelledby="mine-h" className="pt-4">
        <h2 id="mine-h" className="text-[20px] font-semibold text-ink">
          {t("mandate.mine.title")}
        </h2>
        <div className="mt-3">
          <MyMandates makerId={makerId} names={names} />
        </div>
      </section>
    </div>
  );
}
