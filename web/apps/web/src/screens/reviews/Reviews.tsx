import "./strings";
import { useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { AlertCircle, BadgeCheck, Camera, Check, Flag, FlaskConical, Trash2 } from "lucide-react";
import { useAction } from "../../api/useAction";
import { useSession } from "../../auth/session";
import { Button } from "../../components/Button";
import { Textarea } from "../../components/Field";
import { Skeleton } from "../../components/Skeleton";
import { day } from "../../lib/format";
import { mediaUrl } from "../../lib/media";
import {
  REPORT_REASONS,
  TAGS,
  deleteReview,
  editReview,
  getMine,
  getReviews,
  reportReview,
  uploadPhoto,
  writeReview,
  type Review,
  type Summary,
} from "./api";
import { StarInput, Stars } from "./Stars";

function Breakdown({ summary }: { summary: Summary }) {
  const { t } = useTranslation();
  return (
    <ul className="space-y-1" aria-label={t("reviews.breakdown")}>
      {[5, 4, 3, 2, 1].map((n) => {
        const c = summary.breakdown[String(n)] ?? 0;
        return (
          <li key={n} className="flex items-center gap-2 text-sm">
            <span className="w-16 shrink-0 text-ink">{t("reviews.starsPick", { count: n })}</span>
            <span aria-hidden className="h-2 flex-1 overflow-hidden rounded-full bg-surface-sunken">
              <span className="block h-full rounded-full bg-brand" style={{ width: `${summary.count ? (c / summary.count) * 100 : 0}%` }} />
            </span>
            <span className="w-14 shrink-0 text-right tabular-nums text-ink-muted">{t("reviews.count", { count: c })}</span>
          </li>
        );
      })}
    </ul>
  );
}

function TagList({ tags }: { tags: string[] }) {
  const { t } = useTranslation();
  if (!tags.length) return null;
  return (
    <ul className="mt-2 flex flex-wrap gap-1.5">
      {tags.map((g) => (
        <li key={g} className="rounded-full bg-surface-sunken px-2.5 py-0.5 text-xs text-ink">
          {t(`reviews.tag.${g}`, g)}
        </li>
      ))}
    </ul>
  );
}

function ReportForm({ id, onDone }: { id: string; onDone: () => void }) {
  const { t } = useTranslation();
  const [reason, setReason] = useState("");
  const act = useAction<void, unknown>({ run: (_a, key) => reportReview(id, reason, "", key), onSuccess: onDone });
  return (
    <fieldset className="mt-2 rounded-md border border-line p-3">
      <legend className="px-1 text-sm font-semibold">{t("reviews.report.title")}</legend>
      <div className="space-y-1">
        {REPORT_REASONS.map((r) => (
          <label key={r} className="flex min-h-9 items-center gap-2 text-sm">
            <input
              type="radio"
              name={`rr-${id}`}
              checked={reason === r}
              onChange={() => setReason(r)}
              className="size-4 accent-[var(--color-brand)]"
            />
            {t(`reviews.report.reason.${r}`)}
          </label>
        ))}
      </div>
      <Button
        size="sm"
        variant="secondary"
        className="mt-2"
        pending={act.pending}
        pendingLabel={t("reviews.sending")}
        disabledReason={reason ? null : t("reviews.report.pick")}
        onClick={() => void act.run()}
      >
        {t("reviews.report.send")}
      </Button>
      {act.error && (
        <p role="alert" className="mt-2 text-sm text-danger">
          {act.error.message}
        </p>
      )}
    </fieldset>
  );
}

export function ReviewCard({ r, canReport }: { r: Review; canReport: boolean }) {
  const { t, i18n } = useTranslation();
  const [reporting, setReporting] = useState(false);
  const [reported, setReported] = useState(false);
  return (
    <li className="py-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <Stars value={r.stars} size="sm" />
        <span className="font-semibold text-ink">{r.label}</span>
        {r.verified_order && !r.is_demo && (
          <span className="inline-flex items-center gap-1 text-sm text-live-ink">
            <BadgeCheck aria-hidden className="size-4" />
            {t("reviews.verified")}
          </span>
        )}
      </div>
      {r.is_demo && (
        <p className="mt-1 inline-flex items-center gap-1.5 rounded-md bg-accent-soft px-2 py-1 text-sm text-ink">
          <FlaskConical aria-hidden className="size-4" />
          {i18n.language === "kn" ? r.demo_label_kn : r.demo_label}
        </p>
      )}
      <p className="text-sm text-ink-muted">
        <time dateTime={r.created_at}>{day(r.created_at, i18n.language)}</time>
        {r.edited && ` · ${t("reviews.edited")}`}
      </p>
      {r.text && <p className="mt-2 whitespace-pre-line text-ink">{r.text}</p>}
      <TagList tags={r.tags} />
      {r.photos.length > 0 && (
        <ul className="mt-2 flex gap-2">
          {r.photos.map((p, i) => (
            <li key={p}>
              <img
                src={mediaUrl(p)}
                alt={t("reviews.photoAlt", { n: i + 1, name: r.label })}
                loading="lazy"
                className="size-20 rounded-md object-cover"
              />
            </li>
          ))}
        </ul>
      )}
      {r.reply && (
        <div className="mt-3 rounded-md border-l-4 border-brand bg-surface-sunken p-3">
          <p className="text-sm font-semibold text-ink">{t("reviews.makerReply")}</p>
          <p className="mt-0.5 whitespace-pre-line text-ink">{r.reply.text}</p>
        </div>
      )}
      {canReport && !r.is_demo && (
        <div className="mt-2">
          {reported ? (
            <p role="status" className="flex items-center gap-1.5 text-sm text-live-ink">
              <Check aria-hidden className="size-4" />
              {t("reviews.report.done")}
            </p>
          ) : reporting ? (
            <ReportForm id={r.id} onDone={() => (setReported(true), setReporting(false))} />
          ) : (
            <button
              type="button"
              onClick={() => setReporting(true)}
              className="inline-flex min-h-8 items-center gap-1.5 text-sm text-ink-muted underline-offset-4 hover:text-ink hover:underline"
            >
              <Flag aria-hidden className="size-4" />
              {t("reviews.report.open")}
            </button>
          )}
        </div>
      )}
    </li>
  );
}

function Tags({ value, onChange }: { value: string[]; onChange: (v: string[]) => void }) {
  const { t } = useTranslation();
  return (
    <fieldset>
      <legend className="text-sm font-semibold text-ink">{t("reviews.form.tags")}</legend>
      <div className="mt-1 flex flex-wrap gap-x-4">
        {TAGS.map((g) => (
          <label key={g} className="flex min-h-9 items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={value.includes(g)}
              onChange={(e) => onChange(e.target.checked ? [...value, g] : value.filter((x) => x !== g))}
              className="size-4 accent-[var(--color-brand)]"
            />
            {t(`reviews.tag.${g}`)}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function WriteForm({ productId, orderIds, onDone }: { productId: string; orderIds: string[]; onDone: () => void }) {
  const { t } = useTranslation();
  const [orderId, setOrderId] = useState(orderIds[0] ?? "");
  const [stars, setStars] = useState(0);
  const [text, setText] = useState("");
  const [tags, setTags] = useState<string[]>([]);
  const [photos, setPhotos] = useState<{ id: string; url: string }[]>([]);
  const [consent, setConsent] = useState(false);
  const [showName, setShowName] = useState(false);
  const [upErr, setUpErr] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  const act = useAction<void, Review>({
    run: (_a, key) =>
      writeReview(
        productId,
        { order_id: orderId, stars, text, tags, photo_ids: photos.map((p) => p.id), photo_consent: consent, show_name: showName },
        key,
      ),
    onSuccess: onDone,
  });
  async function pick(files: FileList | null) {
    if (!files?.length) return;
    setUpErr(null);
    setUploading(true);
    try {
      for (const f of Array.from(files).slice(0, 3 - photos.length)) {
        const id = await uploadPhoto(f);
        setPhotos((p) => [...p, { id, url: URL.createObjectURL(f) }]);
      }
    } catch (e) {
      setUpErr((e as Error).message);
    } finally {
      setUploading(false);
      if (file.current) file.current.value = "";
    }
  }
  const reason = stars === 0 ? t("reviews.form.needStars") : photos.length && !consent ? t("reviews.form.needConsent") : null;
  return (
    <form
      className="mt-4 space-y-4 rounded-lg border border-line bg-surface p-4"
      onSubmit={(e) => {
        e.preventDefault();
        void act.run();
      }}
    >
      <h3 className="text-h3 font-semibold text-ink">{t("reviews.form.title")}</h3>
      {orderIds.length > 1 && (
        <div>
          <label htmlFor="rv-order" className="text-sm font-semibold">
            {t("reviews.form.order")}
          </label>
          <select
            id="rv-order"
            value={orderId}
            onChange={(e) => setOrderId(e.target.value)}
            className="mt-1 h-11 w-full rounded-sm border border-line-strong bg-surface px-3"
          >
            {orderIds.map((o) => (
              <option key={o} value={o}>
                {o}
              </option>
            ))}
          </select>
        </div>
      )}
      <StarInput value={stars} onChange={setStars} label={t("reviews.form.stars")} />
      <Textarea
        label={t("reviews.form.text")}
        helper={t("reviews.form.textHelp")}
        maxLength={1000}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <Tags value={tags} onChange={setTags} />
      <div>
        <p className="text-sm font-semibold text-ink">{t("reviews.form.photos")}</p>
        <ul className="mt-1 flex flex-wrap gap-2">
          {photos.map((p, i) => (
            <li key={p.id} className="relative">
              <img src={p.url} alt={t("reviews.form.photoN", { n: i + 1 })} className="size-20 rounded-md object-cover" />
              <button
                type="button"
                aria-label={t("reviews.form.removePhoto", { n: i + 1 })}
                onClick={() => setPhotos(photos.filter((x) => x.id !== p.id))}
                className="absolute -right-2 -top-2 grid size-7 place-items-center rounded-full bg-surface shadow-sm ring-1 ring-line"
              >
                <Trash2 aria-hidden className="size-4" />
              </button>
            </li>
          ))}
        </ul>
        {photos.length < 3 && (
          <>
            <input
              ref={file}
              id="rv-photo"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              multiple
              className="sr-only"
              onChange={(e) => void pick(e.target.files)}
            />
            <label
              htmlFor="rv-photo"
              className="mt-2 inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-md border border-line-strong px-3 font-semibold text-brand focus-within:outline"
            >
              <Camera aria-hidden className="size-5" />
              {uploading ? t("reviews.sending") : t("reviews.form.addPhoto", { left: 3 - photos.length })}
            </label>
          </>
        )}
        {upErr && (
          <p role="alert" className="mt-1 text-sm text-danger">
            {upErr}
          </p>
        )}
        <p className="mt-1 text-sm text-ink-muted">{t("reviews.form.exif")}</p>
        {photos.length > 0 && (
          <label className="mt-2 flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5 size-4 accent-[var(--color-brand)]"
            />
            {t("reviews.form.consent")}
          </label>
        )}
      </div>
      <label className="flex items-start gap-2 text-sm">
        <input
          type="checkbox"
          checked={showName}
          onChange={(e) => setShowName(e.target.checked)}
          className="mt-0.5 size-4 accent-[var(--color-brand)]"
        />
        {t("reviews.form.showName")}
      </label>
      <Button type="submit" size="lg" pending={act.pending} pendingLabel={t("reviews.sending")} disabledReason={reason}>
        {t("reviews.form.submit")}
      </Button>
      {act.error && (
        <p role="alert" className="flex items-start gap-2 text-danger">
          <AlertCircle aria-hidden className="mt-1 size-5 shrink-0" />
          {act.error.message}
        </p>
      )}
    </form>
  );
}

function MineCard({ r, productId }: { r: Review; productId: string }) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [stars, setStars] = useState(r.stars);
  const [text, setText] = useState(r.text);
  const [tags, setTags] = useState(r.tags);
  const done = () => void qc.invalidateQueries({ queryKey: ["reviews", productId] });
  const save = useAction<void, Review>({
    run: (_a, key) => editReview(r.id, { stars, text, tags }, key),
    onSuccess: () => (setEditing(false), done()),
  });
  const del = useAction<void, unknown>({ run: (_a, key) => deleteReview(r.id, key), onSuccess: done });
  const [confirm, setConfirm] = useState(false);
  if (r.status === "DELETED") return null;
  return (
    <div className="mt-4 rounded-lg border border-line bg-surface p-4">
      <h3 className="text-h3 font-semibold text-ink">{t("reviews.mine.title")}</h3>
      {r.status === "HELD" && (
        <p role="status" className="mt-2 rounded-md bg-warn-soft p-3 text-warn-ink">
          {t("reviews.mine.held")}
        </p>
      )}
      {r.status === "HIDDEN" && (
        <p role="status" className="mt-2 rounded-md bg-danger-soft p-3 text-danger">
          {t("reviews.mine.hidden", { why: r.hold_reason ?? "" })}
        </p>
      )}
      {editing ? (
        <div className="mt-3 space-y-3">
          <StarInput value={stars} onChange={setStars} label={t("reviews.form.stars")} />
          <Textarea label={t("reviews.form.text")} maxLength={1000} value={text} onChange={(e) => setText(e.target.value)} />
          <Tags value={tags} onChange={setTags} />
          <div className="flex gap-2">
            <Button pending={save.pending} pendingLabel={t("reviews.sending")} onClick={() => void save.run()}>
              {t("reviews.mine.save")}
            </Button>
            <Button variant="ghost" onClick={() => setEditing(false)}>
              {t("reviews.mine.cancel")}
            </Button>
          </div>
          {save.error && (
            <p role="alert" className="text-danger">
              {save.error.message}
            </p>
          )}
        </div>
      ) : (
        <ul>
          <ReviewCard r={r} canReport={false} />
        </ul>
      )}
      {!editing && (
        <div className="mt-2 flex flex-wrap items-center gap-2">
          {r.can_edit && (
            <Button variant="secondary" size="sm" onClick={() => setEditing(true)}>
              {t("reviews.mine.edit")}
            </Button>
          )}
          {r.can_edit && r.edit_until && (
            <span className="text-sm text-ink-muted">{t("reviews.mine.until", { date: day(r.edit_until, i18n.language) })}</span>
          )}
          {!confirm ? (
            <Button variant="ghost" size="sm" icon={<Trash2 aria-hidden className="size-4" />} onClick={() => setConfirm(true)}>
              {t("reviews.mine.delete")}
            </Button>
          ) : (
            <>
              <span className="text-sm">{t("reviews.mine.sure")}</span>
              <Button variant="danger" size="sm" pending={del.pending} pendingLabel={t("reviews.sending")} onClick={() => void del.run()}>
                {t("reviews.mine.yesDelete")}
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setConfirm(false)}>
                {t("reviews.mine.cancel")}
              </Button>
            </>
          )}
        </div>
      )}
    </div>
  );
}

/** The whole reviews block of a product page: the numbers, the latest reviews, and what this visitor may do. */
export function ReviewsSection({ productId }: { productId: string }) {
  const { t } = useTranslation();
  const role = useSession((s) => s.provider?.role);
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["reviews", productId, "public"], queryFn: ({ signal }) => getReviews(productId, signal) });
  const mine = useQuery({
    queryKey: ["reviews", productId, "mine"],
    queryFn: ({ signal }) => getMine(productId, signal),
    enabled: role === "buyer",
  });
  const [thanks, setThanks] = useState(false);
  const refresh = () => void qc.invalidateQueries({ queryKey: ["reviews", productId] });
  return (
    <section id="reviews" aria-labelledby="rv-h" className="mt-8 scroll-mt-20">
      <h2 id="rv-h" className="text-h3 font-semibold text-ink">
        {t("reviews.title")}
      </h2>
      {q.isPending ? (
        <Skeleton shape="block" className="mt-3 h-32 w-full" />
      ) : q.isError ? (
        <p role="alert" className="mt-3 text-danger">
          {t("reviews.error")}
        </p>
      ) : (
        <div className="mt-3 grid gap-6 md:grid-cols-[260px_1fr]">
          <div>
            {q.data.summary.count === 0 ? (
              <p className="text-ink-muted">{t("reviews.none")}</p>
            ) : (
              <>
                <p className="flex items-center gap-2">
                  <Stars value={q.data.summary.average ?? 0} size="lg" />
                </p>
                <p className="mt-1 text-ink">
                  <span className="text-h2 font-semibold tabular-nums">{q.data.summary.average?.toFixed(1)}</span>{" "}
                  <span className="text-ink-muted">{t("reviews.outOf")}</span>
                </p>
                <p className="mb-2 text-sm text-ink-muted">{t("reviews.basedOn", { count: q.data.summary.count })}</p>
                <Breakdown summary={q.data.summary} />
              </>
            )}
            {role === "buyer" && mine.data && mine.data.can_review && !thanks && (
              <WriteForm productId={productId} orderIds={mine.data.order_ids} onDone={() => (setThanks(true), refresh())} />
            )}
            {thanks && (
              <p role="status" className="mt-4 flex items-center gap-2 rounded-md bg-live-soft p-3 text-live-ink">
                <Check aria-hidden className="size-5" />
                {t("reviews.thanks")}
              </p>
            )}
            {role === "buyer" && mine.data && !mine.data.can_review && mine.data.reviews.length === 0 && (
              <p className="mt-4 text-sm text-ink-muted">{t("reviews.needDelivered")}</p>
            )}
            {!role && (
              <p className="mt-4 text-sm text-ink-muted">
                <Link to="/signin" className="text-brand underline">
                  {t("reviews.signIn")}
                </Link>
              </p>
            )}
          </div>
          <div>
            {mine.data?.reviews.map((r) => (
              <MineCard key={r.id} r={r} productId={productId} />
            ))}
            {q.data.items.length > 0 && (
              <ul className="divide-y divide-line" aria-label={t("reviews.latest")}>
                {q.data.items
                  .filter((r) => !mine.data?.reviews.some((m) => m.id === r.id))
                  .map((r) => (
                    <ReviewCard key={r.id} r={r} canReport={!!role && role !== "admin"} />
                  ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
