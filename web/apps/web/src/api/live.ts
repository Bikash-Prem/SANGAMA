/**
 * Live updates with graceful degradation: SSE (fetch stream, so auth headers work) then
 * WebSocket then polling. Exposes the current transport so the UI can show live / polling / offline.
 */
import { useEffect, useRef, useState } from "react";
import { useQueryClient, type QueryKey } from "@tanstack/react-query";
import { API_BASE, authHeaders } from "./client";
import { backoff } from "./query";

export type LiveStatus = "connecting" | "live" | "polling" | "offline";
export type LiveEvent = { order_id?: string; version?: number; type?: string; [k: string]: unknown };

type Spec = {
  /** e.g. /v1/stream/orders/ord_1 */
  sse: string;
  /** e.g. /v1/ws/orders/ord_1 (optional: skipped when absent) */
  ws?: string;
  /** Queries refreshed on every event and on each poll tick. */
  invalidate: QueryKey[];
  onEvent?: (e: LiveEvent) => void;
  pollMs?: number;
  enabled?: boolean;
};

function parseSse(chunk: string, emit: (data: string) => void): string {
  // Returns the unconsumed tail. Frames end with a blank line.
  let rest = chunk;
  let idx: number;
  while ((idx = rest.indexOf("\n\n")) >= 0) {
    const frame = rest.slice(0, idx);
    rest = rest.slice(idx + 2);
    const data = frame
      .split("\n")
      .filter((l) => l.startsWith("data:"))
      .map((l) => l.slice(5).trimStart())
      .join("\n");
    if (data) emit(data);
  }
  return rest;
}

export function useLive(spec: Spec): LiveStatus {
  const qc = useQueryClient();
  const [status, setStatus] = useState<LiveStatus>("connecting");
  const ref = useRef(spec);
  ref.current = spec;
  const enabled = spec.enabled ?? true;

  useEffect(() => {
    if (!enabled) return;
    let stopped = false;
    const ctrl = new AbortController();
    let ws: WebSocket | null = null;
    let poll: ReturnType<typeof setInterval> | null = null;
    let retry: ReturnType<typeof setTimeout> | null = null;
    let failures = 0;

    const refresh = () => ref.current.invalidate.forEach((k) => void qc.invalidateQueries({ queryKey: k }));
    const handle = (raw: string) => {
      try {
        const ev = JSON.parse(raw) as LiveEvent;
        ref.current.onEvent?.(ev);
      } catch {
        /* heartbeat or non-JSON frame */
      }
      refresh();
    };

    const startPolling = () => {
      if (stopped || poll) return;
      setStatus(navigator.onLine ? "polling" : "offline");
      poll = setInterval(() => {
        setStatus(navigator.onLine ? "polling" : "offline");
        if (navigator.onLine) refresh();
      }, ref.current.pollMs ?? 10_000);
      // Keep trying to get back to a push transport.
      retry = setTimeout(
        () => {
          if (stopped) return;
          if (poll) clearInterval(poll);
          poll = null;
          void startSse();
        },
        30_000 + backoff(failures),
      );
    };

    const startWs = () => {
      const path = ref.current.ws;
      if (!path || typeof WebSocket === "undefined") return startPolling();
      const base = API_BASE || location.origin;
      const url = new URL(path, base);
      url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
      const h = authHeaders();
      if (h.Authorization) url.searchParams.set("access_token", h.Authorization.replace(/^Bearer /, ""));
      if (h["X-Role"]) url.searchParams.set("x_role", h["X-Role"]);
      if (h["X-Actor-Id"]) url.searchParams.set("x_actor_id", h["X-Actor-Id"]);
      try {
        ws = new WebSocket(url);
      } catch {
        return startPolling();
      }
      let opened = false;
      ws.onopen = () => {
        opened = true;
        failures = 0;
        setStatus("live");
      };
      ws.onmessage = (m) => handle(String(m.data));
      ws.onclose = () => {
        ws = null;
        if (!stopped) startPolling();
        if (!opened) failures++;
      };
    };

    const startSse = async () => {
      setStatus((s) => (s === "live" ? s : "connecting"));
      try {
        const res = await fetch(API_BASE + ref.current.sse, {
          headers: { Accept: "text/event-stream", ...authHeaders() },
          signal: ctrl.signal,
          credentials: "include",
        });
        if (!res.ok || !res.body) throw new Error(`sse ${res.status}`);
        setStatus("live");
        failures = 0;
        refresh();
        const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
        let buf = "";
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          buf = parseSse(buf + value, handle);
        }
        if (!stopped) throw new Error("sse closed");
      } catch (e) {
        if (stopped || (e as Error)?.name === "AbortError") return;
        failures++;
        startWs();
      }
    };

    const onOffline = () => setStatus("offline");
    const onOnline = () => setStatus((s) => (s === "offline" ? "polling" : s));
    window.addEventListener("offline", onOffline);
    window.addEventListener("online", onOnline);
    void startSse();
    return () => {
      stopped = true;
      ctrl.abort();
      ws?.close();
      if (poll) clearInterval(poll);
      if (retry) clearTimeout(retry);
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("online", onOnline);
    };
  }, [qc, enabled, spec.sse]);

  return status;
}
