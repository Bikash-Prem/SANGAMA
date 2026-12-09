/**
 * Android shell wiring. Loaded only when running inside the Capacitor app (see main.tsx), so none
 * of these plugins reach the web bundle's initial load.
 */
import { App } from "@capacitor/app";
import { SplashScreen } from "@capacitor/splash-screen";
import { StatusBar, Style } from "@capacitor/status-bar";
import { ROOT_PATHS } from "./platform";

/** True when a Radix dialog, drawer, popover or select is open; Back should close it first. */
function overlayOpen(): boolean {
  return !!document.querySelector('[role="dialog"][data-state="open"], [role="listbox"], [data-radix-popper-content-wrapper]');
}

function closeOverlay() {
  document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", bubbles: true }));
}

async function syncStatusBar(dark: boolean) {
  try {
    // Style.Light = dark icons for a light background.
    await StatusBar.setStyle({ style: dark ? Style.Dark : Style.Light });
  } catch {
    /* status bar plugin unavailable: keep the system default */
  }
}

export async function startNative(): Promise<void> {
  const media = window.matchMedia("(prefers-color-scheme: dark)");
  void syncStatusBar(media.matches);
  media.addEventListener("change", (e) => void syncStatusBar(e.matches));

  await App.addListener("backButton", ({ canGoBack }) => {
    if (overlayOpen()) return closeOverlay();
    if (canGoBack && !ROOT_PATHS.has(location.pathname)) return window.history.back();
    void App.minimizeApp();
  });

  // Hide the launch screen once the first frame with the app shell has painted.
  requestAnimationFrame(() => requestAnimationFrame(() => void SplashScreen.hide({ fadeOutDuration: 200 })));
}
