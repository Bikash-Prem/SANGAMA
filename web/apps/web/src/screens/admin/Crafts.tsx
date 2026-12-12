import { useEffect, useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { BadgeCheck, Hammer, Pencil, Plus, Save, Trash2 } from "lucide-react";
import { getCatalog } from "../../api/endpoints";
import type { Catalog } from "../../api/schemas";
import { notify } from "../../api/query";
import { useAction } from "../../api/useAction";
import { Button, IconButton } from "../../components/Button";
import { Card } from "../../components/Card";
import { Drawer } from "../../components/Drawer";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Input } from "../../components/Field";
import { CardSkeleton, Loading } from "../../components/Skeleton";
import { cn } from "../../lib/cn";
import { putCraft, qk, type CraftBody } from "./api";
import { ActionError, bpsPct, PageHeader, StageBar } from "./ui";

type Craft = Catalog["crafts"][number];

export function Crafts() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: qk.catalog, queryFn: ({ signal }) => getCatalog(signal) });
  const [editing, setEditing] = useState<Craft | null>(null);

  return (
    <>
      <PageHeader title={t("admin.crafts.title")} sub={t("admin.crafts.sub")} />
      {q.isPending ? (
        <Loading label={t("admin.loading")}>
          <div className="grid gap-4 lg:grid-cols-2">
            <CardSkeleton lines={4} />
            <CardSkeleton lines={4} />
          </div>
        </Loading>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : q.data.crafts.length === 0 ? (
        <EmptyState icon={<Hammer aria-hidden />} title={t("admin.crafts.emptyTitle")} body={t("admin.crafts.emptyBody")} />
      ) : (
        <ul className="grid gap-4 lg:grid-cols-2">
          {q.data.crafts.map((c) => (
            <li key={c.craft_id}>
              <CraftCard craft={c} designs={q.data.designs.filter((d) => d.craft_id === c.craft_id).length} onEdit={() => setEditing(c)} />
            </li>
          ))}
        </ul>
      )}
      <CraftDrawer craft={editing} onClose={() => setEditing(null)} />
    </>
  );
}

