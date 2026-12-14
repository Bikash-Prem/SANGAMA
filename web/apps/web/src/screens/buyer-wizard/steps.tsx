import { useTranslation } from "react-i18next";
import { Check, Pencil, PackageSearch } from "lucide-react";
import { Card } from "../../components/Card";
import { DateField } from "../../components/DateField";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Input, Select } from "../../components/Field";
import { PhotoPlaceholder } from "../../components/PhotoPlaceholder";
import { Loading, Skeleton } from "../../components/Skeleton";
import type { Catalog, DesignRow } from "../../api/schemas";
import { cn } from "../../lib/cn";
import { day, num } from "../../lib/format";
import { attrLabel, attrValue } from "./shared";

/** Photos of the starter designs (public/designs). Other designs show the placeholder. */
const DESIGN_PHOTOS: Record<string, string> = {
  "channapatna-rattle-v1": "/designs/channapatna-rattle-v1.jpg",
  "ilkal-saree-v1": "/designs/ilkal-saree-v1.jpg",
};

type Crafts = Catalog["crafts"];

export function labelText(l: unknown): string {
  if (l && typeof l === "object") {
    const o = l as Record<string, unknown>;
    return String(o.label ?? o.name ?? o.type ?? o.kind ?? "");
  }
  return String(l);
}

