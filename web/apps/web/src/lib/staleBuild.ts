const KEY = "sangama.reloadedAt";

/**
 * After a deploy, a tab still running the old build asks for files that no longer exist.
 * Reload once to pick up the new build; the time stamp stops a reload loop.
 */
export function reloadOnStaleBuild() {
  window.addEventListener("vite:preloadError", () => {
    try {
      if (!navigator.onLine || Date.now() - Number(sessionStorage.getItem(KEY) ?? 0) < 60_000) return;
      sessionStorage.setItem(KEY, String(Date.now()));
    } catch {
      return; // no storage, so no loop protection: leave it to the error screen
    }
    location.reload();
  });
}
