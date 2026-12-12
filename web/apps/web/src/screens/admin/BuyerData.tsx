import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Download, Trash2 } from "lucide-react";
import { notify } from "../../api/query";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { Input } from "../../components/Field";
import { eraseBuyer, exportBuyer, qk } from "./api";
import { ActionError, Dialog, SectionTitle } from "./ui";

function save(data: unknown) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = `sangama-buyer-export-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** A buyer's privacy request, looked up by the phone number or email they sign in with. */
export function BuyerData() {
  const { t } = useTranslation();
  const [login, setLogin] = useState("");
  const [confirming, setConfirming] = useState(false);
  const value = login.trim();
  const download = useAction<string, Record<string, unknown>>({
    run: (l) => exportBuyer(l),
    invalidate: [qk.dataRequests],
    onSuccess: save,
  });
  const erase = useAction<string>({
    onConflict: "show",
    run: (l, key) => eraseBuyer(l, key),
    invalidate: [qk.dataRequests],
    onSuccess: () => {
      notify({ tone: "success", text: t("admin.buyerData.erased") });
      setConfirming(false);
      setLogin("");
    },
  });
  const missing = value.length < 5 ? t("admin.buyerData.enterLogin") : null;
  return (
    <section aria-labelledby="bd-h">
      <SectionTitle id="bd-h" sub={t("admin.buyerData.sub")}>
        {t("admin.buyerData.title")}
      </SectionTitle>
      <div className="flex max-w-xl flex-col gap-3">
        <Input label={t("admin.buyerData.login")} value={login} onChange={(e) => setLogin(e.target.value)} />
        <div className="flex flex-wrap gap-3">
          <Button
            variant="secondary"
            icon={<Download aria-hidden className="size-4" />}
            pending={download.pending}
            pendingLabel={t("admin.loading")}
            disabledReason={missing}
            onClick={() => void download.run(value)}
          >
            {t("admin.buyerData.export")}
          </Button>
          <Button
            variant="danger"
            icon={<Trash2 aria-hidden className="size-4" />}
            disabledReason={missing}
            onClick={() => setConfirming(true)}
          >
            {t("admin.buyerData.erase")}
          </Button>
        </div>
        <ActionError message={download.error?.message} />
      </div>
      <Dialog
        open={confirming}
        onOpenChange={(o) => {
          if (!o) erase.reset();
          setConfirming(o);
        }}
        title={t("admin.buyerData.confirmTitle")}
        description={t("admin.buyerData.confirmBody", { login: value })}
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirming(false)}>
              {t("admin.cancel")}
            </Button>
            <Button variant="danger" pending={erase.pending} pendingLabel={t("admin.loading")} onClick={() => void erase.run(value)}>
              {t("admin.buyerData.erase")}
            </Button>
          </>
        }
      >
        <ActionError message={erase.error?.message} />
      </Dialog>
    </section>
  );
}
