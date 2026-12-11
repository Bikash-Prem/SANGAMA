import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { call, REQUEST_TIMEOUT_MS } from "./client";
import { ApiError } from "./errors";
import { serverStatus, wakeServer } from "./server";

/** A fetch that never answers until its signal aborts, like a sleeping free-tier host. */
function hangingFetch() {
  return vi.fn((_url: string, init?: RequestInit) => new Promise<Response>((_res, rej) => {
    init?.signal?.addEventListener("abort", () => rej(new DOMException("aborted", "AbortError")));
  }));
}

beforeEach(() => {
  vi.useFakeTimers();
  serverStatus.setState({ state: "checking" });
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("request timeout", () => {
  it("turns a request that never answers into a network ApiError after the timeout", async () => {
    vi.stubGlobal("fetch", hangingFetch());
    const p = call("GET", "/v1/meta");
    const err = p.catch((e: unknown) => e);
    await vi.advanceTimersByTimeAsync(REQUEST_TIMEOUT_MS + 1);
    const e = await err;
    expect(e).toBeInstanceOf(ApiError);
    expect((e as ApiError).kind).toBe("network");
    expect((e as ApiError).message).toMatch(/too long/);
  });

  it("still lets the caller cancel, and reports that as an abort, not a timeout", async () => {
    vi.stubGlobal("fetch", hangingFetch());
    const ac = new AbortController();
    const err = call("GET", "/v1/meta", { signal: ac.signal }).catch((e: unknown) => e);
    ac.abort();
    expect((await err as Error).name).toBe("AbortError");
  });
});

describe("waking the server", () => {
  it("shows 'waking' while the health check fails, then 'up' once it answers", async () => {
    let calls = 0;
    vi.stubGlobal("fetch", vi.fn(async () => {
      calls += 1;
      if (calls < 3) throw new TypeError("Failed to fetch");
      return new Response("{}", { status: 200 });
    }));
    const done = wakeServer();
    await vi.advanceTimersByTimeAsync(0);
    expect(serverStatus.getState().state).toBe("waking");
    await vi.advanceTimersByTimeAsync(30_000);
    await done;
    expect(serverStatus.getState().state).toBe("up");
    expect(calls).toBe(3);
  });

  it("gives up as 'down' after the wake budget, so the UI can offer a retry", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("", { status: 503 })));
    const done = wakeServer();
    await vi.advanceTimersByTimeAsync(200_000);
    await done;
    expect(serverStatus.getState().state).toBe("down");
  });
});