// ---------------------------------------------------------------- step 1
export function ProductStep({
  catalog,
  loading,
  error,
  onRetry,
  value,
  onChange,
  headingId,
  fieldError,
}: {
  catalog: Catalog | undefined;
  loading: boolean;
  error: unknown;
  onRetry: () => void;
  value: string;
  onChange: (dc: string) => void;
  headingId: string;
  fieldError?: string;
}) {
  const { t } = useTranslation();
  if (loading) {
    return (
      <Loading label={t("buyer-wizard.product.loading")}>
        <div className="grid gap-4 sm:grid-cols-2">
          {[0, 1].map((i) => (
            <div key={i} className="rounded-lg border border-line bg-surface p-3 shadow-sm">
              <Skeleton shape="block" className="aspect-[4/3] w-full" />
              <div className="space-y-2 p-2 pt-4">
                <Skeleton shape="title" className="w-2/3" />
                <Skeleton className="w-4/5" />
                <Skeleton className="w-1/2" />
              </div>
            </div>
          ))}
        </div>
      </Loading>
    );
  }
  if (error) return <ErrorState error={error} onRetry={onRetry} title={t("buyer-wizard.product.errorTitle")} />;
  const designs = catalog?.designs ?? [];
  if (designs.length === 0) {
    return (
      <EmptyState
        icon={<PackageSearch aria-hidden />}
        title={t("buyer-wizard.product.emptyTitle")}
        body={t("buyer-wizard.product.emptyBody")}
      />
    );
  }
  const crafts = new Map(catalog!.crafts.map((c) => [c.craft_id, c]));
  const clusters = new Map(catalog!.clusters.map((c) => [c.cluster_id, c]));
  return (
    <div>
      <div
        role="radiogroup"
        aria-labelledby={headingId}
        aria-describedby={fieldError ? "bw-product-err" : undefined}
        className="grid gap-4 sm:grid-cols-2"
      >
        {designs.map((d) => {
          const sel = d.design_class === value;
          return (
            <label
              key={d.design_class}
              className={cn(
                "group relative block cursor-pointer rounded-lg bg-surface p-3 transition-[box-shadow,transform,border-color] duration-150 ease-out has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent",
                sel
                  ? "border-2 border-brand"
                  : "border border-line shadow-sm hover:-translate-y-px hover:shadow-md motion-reduce:hover:translate-y-0",
              )}
            >
              <input
                type="radio"
                name="design"
                value={d.design_class}
                checked={sel}
                onChange={() => onChange(d.design_class)}
                className="sr-only"
              />
              {DESIGN_PHOTOS[d.design_class] ? (
                <img
                  src={DESIGN_PHOTOS[d.design_class]}
                  alt={d.name}
                  loading="lazy"
                  width={800}
                  height={600}
                  className="aspect-[4/3] w-full rounded-lg bg-white object-contain max-sm:h-30"
                />
              ) : (
                <PhotoPlaceholder ratio="4/3" className="max-sm:!aspect-auto max-sm:h-30" label={t("buyer-wizard.product.photo")} />
              )}
              <div className="p-2 pt-4">
                <div className="flex items-start justify-between gap-3">
                  <span className="text-h3 font-semibold text-ink">{d.name}</span>
                  <span
                    aria-hidden
                    className={cn(
                      "mt-1 grid size-6 shrink-0 place-items-center rounded-full",
                      sel ? "bg-brand text-on-brand" : "ring-1 ring-line-strong",
                    )}
                  >
                    {sel && <Check className="size-3.5" />}
                  </span>
                </div>
                <span className="mt-1 block text-sm text-ink">{crafts.get(d.craft_id)?.name ?? d.craft_id}</span>
                <span className="mt-0.5 block text-sm text-ink-muted">{clusters.get(d.cluster_id)?.name ?? d.cluster_id}</span>
                {d.labels.length > 0 && (
                  <span className="mt-3 flex flex-wrap gap-2">
                    {d.labels.map((l, i) => (
                      <span key={i} className="inline-flex h-6 items-center rounded-full bg-data-soft px-2 text-xs font-semibold text-data">
                        {labelText(l)}
                      </span>
                    ))}
                  </span>
                )}
                <span className="mt-3 block font-mono text-xs text-ink-muted">{d.design_class}</span>
              </div>
            </label>
          );
        })}
      </div>
      {fieldError && (
        <p id="bw-product-err" role="alert" className="mt-3 text-sm text-danger">
          {fieldError}
        </p>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- step 2
export function QuantityStep({
  qty,
  onQty,
  deadline,
  onDeadline,
  minDate,
  qtyError,
  dateError,
}: {
  qty: string;
  onQty: (v: string) => void;
  deadline: string;
  onDeadline: (v: string) => void;
  minDate: string;
  qtyError?: string;
  dateError?: string;
}) {
  const { t } = useTranslation();
  return (
    <div className="grid max-w-md gap-6">
      <Input
        label={t("buyer-wizard.qty.label")}
        required
        inputMode="numeric"
        pattern="[0-9]*"
        autoComplete="off"
        value={qty}
        onChange={(e) => onQty(e.target.value.replace(/[^\d]/g, ""))}
        suffix={t("buyer-wizard.qty.suffix")}
        helper={t("buyer-wizard.qty.helper")}
        error={qtyError}
        inputClassName={qty ? "text-data" : undefined}
      />
      <DateField
        label={t("buyer-wizard.date.label")}
        required
        value={deadline}
        onChange={onDeadline}
        min={minDate}
        helper={t("buyer-wizard.date.helper")}
        error={dateError}
      />
    </div>
  );
}

// ---------------------------------------------------------------- step 3
export function SpecsStep({
  design,
  crafts,
  sourcingDays,
  onSourcingDays,
  sourcingError,
}: {
  design: DesignRow;
  crafts: Crafts;
  sourcingDays: string;
  onSourcingDays: (v: string) => void;
  sourcingError?: string;
}) {
  const { t } = useTranslation();
  const craft = crafts.find((c) => c.craft_id === design.craft_id);
  const schema = craft?.attributes ?? {};
  const keys = Array.from(new Set([...Object.keys(schema), ...Object.keys(design.attributes)]));
  return (
    <div className="grid gap-6">
      <Card variant="sunken" className="p-0 sm:p-0">
        <table className="w-full text-left text-sm">
          <caption className="px-4 pt-4 text-left text-sm text-ink-muted sm:px-6">
            {t("buyer-wizard.specs.caption", { craft: craft?.name ?? design.craft_id })}
          </caption>
          <thead>
            <tr className="border-b border-line">
              <th scope="col" className="px-4 py-3 font-semibold text-ink sm:px-6">
                {t("buyer-wizard.specs.colAttr")}
              </th>
              <th scope="col" className="px-4 py-3 font-semibold text-ink sm:px-6">
                {t("buyer-wizard.specs.colValue")}
              </th>
            </tr>
          </thead>
          <tbody>
            {keys.map((k) => {
              const rule = schema[k];
              const v = attrValue(design.attributes[k]);
              return (
                <tr key={k} className="border-b border-line last:border-b-0 align-top">
                  <th scope="row" className="px-4 py-3 font-normal sm:px-6">
                    <span className="block font-semibold text-ink">{attrLabel(k)}</span>
                    <span className="block text-xs text-ink-muted">
                      {rule?.required ? t("buyer-wizard.specs.required") : t("buyer-wizard.specs.optional")}
                    </span>
                  </th>
                  <td className="px-4 py-3 sm:px-6">
                    {v ? (
                      <span className="flex items-center gap-2 text-ink">
                        <span className="sr-only">{t("buyer-wizard.specs.fixed")}: </span>
                        {v}
                      </span>
                    ) : (
                      <span className="text-ink-muted">{t("buyer-wizard.specs.coordinator")}</span>
                    )}
                    {rule?.enum && rule.enum.length > 0 && (
                      <span className="mt-1 block text-xs text-ink-muted">
                        {t("buyer-wizard.specs.options", { list: rule.enum.join(", ") })}
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </Card>
      <p className="flex items-start gap-2 text-sm text-ink-muted">
        <Pencil aria-hidden className="mt-0.5 size-4 shrink-0" />
        {t("buyer-wizard.specs.note")}
      </p>
      <Select
        className="max-w-xs"
        label={t("buyer-wizard.specs.sourcingLabel")}
        value={sourcingDays}
        onValueChange={onSourcingDays}
        options={[3, 7, 14].map((d) => ({ value: String(d), label: t("buyer-wizard.specs.days", { count: d }) }))}
        helper={t("buyer-wizard.specs.sourcingHelper")}
        error={sourcingError}
      />
    </div>
  );
}

// ---------------------------------------------------------------- step 4
export function ReviewStep({
  design,
  craftName,
  clusterName,
  qty,
  deadline,
  sourcingDays,
  onEdit,
}: {
  design: DesignRow;
  craftName: string;
  clusterName: string;
  qty: number;
  deadline: string;
  sourcingDays: number;
  onEdit: (step: number) => void;
}) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const rows: { label: string; value: React.ReactNode; step: number }[] = [
    {
      label: t("buyer-wizard.review.product"),
      value: (
        <>
          <span className="block font-semibold text-ink">{design.name}</span>
          <span className="block text-sm text-ink-muted">
            {craftName} · {clusterName}
          </span>
        </>
      ),
      step: 0,
    },
    {
      label: t("buyer-wizard.review.qty"),
      value: (
        <>
          <data value={qty} className="font-semibold text-data">
            {num(qty, lang)}
          </data>{" "}
          {t("buyer-wizard.home.pieces")}
        </>
      ),
      step: 1,
    },
    {
      label: t("buyer-wizard.review.date"),
      value: (
        <>
          <time dateTime={deadline} className="font-semibold text-data">
            {day(deadline, lang)}
          </time>
          <span className="block text-sm text-ink-muted">{t("buyer-wizard.review.dateNote")}</span>
        </>
      ),
      step: 1,
    },
    {
      label: t("buyer-wizard.review.sourcing"),
      value: <span className="text-ink">{t("buyer-wizard.specs.days", { count: sourcingDays })}</span>,
      step: 2,
    },
  ];
  return (
    <Card className="p-0 sm:p-0">
      <dl>
        {rows.map((r) => (
          <div
            key={r.label}
            className="relative grid grid-cols-1 gap-x-6 gap-y-1 border-b border-line px-4 py-4 last:border-b-0 sm:grid-cols-[10rem_minmax(0,1fr)_auto] sm:items-start sm:px-6"
          >
            <dt className="text-sm text-ink-muted">{r.label}</dt>
            <dd className="min-w-0 flex-1">{r.value}</dd>
            <dd className="max-sm:absolute max-sm:right-2 max-sm:top-2">
              <button
                type="button"
                onClick={() => onEdit(r.step)}
                className="inline-flex h-11 items-center gap-1.5 rounded-md px-3 text-sm font-semibold text-brand hover:bg-brand-soft"
              >
                <Pencil aria-hidden className="size-4" />
                {t("buyer-wizard.review.change")}
                <span className="sr-only"> {r.label}</span>
              </button>
            </dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}
