import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { ApiError } from "../../api/errors";
import { enqueue, flush, pending, type QueuedAction } from "../../api/offlineQueue";

/** Online flag that follows the browser's online/offline events. */
export function useOnline(): boolean {
  const [online, setOnline] = useState(() => (typeof navigator === "undefined" ? true : navigator.onLine));
  useEffect(() => {
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);
  return online;
}

export type FlushReport = { sent: number; rejected: string[] } | null;

type Ctx = {
  online: boolean;
  items: QueuedAction[];
  report: FlushReport;
  clearReport: () => void;
  /** Send now, or queue with the SAME idempotency key when offline or the network fails. */
  sendOrQueue: (a: {
    kind: QueuedAction["kind"];
    path: string;
    body?: unknown;
    key: string;
    send: () => Promise<unknown>;
  }) => Promise<"sent" | "queued">;
};

const OutboxContext = createContext<Ctx | null>(null);

export function OutboxProvider({ children }: { children: ReactNode }) {
  const online = useOnline();
  const qc = useQueryClient();
  const [items, setItems] = useState<QueuedAction[]>([]);
  const [report, setReport] = useState<FlushReport>(null);

  const refresh = useCallback(async () => {
    try {
      setItems(await pending());
    } catch {
      setItems([]);
    }
  }, []);

  const replay = useCallback(async () => {
    const queued = await pending().catch(() => [] as QueuedAction[]);
    if (!queued.length) return;
    const r = await flush();
    await refresh();
    if (r.sent || r.rejected.length) {
      setReport({ sent: r.sent, rejected: r.rejected.map((x) => x.reason) });
      await qc.invalidateQueries({ queryKey: ["maker"] });
    }
  }, [qc, refresh]);

  useEffect(() => {
    void refresh();
    if (navigator.onLine) void replay();
    const onOnline = () => void replay();
    window.addEventListener("online", onOnline);
    return () => window.removeEventListener("online", onOnline);
  }, [refresh, replay]);

  const sendOrQueue = useCallback<Ctx["sendOrQueue"]>(
    async ({ kind, path, body, key, send }) => {
      const queue = async () => {
        await enqueue({ key, kind, path, body, queuedAt: new Date().toISOString() });
        await refresh();
        return "queued" as const;
      };
      if (!navigator.onLine) return queue();
      try {
        await send();
        return "sent";
      } catch (e) {
        if (e instanceof ApiError && e.kind === "network") return queue();
        throw e;
      }
    },
    [refresh],
  );

  const value = useMemo(
    () => ({ online, items, report, clearReport: () => setReport(null), sendOrQueue }),
    [online, items, report, sendOrQueue],
  );
  return <OutboxContext.Provider value={value}>{children}</OutboxContext.Provider>;
}

export function useOutbox(): Ctx {
  const c = useContext(OutboxContext);
  if (!c) throw new Error("useOutbox outside OutboxProvider");
  return c;
}
