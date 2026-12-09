# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: a11y.spec.ts >> axe @360 >> tracker-open @360
- Location: e2e\web\a11y.spec.ts:52:7

# Error details

```
Error: unexpected browser problems:
[tracker-open] HTTP 404 GET http://127.0.0.1:5177/v1/orders/ord_15ae027d86b8

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 3

- Array []
+ Array [
+   "[tracker-open] HTTP 404 GET http://127.0.0.1:5177/v1/orders/ord_15ae027d86b8",
+ ]
```

# Page snapshot

```yaml
- generic [ref=f1e3]:
  - link "Skip to content" [ref=f1e4] [cursor=pointer]:
    - /url: "#main"
  - banner [ref=f1e5]:
    - generic [ref=f1e6]:
      - link "SANGAMA home" [ref=f1e7] [cursor=pointer]:
        - /url: /buyer
        - generic [ref=f1e13]: SANGAMA
      - button "Open menu" [ref=f1e14]
  - main [ref=f1e16]:
    - heading "Order not found" [level=1] [ref=f1e17]
    - generic [ref=f1e18]:
      - heading "Order not found" [level=2] [ref=f1e27]
      - paragraph [ref=f1e28]: There is no order at this address that you can see. It may belong to another account.
      - link "Back to your orders" [ref=f1e30] [cursor=pointer]:
        - /url: /buyer
  - contentinfo [ref=f1e31]:
    - generic [ref=f1e33]:
      - generic [ref=f1e34]:
        - paragraph [ref=f1e35]: SANGAMA
        - paragraph [ref=f1e36]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=f1e37]:
        - paragraph [ref=f1e38]: Product
        - list [ref=f1e39]:
          - listitem [ref=f1e40]:
            - link "How it works" [ref=f1e41] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=f1e42]:
            - link "Run the demo" [ref=f1e43] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=f1e44]:
            - link "Sign in" [ref=f1e45] [cursor=pointer]:
              - /url: /signin
      - generic [ref=f1e46]:
        - paragraph [ref=f1e47]: Privacy
        - list [ref=f1e48]:
          - listitem [ref=f1e49]: Makers' prices stay private.
          - listitem [ref=f1e50]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=f1e51]: Data requests go to the cluster admin.
      - generic [ref=f1e52]:
        - paragraph [ref=f1e53]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=f1e55]:
          - radio "EN" [checked] [ref=f1e56]
          - radio "ಕನ್ನಡ" [ref=f1e57]
        - paragraph [ref=f1e58]: "Pilot: Channapatna. Payments run in sandbox mode."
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