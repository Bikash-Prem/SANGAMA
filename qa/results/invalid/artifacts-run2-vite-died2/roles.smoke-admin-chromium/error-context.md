# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: roles.smoke.spec.ts >> admin
- Location: e2e\web\roles.smoke.spec.ts:229:1

# Error details

```
Error: page.goto: net::ERR_CONNECTION_REFUSED at http://127.0.0.1:5177/admin/privacy
Call log:
  - navigating to "http://127.0.0.1:5177/admin/privacy", waiting until "load"

```

```
Error: unexpected browser problems:
[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-500-normal.woff2
[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/v1/makers
[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/v1/admin/data-requests
[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-600-normal.woff2
[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/fraunces/files/fraunces-latin-600-normal.woff2
[admin] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-600-normal.woff2
[admin] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/admin/data-requests
[admin] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/makers

expect(received).toEqual(expected) // deep equality

- Expected  -  1
+ Received  + 10

- Array []
+ Array [
+   "[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-500-normal.woff2",
+   "[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/v1/makers",
+   "[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/v1/admin/data-requests",
+   "[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-600-normal.woff2",
+   "[admin] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/fraunces/files/fraunces-latin-600-normal.woff2",
+   "[admin] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-600-normal.woff2",
+   "[admin] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/admin/data-requests",
+   "[admin] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/makers",
+ ]
```

# Test source

```ts
  1  | import { test as base, expect, type APIRequestContext, type Page } from "@playwright/test";
  2  | 
  3  | export const API = "http://127.0.0.1:8002";
  4  | export type Role = "buyer" | "maker" | "coordinator" | "admin";
  5  | export const ACTORS: Record<Role, string> = { buyer: "buyer1", maker: "maker1", coordinator: "coord1", admin: "admin1" };
  6  | 
  7  | export type Allow = { status: number; url: RegExp };
  8  | export const ALLOW_404_PASSPORT: Allow[] = [
  9  |   { status: 404, url: /\/p\/[^/]+\.json$/ },
  10 |   { status: 404, url: /\/v1\/orders\/[^/]+\/passport$/ },
  11 | ];
  12 | 
  13 | /** Watches one page. Any console error/warning, pageerror or unhandled 4xx/5xx becomes a problem. */
  14 | export class Watch {
  15 |   problems: string[] = [];
  16 |   allow: Allow[] = [...ALLOW_404_PASSPORT];
  17 |   requests = 0;
  18 |   constructor(public page: Page, public label: string) {
  19 |     page.on("console", (m) => {
  20 |       if (m.type() !== "error" && m.type() !== "warning") return;
  21 |       const t = m.text();
  22 |       if (/GL Driver Message/.test(t)) return;
  23 |       if (/^Failed to load resource/.test(t) && /status of 404/.test(t)) return; // 404s are judged by the response check
  24 |       if (/^Failed to load resource/.test(t) && this.allow.some((a) => t.includes(`status of ${a.status}`))) return;
  25 |       this.problems.push(`[${label}] console.${m.type()}: ${t} @ ${m.location().url}`);
  26 |     });
  27 |     page.on("pageerror", (e) => this.problems.push(`[${label}] pageerror: ${e.message}`));
  28 |     page.on("request", () => this.requests++);
  29 |     page.on("response", (r) => {
  30 |       const s = r.status();
  31 |       if (s < 400) return;
  32 |       const u = r.url();
  33 |       if (this.allow.some((a) => a.status === s && a.url.test(new URL(u).pathname))) return;
  34 |       this.problems.push(`[${label}] HTTP ${s} ${r.request().method()} ${u}`);
  35 |     });
  36 |   }
  37 |   /** Allow an explicit status on a path for tests that intend it. */
  38 |   permit(status: number, url: RegExp) {
  39 |     this.allow.push({ status, url });
  40 |   }
  41 |   check() {
> 42 |     expect(this.problems, `unexpected browser problems:\n${this.problems.join("\n")}`).toEqual([]);
     |                                                                                        ^ Error: unexpected browser problems:
  43 |   }
  44 | }
  45 | 
  46 | export const test = base.extend<{ watch: (page: Page, label?: string) => Watch }>({
  47 |   watch: async ({}, use) => {
  48 |     const all: Watch[] = [];
  49 |     await use((page, label = "page") => {
  50 |       const w = new Watch(page, label);
  51 |       // Unhandled promise rejections surface as console errors / pageerror in Chromium; also hook the window event.
  52 |       void page.addInitScript(() => {
  53 |         window.addEventListener("unhandledrejection", (e) => console.error("UNHANDLED REJECTION: " + String((e as PromiseRejectionEvent).reason)));
  54 |       });
  55 |       all.push(w);
  56 |       return w;
  57 |     });
  58 |     for (const w of all) w.check();
  59 |   },
  60 | });
  61 | export { expect };
  62 | 
  63 | export async function api<T = any>(req: APIRequestContext, role: Role, path: string, init?: { method?: string; data?: unknown; key?: string; actor?: string }) {
  64 |   const headers: Record<string, string> = { "X-Role": role, "X-Actor-Id": init?.actor ?? ACTORS[role] };
  65 |   if (init?.method && init.method !== "GET") headers["Idempotency-Key"] = init.key ?? `qa-${Math.random().toString(36).slice(2)}`;
  66 |   const res = await req.fetch(`${API}${path}`, { method: init?.method ?? "GET", headers, data: init?.data });
  67 |   const text = await res.text();
  68 |   let body: any = null;
  69 |   try { body = JSON.parse(text); } catch { body = text; }
  70 |   return { status: res.status(), body: body as T };
  71 | }
  72 | 
  73 | export async function resetApi(req: APIRequestContext) {
  74 |   const r = await api(req, "coordinator", "/v1/dev/demo/reset", { method: "POST" });
  75 |   expect(r.status, JSON.stringify(r.body)).toBe(200);
  76 | }
  77 | 
  78 | /** Real UI sign-in through the dev role list on /signin. */
  79 | export async function signInUi(page: Page, role: Role) {
  80 |   await page.goto("/signin");
  81 |   const label = { buyer: /buyer1/, maker: /maker1/, coordinator: /coord1/, admin: /admin1/ }[role];
  82 |   await page.getByRole("button", { name: label }).click();
  83 |   await expect(page).toHaveURL(new RegExp(`/${role}`));
  84 | }
  85 | 
```