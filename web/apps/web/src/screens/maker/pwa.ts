import { useEffect } from "react";
import { registerSW } from "virtual:pwa-register";

/** Registers the service worker from the maker route only, and only in production builds. */
export function useMakerPwa() {
  useEffect(() => {
    if (import.meta.env.PROD) registerSW({ immediate: true });
  }, []);
}
