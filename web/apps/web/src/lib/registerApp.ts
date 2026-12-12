import { registerSW } from "virtual:pwa-register";
import { isNative } from "../native/platform";
import { appUpdate } from "./appUpdate";

const CHECK_EVERY_MS = 60 * 60 * 1000;
let registered = false;

/**
 * Registers the service worker (production web only; the Android app ships its files in the APK).
 * A new version is offered, never forced: reloading by itself could wipe a half-filled form.
 * An installed app can stay open for days, so it also looks for updates when it comes back into view.
 */
export function registerApp() {
  if (registered || !import.meta.env.PROD || isNative) return;
  registered = true;
  const update = registerSW({
    immediate: true,
    onNeedRefresh: () => appUpdate.offer(() => void update(true)),
    onRegisteredSW(_url, registration) {
      if (!registration) return;
      const check = () => {
        if (document.visibilityState === "visible" && navigator.onLine) void registration.update().catch(() => {});
      };
      document.addEventListener("visibilitychange", check);
      setInterval(check, CHECK_EVERY_MS);
    },
  });
}
