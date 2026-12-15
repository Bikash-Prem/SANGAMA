import "./strings";
import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { Check, ImagePlus, Loader2, Mic, MicOff, X } from "lucide-react";
import { session } from "../../auth/session";
import { ApiError } from "../../api/errors";
import { useAction } from "../../api/useAction";
import { AppShell } from "../../components/AppShell";
import { Banner } from "../../components/Banner";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { ErrorState } from "../../components/EmptyState";
import { Input, Select, Textarea } from "../../components/Field";
import { SegmentedControl } from "../../components/SegmentedControl";
import { CardSkeleton } from "../../components/Skeleton";
import { WizardStepper } from "../../components/Stepper";
import { cn } from "../../lib/cn";
import { shrinkPhoto } from "../seller/api";
import {
  CONSENTS,
  deleteProof,
  getMySell,
  saveConsents,
  saveProfile,
  submitProfile,
  uploadProof,
  type ConsentItem,
  type Profile,
} from "./api";

const KEY = ["sell", "me"];

type Recognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }> }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
};
const speechCtor = (): (new () => Recognition) | null => {
  const w = window as unknown as { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
};

function StatusCard({ p, onEdit }: { p: Profile; onEdit: () => void }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const verified = p.status === "VERIFIED";
  const tone = verified ? "bg-live-soft text-live-ink" : p.status === "SUBMITTED" ? "bg-data-soft text-data" : "bg-warn-soft text-warn-ink";
  return (
    <Card className="p-6">
      <p className={cn("inline-block rounded-full px-3 py-1 text-sm font-semibold", tone)}>{p.status}</p>
      <h1 className="mt-3 font-display text-h2 font-semibold text-ink">{t(`sell.apply.status.${p.status}`)}</h1>
      {(p.status === "SUBMITTED" || verified) && <p className="mt-2 text-ink">{t(`sell.apply.status.${p.status}Body`)}</p>}
      {p.status_reason && p.status !== "SUBMITTED" && (
        <p className="mt-3 rounded-md bg-surface-sunken p-3 text-ink">
          <span className="block text-sm font-semibold text-ink-muted">{t("sell.apply.reasonLabel")}</span>
          {p.status_reason}
        </p>
      )}
      <div className="mt-5 flex flex-wrap gap-3">
        {verified && (
          <Button
            size="lg"
            onClick={() => {
              session.getState().signOut(); // the account is a maker now: sign in again to get a maker session
              navigate("/signin?next=" + encodeURIComponent("/seller/shop"));
            }}
          >
            {t("sell.apply.signAgain")}
          </Button>
        )}
        {(p.status === "REJECTED" || p.status === "DRAFT") && (
          <Button size="lg" onClick={onEdit}>
            {t("sell.apply.edit")}
          </Button>
        )}
      </div>
    </Card>
  );
}

function YesNo({ label, value, onChange }: { label: string; value: boolean | null | undefined; onChange: (v: boolean) => void }) {
  const { t } = useTranslation();
  return (
    <fieldset className="rounded-lg border border-line p-4">
      <legend className="px-1 text-[17px] font-semibold text-ink">{label}</legend>
      <div className="mt-2 flex gap-3">
        {[true, false].map((v) => (
          <label
            key={String(v)}
            className={cn(
              "flex min-h-14 flex-1 cursor-pointer items-center justify-center rounded-lg border-2 text-[18px] font-semibold has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent",
              value === v ? "border-brand bg-brand-soft text-brand" : "border-line text-ink",
            )}
          >
            <input type="radio" name={label} checked={value === v} onChange={() => onChange(v)} className="sr-only" />
            {value === v && <Check aria-hidden className="mr-2 size-5" />}
            {v ? t("sell.apply.yes") : t("sell.apply.no")}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function Wizard({ initial, clusters }: { initial: Profile | null; clusters: { cluster_id: string; name: string; craft_id: string }[] }) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [step, setStep] = useState(Math.max(0, Math.min(4, (initial?.step ?? 1) - 1)));
  const [name, setName] = useState(initial?.name ?? "");
  const [village, setVillage] = useState(initial?.village ?? "");
  const [cluster, setCluster] = useState(initial?.cluster_id ?? "");
  const [years, setYears] = useState(initial?.years != null ? String(initial.years) : "");
  const [lang, setLang] = useState<"kn" | "en">(initial?.language === "en" ? "en" : "kn");
  const [weekly, setWeekly] = useState(initial?.weekly_capacity != null ? String(initial.weekly_capacity) : "");
  const [story, setStory] = useState(initial?.story ?? "");
  const [consent, setConsent] = useState<Record<string, boolean | null | undefined>>(initial?.consents ?? {});
  const [refPerson, setRefPerson] = useState(initial?.reference_person ?? "");
  const [credential, setCredential] = useState(initial?.credential_ref ?? "");
  const [idType, setIdType] = useState(initial?.id_type ?? "");
  const [work, setWork] = useState<{ id: string; url?: string }[]>((initial?.proof?.work ?? []).map((id) => ({ id })));
  const [idPhoto, setIdPhoto] = useState<{ id: string; url?: string } | null>(initial?.proof?.id ? { id: initial.proof.id } : null);
  const [busy, setBusy] = useState(0);
  const [upErr, setUpErr] = useState<string | null>(null);
  const [tried, setTried] = useState(false); // errors show after the first Save press, then update as she types
  const [listening, setListening] = useState(false);
  const rec = useRef<Recognition | null>(null);
  const Speech = speechCtor();
  const clusterRow = clusters.find((c) => c.cluster_id === cluster);
  const steps = t("sell.apply.steps", { returnObjects: true }) as unknown as string[];

  useEffect(() => () => rec.current?.stop(), []);

  const fields = () => ({
    name: name.trim(),
    village: village.trim(),
    ...(cluster ? { cluster_id: cluster, craft_id: clusterRow?.craft_id } : {}),
    ...(years.trim() ? { years: Number(years) } : {}),
    language: lang,
    credential_ref: credential.trim(),
    reference_person: refPerson.trim(),
    ...(idType ? { id_type: idType as "AADHAAR" | "PAN" | "VOTER" | "OTHER" } : {}),
    ...(weekly.trim() ? { weekly_capacity: Number(weekly) } : {}),
    story: story.trim(),
  });

  const save = useAction({
    run: async (to: number) => {
      if (step === 2 && consent.id_check != null) await saveConsents({ id_check: consent.id_check });
      if (step === 3) await saveConsents(Object.fromEntries(CONSENTS.filter((c) => consent[c] != null).map((c) => [c, consent[c]])));
      return saveProfile(fields(), to + 1);
    },
    invalidate: [KEY],
    onSuccess: (_, to) => {
      setStep(to);
      setTried(false);
    },
  });
  const submit = useAction({
    run: async () => {
      await saveProfile(fields(), 5);
      return submitProfile();
    },
    invalidate: [KEY],
    onSuccess: () => void qc.invalidateQueries({ queryKey: KEY }),
  });

  function check(): Record<string, string> {
    const e: Record<string, string> = {};
    if (step === 0) {
      if (name.trim().length < 2) e.name = t("sell.apply.missing", { what: t("sell.apply.name") });
      if (!village.trim()) e.village = t("sell.apply.missing", { what: t("sell.apply.village") });
      if (!cluster) e.cluster = t("sell.apply.missing", { what: t("sell.apply.cluster") });
      if (!/^\d+$/.test(weekly) || Number(weekly) < 1) e.weekly = t("sell.apply.missing", { what: t("sell.apply.weekly") });
      if (years.trim() && !/^\d{1,2}$/.test(years)) e.years = t("sell.apply.missing", { what: t("sell.apply.years") });
    }
    if (step === 2) {
      if (!refPerson.trim()) e.ref = t("sell.apply.proof.errRef");
      if (work.length < 2) e.work = t("sell.apply.proof.errWork");
      if (!idPhoto || !idType) e.id = t("sell.apply.proof.errId");
      if (consent.id_check !== true) e.idConsent = t("sell.apply.proof.errConsent");
    }
    if (step === 3 && CONSENTS.some((c) => consent[c] == null)) e.consent = t("sell.apply.consentLede");
    return e;
  }
  const errors = tried ? check() : {};

  function next() {
    setTried(true);
    if (!Object.keys(check()).length) void save.run(step + 1);
  }

  async function addProof(kind: "WORK" | "ID", files: FileList | null) {
    if (!files?.length) return;
    setUpErr(null);
    for (const f of Array.from(files).slice(0, kind === "WORK" ? 4 - work.length : 1)) {
      setBusy((n) => n + 1);
      try {
        const blob = await shrinkPhoto(f);
        const up = await uploadProof(kind, blob);
        const item = { id: up.proof_id, url: URL.createObjectURL(blob) };
        if (kind === "WORK") setWork((w) => [...w, item]);
        else setIdPhoto(item);
      } catch (e) {
        setUpErr(e instanceof ApiError ? e.message : t("sell.apply.proof.uploadFailed"));
      } finally {
        setBusy((n) => n - 1);
      }
    }
  }
  async function removeProof(kind: "WORK" | "ID", id: string) {
    try {
      await deleteProof(id);
      if (kind === "WORK") setWork((w) => w.filter((x) => x.id !== id));
      else setIdPhoto(null);
    } catch (e) {
      setUpErr(e instanceof ApiError ? e.message : t("sell.apply.proof.uploadFailed"));
    }
  }

  function toggleVoice() {
    if (!Speech) return;
    if (listening) {
      rec.current?.stop();
      return;
    }
    const r = new Speech();
    r.lang = i18n.language === "kn" ? "kn-IN" : "en-IN";
    r.continuous = true;
    r.interimResults = false;
    r.onresult = (e) => {
      const last = Array.from(e.results as ArrayLike<ArrayLike<{ transcript: string }>>)
        .map((x) => x[0]?.transcript ?? "")
        .join(" ");
      setStory((s) => (s ? s + " " : "") + last.trim());
    };
    r.onend = () => setListening(false);
    rec.current = r;
    setListening(true);
    r.start(); // the browser turns speech into text; no audio is sent to us or kept
  }

  const err = save.error ?? submit.error;
  return (
    <div className="mx-auto max-w-xl">
      <h1 className="font-display text-h1 font-semibold text-brand">{t("sell.apply.title")}</h1>
      <WizardStepper className="mt-4" steps={steps} current={step} />
      {initial?.status_reason && initial.status === "DRAFT" && (
        <p role="status" className="mt-4 rounded-md bg-warn-soft p-3 text-warn-ink">
          {initial.status_reason}
        </p>
      )}
      <Card className="mt-5 space-y-5 p-5">
        {step === 0 && (
          <>
            <Input
              label={t("sell.apply.name")}
              value={name}
              onChange={(e) => setName(e.target.value)}
              error={errors.name}
              required
              autoComplete="name"
            />
            <Input
              label={t("sell.apply.village")}
              value={village}
              onChange={(e) => setVillage(e.target.value)}
              error={errors.village}
              required
            />
            <Select
              label={t("sell.apply.cluster")}
              value={cluster}
              onValueChange={setCluster}
              placeholder={t("sell.apply.pick")}
              options={clusters.map((c) => ({ value: c.cluster_id, label: c.name }))}
              error={errors.cluster}
              required
            />
            {clusterRow && (
              <p className="-mt-2 text-sm text-ink-muted">
                {t("sell.apply.craft")}: <span className="font-semibold text-ink">{clusterRow.craft_id}</span>
              </p>
            )}
            <Input
              label={t("sell.apply.weekly")}
              helper={t("sell.apply.weeklyHint")}
              inputMode="numeric"
              value={weekly}
              onChange={(e) => setWeekly(e.target.value)}
              error={errors.weekly}
              required
            />
            <Input
              label={t("sell.apply.years")}
              inputMode="numeric"
              value={years}
              onChange={(e) => setYears(e.target.value)}
              error={errors.years}
            />
            <div>
              <p className="mb-1.5 text-sm font-semibold text-ink">{t("sell.apply.language")}</p>
              <SegmentedControl
                label={t("sell.apply.language")}
                value={lang}
                onChange={setLang}
                items={[
                  { value: "kn", label: "ಕನ್ನಡ", lang: "kn" },
                  { value: "en", label: "English", lang: "en" },
                ]}
              />
            </div>
            <p className="text-sm text-ink-muted">{t("sell.apply.phone")}</p>
          </>
        )}
        {step === 1 && (
          <>
            <h2 className="text-[20px] font-semibold text-ink">{t("sell.apply.s2")}</h2>
            <p className="text-ink-muted">{t("sell.apply.storyHint")}</p>
            <Textarea label={t("sell.apply.story")} value={story} onChange={(e) => setStory(e.target.value)} rows={6} maxLength={1500} />
            {Speech ? (
              <div>
                <Button
                  type="button"
                  variant="secondary"
                  size="lg"
                  icon={listening ? <MicOff aria-hidden className="size-5" /> : <Mic aria-hidden className="size-5" />}
                  onClick={toggleVoice}
                >
                  {listening ? t("sell.apply.listening") : t("sell.apply.speak")}
                </Button>
                <p className="mt-2 text-sm text-ink-muted">{t("sell.apply.voiceNote")}</p>
              </div>
            ) : (
              <p className="text-sm text-ink-muted">{t("sell.apply.noVoice")}</p>
            )}
          </>
        )}
        {step === 2 && (
          <>
            <h2 className="text-[20px] font-semibold text-ink">{t("sell.apply.proof.title")}</h2>
            <p className="text-ink-muted">{t("sell.apply.proof.lede")}</p>
            <Input
              label={t("sell.apply.proof.refPerson")}
              helper={t("sell.apply.proof.refHint")}
              value={refPerson}
              onChange={(e) => setRefPerson(e.target.value)}
              error={errors.ref}
              required
            />
            <Input
              label={t("sell.apply.proof.credential")}
              value={credential}
              onChange={(e) => setCredential(e.target.value)}
              maxLength={60}
            />
            <fieldset>
              <legend className="text-sm font-semibold text-ink">{t("sell.apply.proof.workTitle")}</legend>
              <ul className="mt-3 flex flex-wrap gap-3">
                {work.map((w, i) => (
                  <li key={w.id} className="relative">
                    {w.url ? (
                      <img src={w.url} alt={t("sell.apply.proof.workN", { n: i + 1 })} className="size-24 rounded-md object-cover" />
                    ) : (
                      <span className="grid size-24 place-items-center rounded-md bg-surface-sunken text-sm text-ink-muted">
                        <Check aria-hidden className="size-5" /> {i + 1}
                      </span>
                    )}
                    <button
                      type="button"
                      onClick={() => void removeProof("WORK", w.id)}
                      aria-label={t("sell.apply.proof.removeWork", { n: i + 1 })}
                      className="absolute right-1 top-1 grid size-8 place-items-center rounded-full bg-ink/80 text-on-brand"
                    >
                      <X aria-hidden className="size-4" />
                    </button>
                  </li>
                ))}
                {work.length < 4 && (
                  <li>
                    <label className="grid size-24 cursor-pointer place-items-center rounded-md border-2 border-dashed border-line-strong text-ink-muted has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-accent">
                      {busy ? <Loader2 aria-hidden className="size-6 animate-spin" /> : <ImagePlus aria-hidden className="size-7" />}
                      <span className="sr-only">{t("sell.apply.proof.addWork")}</span>
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        multiple
                        className="sr-only"
                        onChange={(e) => {
                          void addProof("WORK", e.target.files);
                          e.target.value = "";
                        }}
                      />
                    </label>
                  </li>
                )}
              </ul>
              {errors.work && (
                <p role="alert" className="mt-2 text-sm text-danger">
                  {errors.work}
                </p>
              )}
            </fieldset>
            <fieldset className="space-y-3 rounded-lg border border-line p-4">
              <legend className="px-1 text-sm font-semibold text-ink">{t("sell.apply.proof.idTitle")}</legend>
              <p className="text-sm text-ink-muted">{t("sell.apply.proof.idHint")}</p>
              <Select
                label={t("sell.apply.proof.idType")}
                value={idType}
                onValueChange={setIdType}
                placeholder={t("sell.apply.pick")}
                options={["AADHAAR", "PAN", "VOTER", "OTHER"].map((k) => ({ value: k, label: t(`sell.apply.proof.${k}`) }))}
              />
              {idPhoto ? (
                <div className="flex items-center gap-3">
                  <span className="flex items-center gap-2 font-semibold text-live-ink">
                    <Check aria-hidden className="size-5" />
                    {t("sell.apply.proof.idDone")}
                  </span>
                  <Button type="button" size="sm" variant="ghost" onClick={() => void removeProof("ID", idPhoto.id)}>
                    {t("sell.apply.proof.removeId")}
                  </Button>
                </div>
              ) : (
                <label className="inline-flex min-h-14 cursor-pointer items-center gap-2 rounded-lg border-2 border-dashed border-line-strong px-4 font-semibold text-brand has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-accent">
                  {busy ? <Loader2 aria-hidden className="size-5 animate-spin" /> : <ImagePlus aria-hidden className="size-5" />}
                  {t("sell.apply.proof.addId")}
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="sr-only"
                    onChange={(e) => {
                      void addProof("ID", e.target.files);
                      e.target.value = "";
                    }}
                  />
                </label>
              )}
              {errors.id && (
                <p role="alert" className="text-sm text-danger">
                  {errors.id}
                </p>
              )}
              <YesNo
                label={t("sell.apply.proof.consent")}
                value={consent.id_check}
                onChange={(v) => setConsent((s) => ({ ...s, id_check: v }))}
              />
              {errors.idConsent && (
                <p role="alert" className="text-sm text-danger">
                  {errors.idConsent}
                </p>
              )}
              <p className="text-sm text-ink-muted">{t("sell.apply.proof.stored")}</p>
            </fieldset>
            {upErr && (
              <p role="alert" className="text-sm text-danger">
                {upErr}
              </p>
            )}
          </>
        )}
        {step === 3 && (
          <>
            <h2 className="text-[20px] font-semibold text-ink">{t("sell.apply.s3")}</h2>
            <p className="text-ink-muted">{t("sell.apply.consentLede")}</p>
            {CONSENTS.map((c: ConsentItem) => (
              <YesNo key={c} label={t(`sell.apply.c_${c}`)} value={consent[c]} onChange={(v) => setConsent((s) => ({ ...s, [c]: v }))} />
            ))}
            {errors.consent && (
              <p role="alert" className="text-sm text-danger">
                {errors.consent}
              </p>
            )}
          </>
        )}
        {step === 4 && (
          <>
            <h2 className="text-[20px] font-semibold text-ink">{t("sell.apply.s4")}</h2>
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-[17px]">
              <dt className="text-ink-muted">{t("sell.apply.reviewRow.name")}</dt>
              <dd className="text-ink">{name}</dd>
              <dt className="text-ink-muted">{t("sell.apply.reviewRow.place")}</dt>
              <dd className="text-ink">{village}</dd>
              <dt className="text-ink-muted">{t("sell.apply.reviewRow.cluster")}</dt>
              <dd className="text-ink">{clusterRow?.name}</dd>
              <dt className="text-ink-muted">{t("sell.apply.reviewRow.weekly")}</dt>
              <dd className="text-ink">{t("sell.apply.weeklyUnit", { n: weekly })}</dd>
              <dt className="text-ink-muted">{t("sell.apply.reviewRow.consents")}</dt>
              <dd className="text-ink">
                {CONSENTS.map((c) => (
                  <span key={c} className="block">
                    {consent[c] ? "✓" : "✕"} {t(`sell.apply.c_${c}`)}
                  </span>
                ))}
              </dd>
            </dl>
            <Banner variant="synthetic">{t("sell.apply.kyc")}</Banner>
          </>
        )}
        {err && (
          <p role="alert" className="text-sm text-danger">
            {err instanceof ApiError ? err.message : String(err)}
          </p>
        )}
        <div className="flex gap-3">
          {step > 0 && (
            <Button type="button" variant="secondary" size="lg" onClick={() => setStep(step - 1)}>
              {t("sell.apply.back")}
            </Button>
          )}
          {step < 4 ? (
            <Button
              type="button"
              size="lg"
              className="flex-1"
              pending={save.pending}
              pendingLabel={t("sell.apply.saving")}
              disabledReason={busy > 0 ? t("sell.listing.waitUpload") : null}
              onClick={next}
            >
              {t("sell.apply.next")}
            </Button>
          ) : (
            <Button
              type="button"
              size="lg"
              className="flex-1"
              pending={submit.pending}
              pendingLabel={t("sell.apply.sending")}
              onClick={() => void submit.run()}
            >
              {t("sell.apply.submit")}
            </Button>
          )}
        </div>
      </Card>
    </div>
  );
}

/** Onboarding: four short steps, saved as you go (leave and come back), then a status page. */
export default function Apply() {
  const q = useQuery({ queryKey: KEY, queryFn: ({ signal }) => getMySell(signal) });
  const [editing, setEditing] = useState(false);
  const p = q.data?.profile ?? null;
  return (
    <AppShell>
      {q.isPending ? (
        <CardSkeleton lines={5} />
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} title="" />
      ) : p && p.status !== "DRAFT" && !(editing && p.status === "REJECTED") ? (
        <div className="mx-auto max-w-xl">
          <StatusCard p={p} onEdit={() => setEditing(true)} />
        </div>
      ) : (
        <Wizard initial={p} clusters={q.data.clusters} />
      )}
    </AppShell>
  );
}
