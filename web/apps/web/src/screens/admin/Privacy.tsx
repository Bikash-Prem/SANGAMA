import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Download, Eye, FileClock, Trash2, Users } from "lucide-react";
import { notify } from "../../api/query";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { Drawer } from "../../components/Drawer";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { Input } from "../../components/Field";
import { Loading, Skeleton } from "../../components/Skeleton";
import { cn } from "../../lib/cn";
import { day, num, time } from "../../lib/format";
import { BuyerData } from "./BuyerData";
import { eraseMaker, exportMaker, getConsents, getDataRequests, listMakers, qk, type MakerRow } from "./api";
import { ActionError, Dialog, Ledger, PageHeader, SectionTitle, TableSkeleton, td, th } from "./ui";

export const CONSENT_ITEMS = ["mandate", "phone", "voice_public", "story_public", "photo"] as const;

function download(makerId: string, data: unknown) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `sangama-export-${makerId}-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

const STATUS_TONE: Record<string, string> = {
  DONE: "bg-live-soft text-live-ink",
  REFUSED: "bg-warn-soft text-warn-ink",
};

export function Privacy() {
  const { t } = useTranslation();
  const [consentsFor, setConsentsFor] = useState<MakerRow | null>(null);
  const [eraseFor, setEraseFor] = useState<MakerRow | null>(null);

  return (
    <>
      <PageHeader title={t("admin.privacy.title")} sub={t("admin.privacy.sub")} />
      <DataRequests />
      <div className="lathe-divider my-12" aria-hidden />
      <BuyerData />
      <div className="lathe-divider my-12" aria-hidden />
      <Makers onConsents={setConsentsFor} onErase={setEraseFor} />
      <div className="lathe-divider my-12" aria-hidden />
      <ConsentMeanings />
      <ConsentDrawer maker={consentsFor} onClose={() => setConsentsFor(null)} />
      <EraseDialog maker={eraseFor} onClose={() => setEraseFor(null)} />
    </>
  );
}

function DataRequests() {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: qk.dataRequests, queryFn: ({ signal }) => getDataRequests(signal) });
  return (
    <section aria-labelledby="dr-h">
      <SectionTitle id="dr-h" sub={t("admin.privacy.requestsSub")}>
        {t("admin.privacy.requests")}
      </SectionTitle>
      {q.isPending ? (
        <TableSkeleton label={t("admin.loading")} cols={5} rows={2} />
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : q.data.length === 0 ? (
        <div className="rounded-lg border border-line bg-surface">
          <EmptyState
            rings={false}
            icon={<FileClock aria-hidden />}
            title={t("admin.privacy.requestsEmpty")}
            body={t("admin.privacy.requestsEmptyBody")}
          />
        </div>
      ) : (
        <Ledger label={t("admin.privacy.requests")}>
          <thead>
            <tr>
              <th scope="col" className={th}>
                {t("admin.privacy.colRequest")}
              </th>
              <th scope="col" className={th}>
                {t("admin.privacy.colMaker")}
              </th>
              <th scope="col" className={th}>
                {t("admin.privacy.colKind")}
              </th>
              <th scope="col" className={th}>
                {t("admin.privacy.colStatus")}
              </th>
              <th scope="col" className={th}>
                {t("admin.privacy.colAt")}
              </th>
            </tr>
          </thead>
          <tbody>
            {q.data.map((r) => (
              <tr key={r.request_id} className="last:[&>td]:border-b-0">
                <td className={cn(td, "font-mono text-xs")}>{r.request_id}</td>
                <td className={cn(td, "font-mono text-xs")}>{r.maker_id}</td>
                <td className={td}>{t(`admin.privacy.kind.${r.kind}`, { defaultValue: r.kind })}</td>
                <td className={td}>
                  <span
                    className={cn("rounded-full px-2 py-0.5 text-xs font-semibold", STATUS_TONE[r.status] ?? "bg-surface-sunken text-ink")}
                  >
                    {r.status}
                  </span>
                </td>
                <td className={cn(td, "tabular text-data")}>
                  {day(r.created_at, i18n.language)} {time(r.created_at, i18n.language)}
                </td>
              </tr>
            ))}
          </tbody>
        </Ledger>
      )}
    </section>
  );
}

function Makers({ onConsents, onErase }: { onConsents: (m: MakerRow) => void; onErase: (m: MakerRow) => void }) {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: qk.makers, queryFn: ({ signal }) => listMakers(signal) });
  const exp = useAction<string, Record<string, unknown>>({
    run: (id) => exportMaker(id),
    invalidate: [qk.dataRequests],
    onSuccess: (data, id) => {
      download(id, data);
      notify({ tone: "success", text: t("admin.privacy.exported", { id }) });
    },
  });
  const [exporting, setExporting] = useState<string | null>(null);

  const actions = (m: MakerRow) => (
    <div className="flex gap-1 md:justify-end">
      <Button
        variant="ghost"
        icon={<Eye aria-hidden className="size-4" />}
        onClick={() => onConsents(m)}
        aria-label={t("admin.privacy.consentsAria", { id: m.maker_id })}
      >
        <span className="sr-only md:not-sr-only">{t("admin.privacy.consents")}</span>
      </Button>
      <Button
        variant="ghost"
        icon={<Download aria-hidden className="size-4" />}
        pending={exp.pending && exporting === m.maker_id}
        pendingLabel={t("admin.privacy.exporting")}
        disabledReason={exp.pending && exporting !== m.maker_id ? t("admin.privacy.exportBusy") : null}
        onClick={() => {
          setExporting(m.maker_id);
          void exp.run(m.maker_id);
        }}
        aria-label={t("admin.privacy.exportAria", { id: m.maker_id })}
      >
        <span className="sr-only md:not-sr-only">{t("admin.privacy.export")}</span>
      </Button>
      <Button
        variant="ghost"
        className="text-danger"
        icon={<Trash2 aria-hidden className="size-4" />}
        onClick={() => onErase(m)}
        aria-label={t("admin.privacy.eraseAria", { id: m.maker_id })}
      >
        <span className="sr-only md:not-sr-only">{t("admin.privacy.erase")}</span>
      </Button>
    </div>
  );

  return (
    <section aria-labelledby="makers-h">
      <SectionTitle id="makers-h" sub={t("admin.privacy.makersSub")}>
        {t("admin.privacy.makers")}
      </SectionTitle>
      <ActionError
        message={exp.error && exp.error.kind !== "forbidden" ? t("admin.privacy.exportFailed", { message: exp.error.message }) : null}
      />
      {q.isPending ? (
        <TableSkeleton label={t("admin.loading")} cols={4} rows={4} />
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : q.data.length === 0 ? (
        <EmptyState icon={<Users aria-hidden />} title={t("admin.privacy.makersEmpty")} body={t("admin.privacy.makersEmptyBody")} />
      ) : (
        <Ledger label={t("admin.privacy.makers")} className="mt-2" minW="min-w-0 md:min-w-[560px]">
          <thead>
            <tr>
              <th scope="col" className={th}>
                {t("admin.privacy.colMaker")}
              </th>
              <th scope="col" className={cn(th, "hidden sm:table-cell")}>
                {t("admin.privacy.colCluster")}
              </th>
              <th scope="col" className={cn(th, "hidden text-right sm:table-cell")}>
                {t("admin.privacy.colMandates")}
              </th>
              <th scope="col" className={cn(th, "hidden text-right md:table-cell")}>
                {t("admin.actions")}
              </th>
            </tr>
          </thead>
          <tbody>
            {q.data.map((m) => (
              <tr key={m.maker_id} className="last:[&>td]:border-b-0">
                <td className={td}>
                  <span className="font-semibold">{m.display_name ?? t("admin.privacy.erasedName")}</span>
                  <span className="block font-mono text-xs text-ink-muted">{m.maker_id}</span>
                  <span className="tabular mt-1 block text-sm text-data sm:hidden">
                    {t("admin.privacy.signed", { count: m.active_mandates, qty: num(m.signed_qty) })}
                  </span>
                  <div className="mt-2 md:hidden">{actions(m)}</div>
                </td>
                <td className={cn(td, "hidden sm:table-cell")}>{m.cluster ?? "—"}</td>
                <td className={cn(td, "tabular hidden text-right text-data sm:table-cell")}>
                  {t("admin.privacy.signed", { count: m.active_mandates, qty: num(m.signed_qty) })}
                </td>
                <td className={cn(td, "hidden text-right md:table-cell")}>{actions(m)}</td>
              </tr>
            ))}
          </tbody>
        </Ledger>
      )}
    </section>
  );
}

function ConsentMeanings() {
  const { t } = useTranslation();
  return (
    <section aria-labelledby="cm-h">
      <SectionTitle id="cm-h" sub={t("admin.privacy.meaningsSub")}>
        {t("admin.privacy.meanings")}
      </SectionTitle>
      <dl className="grid gap-3 md:grid-cols-2">
        {CONSENT_ITEMS.map((k) => (
          <div key={k} className="rounded-md border border-line bg-surface p-4">
            <dt className="font-mono text-sm font-semibold text-ink">{k}</dt>
            <dd className="mt-1 text-sm text-ink-muted">{t(`admin.privacy.item.${k}`)}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function ConsentDrawer({ maker, onClose }: { maker: MakerRow | null; onClose: () => void }) {
  const { t } = useTranslation();
  const id = maker?.maker_id ?? "";
  const q = useQuery({ queryKey: qk.consents(id), queryFn: ({ signal }) => getConsents(id, signal), enabled: !!maker });
  return (
    <Drawer
      open={!!maker}
      onOpenChange={(o) => !o && onClose()}
      title={t("admin.privacy.consentsTitle")}
      sub={<span className="font-mono">{id}</span>}
    >
      {q.isPending ? (
        <Loading label={t("admin.loading")}>
          <div className="space-y-4">
            {CONSENT_ITEMS.map((k) => (
              <Skeleton key={k} shape="block" className="h-16" />
            ))}
          </div>
        </Loading>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : (
        <ul className="flex flex-col gap-3">
          {Object.entries(q.data.purposes).map(([k, purpose]) => {
            const granted = q.data.consents[k] === true;
            return (
              <li key={k} className="rounded-md border border-line p-4">
                <div className="flex items-center justify-between gap-3">
                  <span className="font-mono text-sm font-semibold text-ink">{k}</span>
                  <span
                    className={cn(
                      "rounded-full px-2 py-0.5 text-xs font-semibold",
                      granted ? "bg-live-soft text-live-ink" : "bg-surface-sunken text-ink-muted",
                    )}
                  >
                    {granted ? t("admin.privacy.granted") : t("admin.privacy.notGranted")}
                  </span>
                </div>
                <p className="mt-1 text-sm text-ink-muted">{purpose}</p>
              </li>
            );
          })}
        </ul>
      )}
    </Drawer>
  );
}

function EraseDialog({ maker, onClose }: { maker: MakerRow | null; onClose: () => void }) {
  const { t } = useTranslation();
  const [typed, setTyped] = useState("");
  const id = maker?.maker_id ?? "";
  const erase = useAction<string>({
    onConflict: "show",
    run: (mid, key) => eraseMaker(mid, key),
    invalidate: [qk.dataRequests, qk.makers],
    onSuccess: (_r, mid) => {
      notify({ tone: "success", text: t("admin.privacy.erased", { id: mid }) });
      setTyped("");
      onClose();
    },
  });
  const close = () => {
    setTyped("");
    erase.reset();
    onClose();
  };
  return (
    <Dialog
      open={!!maker}
      onOpenChange={(o) => !o && close()}
      title={t("admin.privacy.eraseTitle")}
      description={
        <>
          <p>{t("admin.privacy.eraseBody")}</p>
          <p className="mt-2">{t("admin.privacy.eraseKeeps")}</p>
        </>
      }
      footer={
        <>
          <Button variant="ghost" onClick={close}>
            {t("admin.cancel")}
          </Button>
          <Button
            variant="danger"
            icon={<Trash2 aria-hidden className="size-4" />}
            pending={erase.pending}
            pendingLabel={t("admin.privacy.erasing")}
            disabledReason={typed.trim() !== id ? t("admin.privacy.typeToConfirm", { id }) : null}
            onClick={() => void erase.run(id)}
          >
            {t("admin.privacy.eraseConfirm")}
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-3">
        <Input
          label={t("admin.privacy.typeLabel", { id })}
          value={typed}
          onChange={(e) => setTyped(e.target.value)}
          autoComplete="off"
          spellCheck={false}
          inputClassName="font-mono"
        />
        <ActionError message={erase.error ? erase.error.message : null} />
      </div>
    </Dialog>
  );
}
