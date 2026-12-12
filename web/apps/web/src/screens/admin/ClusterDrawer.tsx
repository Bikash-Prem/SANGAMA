import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Save } from "lucide-react";
import { Drawer } from "../../components/Drawer";
import { Input, Select } from "../../components/Field";
import { Button } from "../../components/Button";
import { notify } from "../../api/query";
import { useAction } from "../../api/useAction";
import type { Catalog } from "../../api/schemas";
import { putCluster, qk, type ClusterBody } from "./api";
import { ActionError, bpsPct } from "./ui";

type ClusterRow = Catalog["clusters"][number];
type Mode = "full" | "fees";

/** Admin policy cap for the coordinator fee (the API accepts up to 5000; the admin UI holds to 3000). */
export const FEE_MAX_BPS = 3000;

function toInt(s: string): number | null {
  if (!/^\d+$/.test(s.trim())) return null;
  return Number(s.trim());
}

export function ClusterDrawer({
  cluster,
  crafts,
  mode,
  onClose,
}: {
  cluster: ClusterRow | null;
  crafts: Catalog["crafts"];
  mode: Mode;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [name, setName] = useState("");
  const [craftId, setCraftId] = useState("");
  const [fee, setFee] = useState("");
  const [share, setShare] = useState("");
  const [touched, setTouched] = useState(false);

  useEffect(() => {
    if (!cluster) return;
    setName(cluster.name);
    setCraftId(cluster.craft_id);
    setFee(String(cluster.fee_bps));
    setShare(String(cluster.max_share_bps));
    setTouched(false);
  }, [cluster]);

  const action = useAction<{ id: string; body: ClusterBody }>({
    run: ({ id, body }, key) => putCluster(id, body, key),
    invalidate: [qk.catalog],
    onSuccess: (_r, { body }) => {
      notify({ tone: "success", text: t("admin.clusters.saved", { name: body.name }) });
      onClose();
    },
  });

  const feeN = toInt(fee);
  const shareN = toInt(share);
  const local: Record<string, string> = {};
  if (!name.trim()) local.name = t("admin.clusters.errName");
  if (feeN === null || feeN < 0 || feeN > FEE_MAX_BPS) local.fee_bps = t("admin.fees.errFee", { max: FEE_MAX_BPS });
  if (shareN === null || shareN < 1 || shareN > 10000) local.max_share_bps = t("admin.fees.errShare");
  const err = (k: string) => (touched ? local[k] : undefined) ?? action.fieldErrors[k] ?? null;

  function submit(e: FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (!cluster || Object.keys(local).length) return;
    void action.run({ id: cluster.cluster_id, body: { name: name.trim(), craft_id: craftId, fee_bps: feeN!, max_share_bps: shareN! } });
  }

  const formId = "admin-cluster-form";
  const generalError = action.error && Object.keys(action.fieldErrors).length === 0 ? action.error.message : null;

  return (
    <Drawer
      open={!!cluster}
      onOpenChange={(o) => {
        if (!o) {
          action.reset();
          onClose();
        }
      }}
      title={mode === "fees" ? t("admin.fees.drawerTitle", { name: cluster?.name ?? "" }) : t("admin.clusters.drawerTitle")}
      sub={<span className="font-mono">{cluster?.cluster_id}</span>}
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
        {mode === "full" && (
          <>
            <Input
              label={t("admin.clusters.name")}
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              error={err("name")}
              maxLength={120}
            />
            <Select
              label={t("admin.clusters.craft")}
              required
              value={craftId}
              onValueChange={setCraftId}
              options={crafts.map((c) => ({ value: c.craft_id, label: c.name }))}
              error={action.fieldErrors.craft_id ?? null}
            />
          </>
        )}
        <Input
          label={t("admin.fees.fee")}
          required
          inputMode="numeric"
          value={fee}
          onChange={(e) => setFee(e.target.value)}
          suffix="bps"
          error={err("fee_bps")}
          helper={feeN !== null ? t("admin.fees.feeHelp", { pct: bpsPct(feeN), max: FEE_MAX_BPS }) : undefined}
        />
        <Input
          label={t("admin.fees.share")}
          required
          inputMode="numeric"
          value={share}
          onChange={(e) => setShare(e.target.value)}
          suffix="bps"
          error={err("max_share_bps")}
          helper={shareN !== null ? t("admin.fees.shareHelp", { pct: bpsPct(shareN) }) : undefined}
        />
        <p className="rounded-md bg-surface-sunken px-3 py-2 text-sm text-ink-muted">{t("admin.fees.privateFloors")}</p>
        <ActionError message={generalError} />
      </form>
    </Drawer>
  );
}
