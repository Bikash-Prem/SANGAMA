import { useEffect } from "react";
import { registerSW } from "virtual:pwa-register";
import { isNative } from "../../native/platform";

/**
 * Registers the service worker from the maker route only, and only in production web builds.
 * The Android app ships its files inside the APK, so it never needs (or gets) a service worker.
 */
export function useMakerPwa() {
  useEffect(() => {
    if (import.meta.env.PROD && !isNative) registerSW({ immediate: true });
  }, []);
}
