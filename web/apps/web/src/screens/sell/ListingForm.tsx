import "./strings";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { ImagePlus, Loader2, X } from "lucide-react";
import { ApiError } from "../../api/errors";
import { useAction } from "../../api/useAction";
import { AppShell } from "../../components/AppShell";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { DateField } from "../../components/DateField";
import { Input, Textarea } from "../../components/Field";
import { SegmentedControl } from "../../components/SegmentedControl";
import { day, rupees } from "../../lib/format";
import { shrinkPhoto } from "../seller/api";
import { createListing, uploadListingPhoto } from "./api";
import { PhotoThumb } from "./PhotoThumb";
import { SHOP_KEY } from "./Shop";

const isoIn = (d: number) => {
  const x = new Date();
  x.setDate(x.getDate() + d);
  return x.toISOString().slice(0, 10);
};

/** One product, its photos, and the capacity the maker signs. The plain read-back must be confirmed. */
export default function ListingForm() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [desc, setDesc] = useState("");
  const [materials, setMaterials] = useState("");
  const [size, setSize] = useState("");
  const [mode, setMode] = useState<"READY" | "MTO">("MTO");
  const [perWeek, setPerWeek] = useState("");
  const [lead, setLead] = useState("10");
  const [minOrder, setMinOrder] = useState("1");
  const [qty, setQty] = useState("");
  const [readyBy, setReadyBy] = useState(isoIn(14));
  const [price, setPrice] = useState("");
  const [agree, setAgree] = useState(false);
  const [photos, setPhotos] = useState<string[]>([]);
  const [busy, setBusy] = useState(0);
  const [upErr, setUpErr] = useState<string | null>(null);
  const [tried, setTried] = useState(false);
  const file = useRef<HTMLInputElement>(null);

  const floor = Math.round(Number(price) * 100);
  const check = (): Record<string, string> => {
    const e: Record<string, string> = {};
    if (title.trim().length < 3) e.title = t("sell.listing.errName");
    if (!photos.length) e.photos = t("sell.listing.errPhotos");
    if (!/^\d+$/.test(qty) || Number(qty) < 1) e.qty = t("sell.listing.errQty");
    if (readyBy <= isoIn(0)) e.date = t("sell.listing.errDate");
    if (!(Number(price) >= 1)) e.price = t("sell.listing.errPrice");
    if (mode === "MTO" && (!/^\d+$/.test(perWeek) || Number(perWeek) < 1)) e.perWeek = t("sell.listing.errWeek");
    if (!agree) e.agree = t("sell.listing.errAgree");
    return e;
  };
  const errors = tried ? check() : {};

  const save = useAction({
    run: (_: void, key: string) =>
      createListing(
        {
          title: title.trim(),
          description: desc.trim(),
          materials: materials.trim(),
          size: size.trim(),
          mode,
          capacity_per_week: mode === "MTO" ? Number(perWeek) : null,
          lead_time_days: Number(lead) || 0,
          min_order: Math.max(1, Number(minOrder) || 1),
          qty: Number(qty),
          ready_by: readyBy,
          floor_paise: floor,
          photo_ids: photos,
          confirm: true,
        },
        key,
      ),
    invalidate: [SHOP_KEY],
    onSuccess: () => navigate("/seller/shop"),
    onConflict: "show",
  });

  async function add(files: FileList | null) {
    if (!files?.length) return;
    setUpErr(null);
    for (const f of Array.from(files).slice(0, 6 - photos.length)) {
      setBusy((n) => n + 1);
      try {
        const up = await uploadListingPhoto(await shrinkPhoto(f));
        setPhotos((p) => [...p, up.photo_id]);
      } catch (e) {
        setUpErr(e instanceof ApiError ? e.message : t("sell.listing.failed"));
      } finally {
        setBusy((n) => n - 1);
      }
    }
    if (file.current) file.current.value = "";
  }

  return (
    <AppShell>
      <form
        noValidate
        className="mx-auto max-w-2xl space-y-5"
        onSubmit={(ev) => {
          ev.preventDefault();
          setTried(true);
          if (!Object.keys(check()).length) void save.run();
        }}
      >
        <h1 className="font-display text-h1 font-semibold text-brand">{t("sell.listing.title")}</h1>

        <Card className="space-y-5 p-5">
          <h2 className="text-[20px] font-semibold text-ink">{t("sell.listing.s1")}</h2>
          <Input
            label={t("sell.listing.name")}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            error={errors.title}
            required
            maxLength={120}
          />
          <fieldset>
            <legend className="text-sm font-semibold text-ink">{t("sell.listing.photos")}</legend>
            <p className="mt-1 text-sm text-ink-muted">{t("sell.listing.photosHint")}</p>
            <ul className="mt-3 flex flex-wrap gap-3">
              {photos.map((id, i) => (
                <li key={id} className="relative">
                  <PhotoThumb id={id} alt={`${title || "photo"} ${i + 1}`} className="size-24" />
                  <button
                    type="button"
                    onClick={() => setPhotos((p) => p.filter((x) => x !== id))}
                    aria-label={t("sell.listing.remove", { n: i + 1 })}
                    className="absolute right-1 top-1 grid size-8 place-items-center rounded-full bg-ink/80 text-on-brand"
                  >
                    <X aria-hidden className="size-4" />
                  </button>
                </li>
              ))}
              {photos.length < 6 && (
                <li>
                  <label className="grid size-24 cursor-pointer place-items-center rounded-md border-2 border-dashed border-line-strong text-ink-muted has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-accent">
                    {busy ? <Loader2 aria-hidden className="size-6 animate-spin" /> : <ImagePlus aria-hidden className="size-7" />}
                    <span className="sr-only">{t("sell.listing.add")}</span>
                    <input
                      ref={file}
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      multiple
                      className="sr-only"
                      onChange={(e) => void add(e.target.files)}
                    />
                  </label>
                </li>
              )}
            </ul>
            {(upErr || errors.photos) && (
              <p role="alert" className="mt-2 text-sm text-danger">
                {upErr ?? errors.photos}
              </p>
            )}
          </fieldset>
          <Textarea label={t("sell.listing.desc")} value={desc} onChange={(e) => setDesc(e.target.value)} rows={3} maxLength={2000} />
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label={t("sell.listing.materials")} value={materials} onChange={(e) => setMaterials(e.target.value)} maxLength={200} />
            <Input label={t("sell.listing.size")} value={size} onChange={(e) => setSize(e.target.value)} maxLength={120} />
          </div>
        </Card>

        <Card className="space-y-5 p-5">
          <h2 className="text-[20px] font-semibold text-ink">{t("sell.listing.s2")}</h2>
          <div>
            <p className="mb-1.5 text-sm font-semibold text-ink">{t("sell.listing.mode")}</p>
            <SegmentedControl
              label={t("sell.listing.mode")}
              value={mode}
              onChange={setMode}
              items={[
                { value: "MTO", label: t("sell.listing.MTO") },
                { value: "READY", label: t("sell.listing.READY") },
              ]}
            />
          </div>
          {mode === "MTO" && (
            <Input
              label={t("sell.listing.perWeek")}
              inputMode="numeric"
              value={perWeek}
              onChange={(e) => setPerWeek(e.target.value)}
              error={errors.perWeek}
              required
            />
          )}
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label={t("sell.listing.lead")} inputMode="numeric" value={lead} onChange={(e) => setLead(e.target.value)} />
            <Input label={t("sell.listing.minOrder")} inputMode="numeric" value={minOrder} onChange={(e) => setMinOrder(e.target.value)} />
          </div>
        </Card>

        <Card className="space-y-5 p-5">
          <h2 className="text-[20px] font-semibold text-ink">{t("sell.listing.s3")}</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label={t("sell.listing.signedQty")}
              inputMode="numeric"
              value={qty}
              onChange={(e) => setQty(e.target.value)}
              error={errors.qty}
              required
            />
            <DateField
              label={t("sell.listing.readyBy")}
              value={readyBy}
              onChange={setReadyBy}
              min={isoIn(1)}
              error={errors.date}
              required
            />
          </div>
          <Input
            label={t("sell.listing.floor")}
            helper={t("sell.listing.floorHint")}
            inputMode="decimal"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            error={errors.price}
            required
          />
          <p className="rounded-md bg-surface-sunken p-4 text-[18px] leading-relaxed text-ink">
            {qty && price && readyBy
              ? t("sell.listing.readBack", { qty, date: day(readyBy, lang), price: rupees(floor, lang) })
              : t("sell.listing.readBackEmpty")}
          </p>
          <label className="flex cursor-pointer items-start gap-3">
            <input
              type="checkbox"
              checked={agree}
              onChange={(e) => setAgree(e.target.checked)}
              className="mt-1 size-6 shrink-0 accent-[var(--color-brand)]"
            />
            <span className="text-[18px] text-ink">{t("sell.listing.agree")}</span>
          </label>
          {errors.agree && (
            <p role="alert" className="text-sm text-danger">
              {errors.agree}
            </p>
          )}
          {save.error && (
            <p role="alert" className="text-sm text-danger">
              {save.error.message}
            </p>
          )}
          <Button
            type="submit"
            size="maker"
            pending={save.pending}
            pendingLabel={t("sell.listing.submitting")}
            disabledReason={busy > 0 ? t("sell.listing.waitUpload") : null}
          >
            {t("sell.listing.submit")}
          </Button>
        </Card>
      </form>
    </AppShell>
  );
}
