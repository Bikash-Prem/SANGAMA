/**
 * Native (Capacitor) detection without importing @capacitor/core into the web bundle.
 * The Android shell injects `window.Capacitor` before any page script runs.
 */
type CapacitorGlobal = { isNativePlatform?: () => boolean; getPlatform?: () => string };

function detect(): boolean {
  if (typeof window === "undefined") return false;
  const cap = (window as unknown as { Capacitor?: CapacitorGlobal }).Capacitor;
  if (!cap) return false;
  if (typeof cap.isNativePlatform === "function") return cap.isNativePlatform();
  return typeof cap.getPlatform === "function" && cap.getPlatform() !== "web";
}

export const isNative: boolean = detect();

/** Screens where the Android back button leaves the app instead of going back. */
export const ROOT_PATHS = new Set(["/", "/signin", "/maker", "/buyer", "/orders", "/cart", "/account", "/coordinator", "/admin"]);
