import "./strings";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { BadgeCheck } from "lucide-react";
import { useAction } from "../../api/useAction";
import { AppShell } from "../../components/AppShell";
import { Banner } from "../../components/Banner";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Textarea } from "../../components/Field";
import { CardSkeleton } from "../../components/Skeleton";
import { day } from "../../lib/format";
import { decideMaker, decidePhoto, getQueue, reviewListing, viewProof, type Profile, type Queue } from "./api";
import { PhotoThumb } from "./PhotoThumb";

const KEY = ["sell", "queue"];
const CHECKS = ["verified_in_person", "craft_matches_cluster", "proof_checked", "photos_consented"] as const;

/** A proof photo, opened on demand (opening is logged on the server). */
function ProofImage({ id, alt, label }: { id: string; alt: string; label?: string }) {
  const [src, setSrc] = useState<string | null>(null);
  const [err, setErr] = useState(false);
  if (src) return <img src={src} alt={alt} className="max-h-64 rounded-md border border-line bg-white object-contain" />;
  return (
    <Button type="button" size="sm" variant="secondary" onClick={() => void viewProof(id).then(setSrc, () => setErr(true))}>
      {err ? "!" : (label ?? alt)}
    </Button>
  );
}

function MakerCard({ p }: { p: Profile }) {
  const { t } = useTranslation();
  const [checks, setChecks] = useState<Record<string, boolean>>({ photos_consented: !!p.consents.photos });
  const [note, setNote] = useState("");
  const [needNote, setNeedNote] = useState(false);
  const decide = useAction({
    run: (d: "VERIFIED" | "REJECTED" | "CHANGES", key: string) => decideMaker(p.profile_id, { decision: d, ...checks, note }, key),
    invalidate: [KEY],
    onConflict: "show",
  });
  const go = (d: "VERIFIED" | "REJECTED" | "CHANGES") => {
    if (d !== "VERIFIED" && !note.trim()) return setNeedNote(true);
    setNeedNote(false);
    void decide.run(d);
  };
  return (
    <Card className="space-y-3 p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-[20px] font-semibold text-ink">{p.name}</h3>
        <span className="text-sm text-ink-muted">
          {p.village} · {p.cluster_id}
        </span>
      </div>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        <dt className="text-ink-muted">{t("sell.staff.phone")}</dt>
        <dd className="text-ink">{p.phone_masked}</dd>
        <dt className="text-ink-muted">{t("sell.staff.weekly")}</dt>
        <dd className="text-ink">{p.weekly_capacity}</dd>
        <dt className="text-ink-muted">{t("sell.staff.consents")}</dt>
        <dd className="text-ink">
          {Object.entries(p.consents)
            .map(([k, v]) => `${k}: ${v ? "yes" : "no"}`)
            .join(" · ")}
        </dd>
        {p.story && (
          <>
            <dt className="text-ink-muted">{t("sell.staff.story")}</dt>
            <dd className="text-ink">{p.story}</dd>
          </>
        )}
        <dt className="text-ink-muted">{t("sell.staff.refPerson")}</dt>
        <dd className="text-ink">{p.reference_person || "—"}</dd>
        <dt className="text-ink-muted">{t("sell.staff.credential")}</dt>
        <dd className="text-ink">{p.credential_ref || "—"}</dd>
      </dl>
      <div className="space-y-2">
        <p className="text-sm font-semibold text-ink">{t("sell.staff.workPhotos")}</p>
        <div className="flex flex-wrap gap-2">
          {(p.proof?.work ?? []).map((id, i) => (
            <ProofImage key={id} id={id} alt={`${t("sell.staff.workPhotos")} ${i + 1}`} />
          ))}
        </div>
        {p.proof?.id && (
          <div>
            <p className="text-sm font-semibold text-ink">
              {t("sell.staff.idType")}: {p.id_type}
            </p>
            <ProofImage id={p.proof.id} alt={`${t("sell.staff.idType")} ${p.id_type ?? ""}`} label={t("sell.staff.showId")} />
            <p className="mt-1 text-xs text-ink-muted">{t("sell.staff.idDeleted")}</p>
          </div>
        )}
      </div>
      <fieldset className="space-y-1">
        <legend className="text-sm font-semibold text-ink">{t("sell.staff.checks")}</legend>
        {CHECKS.map((c) => (
          <label key={c} className="flex min-h-11 cursor-pointer items-center gap-3">
            <input
              type="checkbox"
              checked={!!checks[c]}
              onChange={(e) => setChecks((s) => ({ ...s, [c]: e.target.checked }))}
              className="size-5 accent-[var(--color-brand)]"
            />
            <span className="text-ink">{t(`sell.staff.c_${c}`)}</span>
          </label>
        ))}
      </fieldset>
      <Textarea
        label={t("sell.staff.note")}
        value={note}
        onChange={(e) => setNote(e.target.value)}
        rows={2}
        error={needNote ? t("sell.staff.needNote") : null}
      />
      {decide.error && (
        <p role="alert" className="text-sm text-danger">
          {decide.error.message}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <Button pending={decide.pending} onClick={() => go("VERIFIED")}>
          {t("sell.staff.approve")}
        </Button>
        <Button variant="secondary" onClick={() => go("CHANGES")}>
          {t("sell.staff.changes")}
        </Button>
        <Button variant="danger" onClick={() => go("REJECTED")}>
          {t("sell.staff.reject")}
        </Button>
      </div>
    </Card>
  );
}

function PhotoRow({ id, alt, listing }: { id: string; alt: string; listing?: boolean }) {
  const { t } = useTranslation();
  const [reason, setReason] = useState("");
  const [needReason, setNeedReason] = useState(false);
  const act = useAction({ run: (ok: boolean) => decidePhoto(id, ok, reason), invalidate: [KEY] });
  return (
    <li className="flex flex-wrap items-center gap-3">
      <PhotoThumb id={id} alt={alt} className="size-24" />
      <div className="space-y-2">
        <input
          aria-label={t("sell.staff.note")}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          placeholder={needReason ? t("sell.staff.needNote") : t("sell.staff.note")}
          className="h-10 w-56 rounded-md border border-line-strong bg-surface px-3 text-sm"
        />
        <div className="flex gap-2">
          <Button size="sm" pending={act.pending} onClick={() => void act.run(true)}>
            {t("sell.staff.approvePhoto")}
          </Button>
          <Button size="sm" variant="danger" onClick={() => (reason.trim() ? void act.run(false) : setNeedReason(true))}>
            {t("sell.staff.rejectPhoto")}
          </Button>
        </div>
      </div>
      {listing && null}
    </li>
  );
}

function ListingCard({ l }: { l: Queue["listings"][number] }) {
  const { t, i18n } = useTranslation();
  const [reason, setReason] = useState("");
  const [needReason, setNeedReason] = useState(false);
  const act = useAction({ run: (ok: boolean) => reviewListing(l.listing_id, ok, reason), invalidate: [KEY], onConflict: "show" });
  return (
    <Card className="space-y-3 p-5">
      <h3 className="text-[20px] font-semibold text-ink">{l.title}</h3>
      <p className="text-sm text-ink-muted">
        {l.maker} · {l.village}
      </p>
      <p className="text-ink">
        {t("sell.staff.listing", {
          qty: l.qty,
          date: l.ready_by ? day(l.ready_by, i18n.language) : "",
          mode: l.mode,
          days: l.lead_time_days,
        })}
      </p>
      {l.description && <p className="text-ink">{l.description}</p>}
      {(l.materials || l.size) && (
        <p className="text-sm text-ink-muted">
          {l.materials} {l.size && `· ${l.size}`}
        </p>
      )}
      <ul className="space-y-3">
        {l.photos.map((p, i) => (
          <PhotoRow key={p.photo_id} id={p.photo_id} alt={`${l.title} ${i + 1}`} listing />
        ))}
      </ul>
      <Textarea
        label={t("sell.staff.note")}
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        rows={2}
        error={needReason ? t("sell.staff.needNote") : null}
      />
      {act.error && (
        <p role="alert" className="text-sm text-danger">
          {act.error.message}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <Button pending={act.pending} onClick={() => void act.run(true)}>
          {t("sell.staff.approveListing")}
        </Button>
        <Button variant="danger" onClick={() => (reason.trim() ? void act.run(false) : setNeedReason(true))}>
          {t("sell.staff.rejectListing")}
        </Button>
      </div>
    </Card>
  );
}

export default function Staff() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: KEY, queryFn: ({ signal }) => getQueue(signal), refetchInterval: 20_000 });
  const nav = [
    { to: "/coordinator", label: t("kanban.nav"), end: true },
    { to: "/coordinator/shop", label: t("kanban.shopNav") },
    { to: "/coordinator/sellers", label: t("kanban.sellersNav") },
    { to: "/coordinator/reviews", label: t("kanban.reviewsNav") },
  ];
  return (
    <AppShell nav={nav}>
      <h1 className="font-display text-h1 font-semibold text-brand">{t("sell.staff.title")}</h1>
      <Banner variant="synthetic" className="mt-3">
        {t("sell.staff.kycNote")}
      </Banner>
      {q.isPending ? (
        <div className="mt-6">
          <CardSkeleton lines={4} />
        </div>
      ) : q.isError ? (
        <ErrorState className="mt-6" error={q.error} onRetry={() => void q.refetch()} title={t("sell.staff.error")} />
      ) : (
        <div className="mt-6 space-y-8">
          {!q.data.makers.length && !q.data.listings.length && !q.data.photos.length && (
            <EmptyState icon={<BadgeCheck aria-hidden />} title={t("sell.staff.none")} body="" />
          )}
          {q.data.makers.length > 0 && (
            <section className="space-y-4" aria-labelledby="m-h">
              <h2 id="m-h" className="text-[22px] font-semibold text-ink">
                {t("sell.staff.makers")}
              </h2>
              {q.data.makers.map((p) => (
                <MakerCard key={p.profile_id} p={p} />
              ))}
            </section>
          )}
          {q.data.listings.length > 0 && (
            <section className="space-y-4" aria-labelledby="l-h">
              <h2 id="l-h" className="text-[22px] font-semibold text-ink">
                {t("sell.staff.listings")}
              </h2>
              {q.data.listings.map((l) => (
                <ListingCard key={l.listing_id} l={l} />
              ))}
            </section>
          )}
          {q.data.photos.length > 0 && (
            <section className="space-y-4" aria-labelledby="p-h">
              <h2 id="p-h" className="text-[22px] font-semibold text-ink">
                {t("sell.staff.photos")}
              </h2>
              <ul className="space-y-4">
                {q.data.photos.map((p) => (
                  <PhotoRow key={p.photo_id} id={p.photo_id} alt={p.title} />
                ))}
              </ul>
            </section>
          )}
        </div>
      )}
    </AppShell>
  );
}
