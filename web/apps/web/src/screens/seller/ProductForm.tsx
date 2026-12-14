import "./strings";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { ImagePlus, Loader2, X } from "lucide-react";
import { useAction } from "../../api/useAction";
import { ApiError } from "../../api/errors";
import { Button } from "../../components/Button";
import { Input, Select, Textarea } from "../../components/Field";
import { mediaUrl } from "../../lib/media";
import { CATEGORIES, createProduct, shrinkPhoto, updateProduct, uploadPhoto, type Category, type SellerProduct } from "./api";

export const SELLER_KEY = ["seller", "products"];

type Photo = { id: string; url: string };

const toPaise = (rupees: string) => Math.round(Number(rupees) * 100);
const toRupees = (paise: number | null | undefined) => (paise == null ? "" : String(paise / 100));

/** Add a product, or edit one (`product` given). Photos upload as soon as they are picked. */
export type Prefill = { title?: string; category?: string; price?: string; stock?: string };

export function ProductForm({ product, prefill, onDone }: { product?: SellerProduct; prefill?: Prefill; onDone: () => void }) {
  const { t } = useTranslation();
  const [title, setTitle] = useState(product?.title ?? prefill?.title ?? "");
  const [category, setCategory] = useState<Category>(
    (product?.category as Category) ?? (CATEGORIES.includes(prefill?.category as Category) ? (prefill?.category as Category) : "toys"),
  );
  const [price, setPrice] = useState(product ? toRupees(product.price_paise) : (prefill?.price ?? ""));
  const [mrp, setMrp] = useState(toRupees(product?.mrp_paise));
  const [stock, setStock] = useState(product ? String(product.stock) : (prefill?.stock ?? ""));
  const [description, setDescription] = useState(product?.description ?? "");
  const [highlights, setHighlights] = useState((product?.highlights ?? []).join("\n"));
  const [photos, setPhotos] = useState<Photo[]>(product ? product.photo_ids.map((id, i) => ({ id, url: product.images[i] ?? "" })) : []);
  const [uploading, setUploading] = useState(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const fileRef = useRef<HTMLInputElement>(null);

  const save = useAction({
    run: (_: void, key: string) => {
      const body = {
        title: title.trim(),
        category,
        price_paise: toPaise(price),
        mrp_paise: mrp.trim() ? toPaise(mrp) : null,
        stock: Number(stock),
        description: description.trim(),
        highlights: highlights
          .split("\n")
          .map((h) => h.trim())
          .filter(Boolean)
          .slice(0, 6),
        photo_ids: photos.map((p) => p.id),
      };
      return product ? updateProduct(product.product_id, body, key) : createProduct(body, key);
    },
    invalidate: [SELLER_KEY],
    onSuccess: onDone,
  });

  async function addPhotos(files: FileList | null) {
    if (!files?.length) return;
    setUploadError(null);
    const room = 6 - photos.length;
    for (const file of Array.from(files).slice(0, room)) {
      setUploading((n) => n + 1);
      try {
        const up = await uploadPhoto(await shrinkPhoto(file));
        setPhotos((ps) => [...ps, { id: up.photo_id, url: up.url }]);
      } catch (e) {
        setUploadError(e instanceof ApiError ? e.message : t("seller.form.photoFailed"));
      } finally {
        setUploading((n) => n - 1);
      }
    }
    if (fileRef.current) fileRef.current.value = "";
  }

  function validate(): boolean {
    const e: Record<string, string> = {};
    if (title.trim().length < 3) e.title = t("seller.form.errTitle");
    if (!(Number(price) >= 1)) e.price = t("seller.form.errPrice");
    if (mrp.trim() && !(Number(mrp) >= Number(price))) e.mrp = t("seller.form.errMrp");
    if (!/^\d+$/.test(stock.trim())) e.stock = t("seller.form.errStock");
    if (!photos.length) e.photos = t("seller.form.errPhotos");
    setErrors(e);
    return !Object.keys(e).length;
  }

  return (
    <form
      noValidate
      onSubmit={(ev) => {
        ev.preventDefault();
        if (validate()) void save.run();
      }}
      className="space-y-5"
    >
      <fieldset>
        <legend className="text-sm font-semibold text-ink">{t("seller.form.photos")}</legend>
        <p className="mt-1 text-sm text-ink-muted">{t("seller.form.photosHint")}</p>
        <ul className="mt-3 flex flex-wrap gap-3">
          {photos.map((p, i) => (
            <li key={p.id} className="relative size-24 overflow-hidden rounded-md border border-line bg-white">
              <img src={mediaUrl(p.url)} alt={t("seller.form.photoN", { n: i + 1 })} className="size-full object-cover" />
              <button
                type="button"
                onClick={() => setPhotos((ps) => ps.filter((x) => x.id !== p.id))}
                aria-label={t("seller.form.removePhoto", { n: i + 1 })}
                className="absolute right-1 top-1 grid size-7 place-items-center rounded-full bg-ink/80 text-on-brand hover:bg-ink"
              >
                <X aria-hidden className="size-4" />
              </button>
            </li>
          ))}
          {photos.length < 6 && (
            <li>
              <label className="grid size-24 cursor-pointer place-items-center rounded-md border-2 border-dashed border-line-strong text-ink-muted hover:bg-surface-sunken has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-accent">
                {uploading ? <Loader2 aria-hidden className="size-6 animate-spin" /> : <ImagePlus aria-hidden className="size-6" />}
                <span className="sr-only">{t("seller.form.addPhoto")}</span>
                <input
                  ref={fileRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  multiple
                  className="sr-only"
                  onChange={(e) => void addPhotos(e.target.files)}
                />
              </label>
            </li>
          )}
        </ul>
        {(uploadError || errors.photos) && (
          <p role="alert" className="mt-2 text-sm text-danger">
            {uploadError ?? errors.photos}
          </p>
        )}
      </fieldset>

      <Input
        label={t("seller.form.title")}
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        error={errors.title}
        required
        maxLength={160}
      />
      <Select
        label={t("seller.form.category")}
        value={category}
        onValueChange={(v) => setCategory(v as Category)}
        options={CATEGORIES.map((c) => ({ value: c, label: t(`seller.category.${c}`) }))}
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <Input
          label={t("seller.form.price")}
          inputMode="decimal"
          value={price}
          onChange={(e) => setPrice(e.target.value)}
          error={errors.price}
          required
        />
        <Input
          label={t("seller.form.mrp")}
          helper={t("seller.form.mrpHint")}
          inputMode="decimal"
          value={mrp}
          onChange={(e) => setMrp(e.target.value)}
          error={errors.mrp}
        />
        <Input
          label={t("seller.form.stock")}
          inputMode="numeric"
          value={stock}
          onChange={(e) => setStock(e.target.value)}
          error={errors.stock}
          required
        />
      </div>
      <Textarea
        label={t("seller.form.description")}
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        rows={4}
        maxLength={2000}
      />
      <Textarea
        label={t("seller.form.highlights")}
        helper={t("seller.form.highlightsHint")}
        value={highlights}
        onChange={(e) => setHighlights(e.target.value)}
        rows={3}
      />
      {save.error && (
        <p role="alert" className="text-sm text-danger">
          {save.error.message}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <Button
          type="submit"
          pending={save.pending}
          pendingLabel={t("seller.form.saving")}
          disabledReason={uploading > 0 ? t("seller.form.waitUpload") : null}
        >
          {product ? t("seller.form.saveChanges") : t("seller.form.publish")}
        </Button>
        <Button type="button" variant="ghost" onClick={onDone}>
          {t("seller.form.cancel")}
        </Button>
      </div>
    </form>
  );
}
