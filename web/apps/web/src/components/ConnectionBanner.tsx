import { useSyncExternalStore } from "react";
import { useTranslation } from "react-i18next";
import { waking } from "../api/waking";
import { appUpdate } from "../lib/appUpdate";

function onConnectivity(l: () => void) {
  window.addEventListener("online", l);
  window.addEventListener("offline", l);
  return () => {
    window.removeEventListener("online", l);
    window.removeEventListener("offline", l);
  };
}

/** App-wide notices at the bottom: offline or server waking up, and a waiting app update. */
export function ConnectionBanner() {
  const { t } = useTranslation();
  const online = useSyncExternalStore(onConnectivity, () => navigator.onLine);
  const slow = useSyncExternalStore(waking.subscribe, waking.get);
  const update = useSyncExternalStore(appUpdate.subscribe, appUpdate.get);
  const text = !online ? t("common.offlineBanner") : slow ? t("common.waking") : null;
  return (
    <div
      role="status"
      aria-live="polite"
      className="pointer-events-none fixed inset-x-0 bottom-0 z-50 flex flex-col items-center gap-2 p-3"
    >
      {text && <p className="rounded-md bg-ink px-4 py-2 text-sm font-medium text-bg shadow-lg">{text}</p>}
      {update && (
        <p className="pointer-events-auto flex flex-wrap items-center justify-center gap-x-3 rounded-md bg-ink px-4 py-1 text-sm font-medium text-bg shadow-lg">
          <span>{t("common.updateReady")}</span>
          <button type="button" className="min-h-11 px-2 font-semibold underline" onClick={appUpdate.apply}>
            {t("common.updateNow")}
          </button>
          <button type="button" className="min-h-11 px-2" onClick={appUpdate.later}>
            {t("common.updateLater")}
          </button>
        </p>
      )}
    </div>
  );
}
