import { beforeEach, describe, expect, it, vi } from "vitest";

/** A "reload" or app reopen: fresh modules, same browser storage and cookies. */
async function load() {
  vi.resetModules();
  return import("./session");
}

const ok = (body: unknown) => new Response(JSON.stringify(body), { status: 200 });

describe("web session", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    document.cookie = "sangama_csrf=abc";
    vi.unstubAllGlobals();
  });

  it("is still there after a reload or closing the app", async () => {
    const a = await load();
    a.session.getState().signIn(new a.OtpAuthProvider("buyer", "buy_1", "access-1", "refresh-1", ""));
    sessionStorage.clear(); // what closing the tab or installed app does
    const b = await load();
    expect(b.session.getState().provider).toMatchObject({ role: "buyer", actorId: "buy_1" });
    expect(localStorage.getItem("sangama.session")).not.toContain("refresh-1");
  });

  it("renews once when many requests fail together, using the cookie and CSRF token", async () => {
    const fetch = vi.fn<typeof globalThis.fetch>(async () => ok({ access_token: "access-2", refresh_token: "refresh-2" }));
    vi.stubGlobal("fetch", fetch);
    const m = await load();
    const p = new m.OtpAuthProvider("buyer", "buy_1", "access-1", "refresh-1", "");
    m.session.getState().signIn(p);
    const results = await Promise.all([p.refresh(), p.refresh(), p.refresh()]);
    expect(results).toEqual([true, true, true]);
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(fetch.mock.calls[0]![1]?.headers).toMatchObject({ "X-CSRF-Token": "abc" });
    expect(p.headers().Authorization).toBe("Bearer access-2");
  });

  it("signs out when the server rejects the session, but not while the server is waking", async () => {
    const m = await load();
    const p = new m.OtpAuthProvider("buyer", "buy_1", "access-1", "refresh-1", "");
    m.session.getState().signIn(p);
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("", { status: 503 })),
    );
    expect(await p.refresh()).toBe(false);
    expect(m.session.getState().provider).not.toBeNull();
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("", { status: 401 })),
    );
    expect(await p.refresh()).toBe(false);
    expect(m.session.getState().provider).toBeNull();
  });
});
