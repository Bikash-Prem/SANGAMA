/**
 * Is the API awake? Free hosts (Render free) sleep after idle time and take up to a minute to
 * start again. The app checks /healthz on start and shows a "waking up" banner instead of a blank
 * or broken screen while it waits.
 */
import { createStore, useStore } from "zustand";
import { API_BASE, withTimeout } from "./client";
import { backoff } from "./query";

export type ServerState = "checking" | "waking" | "up" | "down";

export const serverStatus = createStore<{ state: ServerState }>(() => ({ state: "checking" }));
export const useServerState = () => useStore(serverStatus, (s) => s.state);

/** How long to keep trying before showing "could not reach the server" with a retry button. */
export const WAKE_BUDGET_MS = 90_000;
/** One health probe; short so the banner appears quickly when the host is asleep. */
const PROBE_TIMEOUT_MS = 10_000;

async function probe(): Promise<boolean> {
  const t = withTimeout(undefined, PROBE_TIMEOUT_MS);
  try {
    const res = await fetch(API_BASE + "/healthz", { signal: t.signal, cache: "no-store" });
    return res.ok;
  } catch {
    return false;
  } finally {
    t.clear();
  }
}

let running: Promise<void> | null = null;

/** Probe /healthz until it answers or the budget runs out. Concurrent calls share one run. */
export function wakeServer(): Promise<void> {
  if (running) return running;
  running = (async () => {
    const started = Date.now();
    serverStatus.setState({ state: "checking" });
    // Show "waking" if the first probe has not answered within 3 s.
    const slow = setTimeout(() => {
      if (serverStatus.getState().state === "checking") serverStatus.setState({ state: "waking" });
    }, 3_000);
    try {
      for (let attempt = 0; ; attempt++) {
        if (await probe()) {
          serverStatus.setState({ state: "up" });
          return;
        }
        serverStatus.setState({ state: "waking" });
        if (Date.now() - started >= WAKE_BUDGET_MS) {
          serverStatus.setState({ state: "down" });
          return;
        }
        await new Promise((r) => setTimeout(r, 1_000 + backoff(attempt)));
      }
    } finally {
      clearTimeout(slow);
      running = null;
    }
  })();
  return running;
}