function CraftCard({ craft, designs, onEdit }: { craft: Craft; designs: number; onEdit: () => void }) {
  const { t } = useTranslation();
  const attrs = Object.entries(craft.attributes);
  return (
    <Card className="flex h-full flex-col gap-6">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h2 className="font-display text-h3 font-semibold text-ink">{craft.name}</h2>
          <p className="mt-1 text-sm text-ink-muted">
            <span className="font-mono">{craft.craft_id}</span> · {t("admin.crafts.medium")}: {craft.medium} ·{" "}
            {t("admin.crafts.designs", { count: designs })}
          </p>
        </div>
        <Button
          variant="secondary"
          icon={<Pencil aria-hidden className="size-4" />}
          onClick={onEdit}
          aria-label={t("admin.crafts.editAria", { name: craft.name })}
        >
          {t("admin.edit")}
        </Button>
      </div>

      <div>
        <h3 className="mb-2 text-sm font-semibold text-ink">{t("admin.crafts.stages")}</h3>
        <StageBar stages={craft.stages} />
      </div>

      <div>
        <h3 className="mb-2 text-sm font-semibold text-ink">{t("admin.crafts.attributes")}</h3>
        {attrs.length === 0 ? (
          <p className="text-sm text-ink-muted">{t("admin.crafts.noAttributes")}</p>
        ) : (
          <table className="w-full text-left text-sm">
            <caption className="sr-only">{t("admin.crafts.attributesOf", { name: craft.name })}</caption>
            <thead>
              <tr className="border-b border-line text-xs text-ink-muted">
                <th scope="col" className="py-2 pr-3 font-semibold">
                  {t("admin.crafts.attrKey")}
                </th>
                <th scope="col" className="py-2 pr-3 font-semibold">
                  {t("admin.crafts.attrRequired")}
                </th>
                <th scope="col" className="py-2 font-semibold">
                  {t("admin.crafts.attrEnum")}
                </th>
              </tr>
            </thead>
            <tbody>
              {attrs.map(([k, spec]) => (
                <tr key={k} className="border-b border-line last:border-b-0">
                  <td className="py-2 pr-3 font-mono text-xs text-ink">{k}</td>
                  <td className="py-2 pr-3">
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 text-xs font-semibold",
                        spec.required ? "bg-brand-soft text-brand" : "bg-surface-sunken text-ink-muted",
                      )}
                    >
                      {spec.required ? t("admin.crafts.required") : t("admin.crafts.optional")}
                    </span>
                  </td>
                  <td className="py-2 text-ink-muted">{spec.enum?.length ? spec.enum.join(", ") : t("admin.crafts.anyValue")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="mt-auto rounded-md bg-surface-sunken p-4">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-ink">
          <BadgeCheck aria-hidden className="size-4 text-data" />
          {t("admin.crafts.credentials")}
        </h3>
        {craft.credential_types.length ? (
          <ul className="mt-2 flex flex-wrap gap-2">
            {craft.credential_types.map((k) => (
              <li key={k} className="rounded-sm border border-line-strong bg-surface px-2 py-0.5 font-mono text-xs text-ink">
                {k}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-2 text-sm text-ink-muted">{t("admin.crafts.noCredentials")}</p>
        )}
        <p className="mt-2 text-xs text-ink-muted">{t("admin.crafts.credentialRule")}</p>
      </div>
    </Card>
  );
}

type StageDraft = { name: string; pct: string };

function CraftDrawer({ craft, onClose }: { craft: Craft | null; onClose: () => void }) {
  const { t } = useTranslation();
  const [name, setName] = useState("");
  const [medium, setMedium] = useState("");
  const [stages, setStages] = useState<StageDraft[]>([]);
  const [touched, setTouched] = useState(false);

  useEffect(() => {
    if (!craft) return;
    setName(craft.name);
    setMedium(craft.medium);
    setStages(craft.stages.map(([n, w]) => ({ name: n, pct: String(w / 100) })));
    setTouched(false);
  }, [craft]);

  const action = useAction<{ id: string; body: CraftBody }>({
    run: ({ id, body }, key) => putCraft(id, body, key),
    invalidate: [qk.catalog],
    onSuccess: (_r, { body }) => {
      notify({ tone: "success", text: t("admin.crafts.saved", { name: body.name }) });
      onClose();
    },
  });

  const parsed: [string, number][] = stages.map((s) => [s.name.trim(), Math.round(Number(s.pct) * 100)]);
  const sum = parsed.reduce((a, [, w]) => a + (Number.isFinite(w) ? w : 0), 0);
  const errors: Record<string, string> = {};
  if (!name.trim()) errors.name = t("admin.crafts.errName");
  if (!medium.trim()) errors.medium = t("admin.crafts.errMedium");
  stages.forEach((s, i) => {
    if (!s.name.trim()) errors[`stage.${i}.name`] = t("admin.crafts.errStageName");
    const n = Number(s.pct);
    if (s.pct.trim() === "" || !Number.isFinite(n) || n <= 0 || n > 100) errors[`stage.${i}.pct`] = t("admin.crafts.errStagePct");
  });
  const sumOk = sum === 10000;
  const show = (k: string) => (touched ? errors[k] : undefined) ?? null;

  function submit(e: FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (!craft || Object.keys(errors).length || !sumOk) return;
    void action.run({
      id: craft.craft_id,
      // attributes and credential types are not edited here; send them back unchanged (PUT replaces).
      body: {
        name: name.trim(),
        medium: medium.trim(),
        stages: parsed,
        attributes: craft.attributes,
        credential_types: craft.credential_types,
      },
    });
  }

  const formId = "admin-craft-form";
  const serverFields = Object.entries(action.fieldErrors);
  const serverMsg = action.error
    ? serverFields.length
      ? serverFields.map(([k, v]) => `${k}: ${v}`).join("; ")
      : action.error.message
    : null;

  return (
    <Drawer
      open={!!craft}
      onOpenChange={(o) => {
        if (!o) {
          action.reset();
          onClose();
        }
      }}
      title={t("admin.crafts.drawerTitle")}
      sub={<span className="font-mono">{craft?.craft_id}</span>}
      footer={
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose}>
            {t("admin.cancel")}
          </Button>
          <Button
            type="submit"
            form={formId}
            icon={<Save aria-hidden className="size-4" />}
            pending={action.pending}
            pendingLabel={t("admin.saving")}
          >
            {t("admin.save")}
          </Button>
        </div>
      }
    >
      <form id={formId} noValidate onSubmit={submit} className="flex flex-col gap-5">
        <Input
          label={t("admin.crafts.name")}
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          error={show("name") ?? action.fieldErrors.name ?? null}
          maxLength={120}
        />
        <Input
          label={t("admin.crafts.medium")}
          required
          value={medium}
          onChange={(e) => setMedium(e.target.value)}
          error={show("medium") ?? action.fieldErrors.medium ?? null}
          maxLength={40}
        />

        <fieldset className="flex flex-col gap-3">
          <legend className="mb-1 text-sm font-semibold text-ink">{t("admin.crafts.stages")}</legend>
          <p className="text-sm text-ink-muted">{t("admin.crafts.stagesHelp")}</p>
          {stages.map((s, i) => (
            <div key={i} className="grid grid-cols-[1fr_7rem_auto] items-start gap-2">
              <Input
                label={t("admin.crafts.stageName", { n: i + 1 })}
                value={s.name}
                onChange={(e) => setStages((xs) => xs.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)))}
                error={show(`stage.${i}.name`)}
              />
              <Input
                label={t("admin.crafts.stageWeight")}
                inputMode="decimal"
                suffix="%"
                value={s.pct}
                onChange={(e) => setStages((xs) => xs.map((x, j) => (j === i ? { ...x, pct: e.target.value } : x)))}
                error={show(`stage.${i}.pct`)}
              />
              <IconButton
                className="mt-7"
                label={t("admin.crafts.removeStage", { name: s.name || i + 1 })}
                icon={<Trash2 aria-hidden className="size-4" />}
                disabledReason={stages.length <= 1 ? t("admin.crafts.oneStage") : null}
                onClick={() => setStages((xs) => xs.filter((_, j) => j !== i))}
              />
            </div>
          ))}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Button
              variant="ghost"
              icon={<Plus aria-hidden className="size-4" />}
              disabledReason={stages.length >= 12 ? t("admin.crafts.maxStages") : null}
              onClick={() => setStages((xs) => [...xs, { name: "", pct: "" }])}
            >
              {t("admin.crafts.addStage")}
            </Button>
            <p aria-live="polite" className={cn("tabular text-sm", sumOk ? "text-live-ink" : "text-warn-ink")}>
              {t("admin.crafts.sum", { pct: bpsPct(sum) })}
              {!sumOk && ` · ${t("admin.crafts.sumMust")}`}
            </p>
          </div>
          {stages.length > 0 && parsed.every(([, w]) => w > 0) && (
            <StageBar stages={parsed.map(([n, w], i) => [n || t("admin.crafts.stageName", { n: i + 1 }), w])} />
          )}
        </fieldset>
        <ActionError message={serverMsg} />
      </form>
    </Drawer>
  );
}
