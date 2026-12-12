import { useSyncExternalStore } from "react";
import { useTranslation } from "react-i18next";
import { waking } from "../api/waking";

function onConnectivity(l: () => void) {
  window.addEventListener("online", l);
  window.addEventListener("offline", l);
  return () => {
    window.removeEventListener("online", l);
    window.removeEventListener("offline", l);
  };
}

/** One app-wide line at the bottom: offline, or the server is waking up. */
export function ConnectionBanner() {
  const { t } = useTranslation();
  const online = useSyncExternalStore(onConnectivity, () => navigator.onLine);
  const slow = useSyncExternalStore(waking.subscribe, waking.get);
  const text = !online ? t("common.offlineBanner") : slow ? t("common.waking") : null;
  return (
    <div role="status" aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-0 z-50 flex justify-center p-3">
      {text && <p className="rounded-md bg-ink px-4 py-2 text-sm font-medium text-bg shadow-lg">{text}</p>}
    </div>
  );
}
