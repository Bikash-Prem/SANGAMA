import { test as base, expect, type APIRequestContext, type Page } from "@playwright/test";

export const API = "http://127.0.0.1:8002";
export type Role = "buyer" | "maker" | "coordinator" | "admin";
export const ACTORS: Record<Role, string> = { buyer: "buyer1", maker: "maker1", coordinator: "coord1", admin: "admin1" };

export type Allow = { status: number; url: RegExp };
export const ALLOW_404_PASSPORT: Allow[] = [
  { status: 404, url: /\/p\/[^/]+\.json$/ },
  { status: 404, url: /\/v1\/orders\/[^/]+\/passport$/ },
];

/** Watches one page. Any console error/warning, pageerror or unhandled 4xx/5xx becomes a problem. */
export class Watch {
  problems: string[] = [];
  allow: Allow[] = [...ALLOW_404_PASSPORT];
  requests = 0;
  constructor(
    public page: Page,
    public label: string,
  ) {
    page.on("console", (m) => {
      if (m.type() !== "error" && m.type() !== "warning") return;
      const t = m.text();
      if (/GL Driver Message/.test(t)) return;
      if (/^Failed to load resource/.test(t) && /status of 404/.test(t)) return; // 404s are judged by the response check
      if (/^Failed to load resource/.test(t) && this.allow.some((a) => t.includes(`status of ${a.status}`))) return;
      this.problems.push(`[${label}] console.${m.type()}: ${t} @ ${m.location().url}`);
    });
    page.on("pageerror", (e) => this.problems.push(`[${label}] pageerror: ${e.message}`));
    page.on("request", () => this.requests++);
    page.on("response", (r) => {
      const s = r.status();
      if (s < 400) return;
      const u = r.url();
      if (this.allow.some((a) => a.status === s && a.url.test(new URL(u).pathname))) return;
      this.problems.push(`[${label}] HTTP ${s} ${r.request().method()} ${u}`);
    });
  }
  /** Allow an explicit status on a path for tests that intend it. */
  permit(status: number, url: RegExp) {
    this.allow.push({ status, url });
  }
  check() {
    expect(this.problems, `unexpected browser problems:\n${this.problems.join("\n")}`).toEqual([]);
  }
}

export const test = base.extend<{ watch: (page: Page, label?: string) => Watch }>({
  watch: async ({}, use) => {
    const all: Watch[] = [];
    await use((page, label = "page") => {
      const w = new Watch(page, label);
      // Unhandled promise rejections surface as console errors / pageerror in Chromium; also hook the window event.
      void page.addInitScript(() => {
        window.addEventListener("unhandledrejection", (e) =>
          console.error("UNHANDLED REJECTION: " + String((e as PromiseRejectionEvent).reason)),
        );
      });
      all.push(w);
      return w;
    });
    for (const w of all) w.check();
  },
});
export { expect };

export async function api<T = any>(
  req: APIRequestContext,
  role: Role,
  path: string,
  init?: { method?: string; data?: unknown; key?: string; actor?: string },
) {
  const headers: Record<string, string> = { "X-Role": role, "X-Actor-Id": init?.actor ?? ACTORS[role] };
  if (init?.method && init.method !== "GET") headers["Idempotency-Key"] = init.key ?? `qa-${Math.random().toString(36).slice(2)}`;
  const res = await req.fetch(`${API}${path}`, { method: init?.method ?? "GET", headers, data: init?.data });
  const text = await res.text();
  let body: any = null;
  try {
    body = JSON.parse(text);
  } catch {
    body = text;
  }
  return { status: res.status(), body: body as T };
}

export async function resetApi(req: APIRequestContext) {
  const r = await api(req, "coordinator", "/v1/dev/demo/reset", { method: "POST" });
  expect(r.status, JSON.stringify(r.body)).toBe(200);
}

/** Real UI sign-in through the dev role list on /signin. */
export async function signInUi(page: Page, role: Role) {
  await page.goto("/signin");
  const label = { buyer: /buyer1/, maker: /maker1/, coordinator: /coord1/, admin: /admin1/ }[role];
  await page.getByRole("button", { name: label }).click();
  // buyers land in the shop ("/"); staff and makers in their own area
  await expect(page).toHaveURL(role === "buyer" ? /:\d+\/$/ : new RegExp(`/${role}`));
}
