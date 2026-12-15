import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { AlertCircle, Check, FileDown, FlaskConical, ShieldCheck } from "lucide-react";
import { Button } from "../../components/Button";
import { cn } from "../../lib/cn";
import { fetchPdf, getVerify } from "./api";

const PILL: Record<string, string> = {
  SENT: "bg-accent-soft text-ink",
  SIGNED: "bg-live-soft text-live-ink",
  DECLINED: "bg-surface-sunken text-ink",
  EXPIRED: "bg-warn-soft text-warn-ink",
  SUPERSEDED: "bg-surface-sunken text-ink-muted",
  WITHDRAWN: "bg-warn-soft text-warn-ink",
  DRAFT: "bg-surface-sunken text-ink",
};

export function StatusChip({ status }: { status: string }) {
  const { t } = useTranslation();
  return (
    <span className={cn("inline-block rounded-full px-3 py-1 text-sm font-semibold", PILL[status] ?? PILL.DRAFT)}>
      {t(`omandate.status.${status}`, status)}
    </span>
  );
}

/** Said and shown on every screen of the flow: this signature is a practice one. */
export function DemoBanner() {
  const { t } = useTranslation();
  return (
    <p role="note" className="flex items-start gap-2 rounded-md bg-accent-soft px-4 py-3 text-ink">
      <FlaskConical aria-hidden className="mt-1 size-5 shrink-0" />
      <span>{t("omandate.demoBanner")}</span>
    </p>
  );
}

export function VerifyBox({ id, signed }: { id: string; signed: boolean }) {
  const { t } = useTranslation();
  const [on, setOn] = useState(false);
  const q = useQuery({
    queryKey: ["omandate", "verify", id],
    queryFn: ({ signal }) => getVerify(id, signal),
    enabled: on,
    staleTime: 0,
    gcTime: 0,
  });
  return (
    <div className="mt-4">
      <Button
        variant="secondary"
        size="md"
        icon={<ShieldCheck aria-hidden className="size-5" />}
        pending={on && q.isFetching}
        pendingLabel={t("omandate.verify.checking")}
        onClick={() => (on ? void q.refetch() : setOn(true))}
      >
        {t("omandate.verify.button")}
      </Button>
      <div aria-live="polite" className="mt-2">
        {q.data && (
          <p
            className={cn("flex items-start gap-2 rounded-md p-3", q.data.ok ? "bg-live-soft text-live-ink" : "bg-danger-soft text-danger")}
          >
            {q.data.ok ? (
              <Check aria-hidden className="mt-1 size-5 shrink-0" />
            ) : (
              <AlertCircle aria-hidden className="mt-1 size-5 shrink-0" />
            )}
            {q.data.ok ? (signed ? t("omandate.verify.ok") : t("omandate.verify.okSent")) : t("omandate.verify.bad")}
          </p>
        )}
        {q.isError && <p className="text-danger">{t("omandate.error")}</p>}
      </div>
    </div>
  );
}

export function PdfButton({ id }: { id: string }) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  async function go() {
    setBusy(true);
    setFailed(false);
    try {
      const url = URL.createObjectURL(await fetchPdf(id));
      const a = document.createElement("a");
      a.href = url;
      a.download = `agreement-${id}.pdf`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="mt-3">
      <Button
        variant="secondary"
        size="md"
        icon={<FileDown aria-hidden className="size-5" />}
        pending={busy}
        pendingLabel={t("omandate.loading")}
        onClick={() => void go()}
      >
        {t("omandate.pdf.button")}
      </Button>
      {failed && (
        <p role="alert" className="mt-2 text-danger">
          {t("omandate.pdf.failed")}
        </p>
      )}
    </div>
  );
}
