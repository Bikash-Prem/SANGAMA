import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useServerState, wakeServer } from "../api/server";
import { Banner } from "./Banner";

/**
 * Checks /healthz once on start. While a sleeping free-tier server boots it says so, instead of
 * leaving screens blank; if it never answers it offers a retry. Nothing is shown when it is up.
 */
export function ServerWakeBanner() {
  const { t } = useTranslation();
  const state = useServerState();
  useEffect(() => {
    void wakeServer();
  }, []);
  if (state !== "waking" && state !== "down") return null;
  return (
    <div className="fixed inset-x-0 top-0 z-50 p-2" style={{ paddingTop: "max(0.5rem, env(safe-area-inset-top))" }}>
      {state === "waking" ? (
        <Banner variant="lapsed">{t("common.wakingBanner")}</Banner>
      ) : (
        <Banner
          variant="retry"
          action={
            <button type="button" onClick={() => void wakeServer()} className="min-h-11 rounded-md px-3 font-semibold underline">
              {t("common.retry")}
            </button>
          }
        >
          {t("common.serverDownBanner")}
        </Banner>
      )}
    </div>
  );
}
