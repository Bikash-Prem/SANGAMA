# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: a11y.spec.ts >> axe @1440 >> admin-privacy @1440
- Location: e2e\web\a11y.spec.ts:52:7

# Error details

```
Error: unexpected browser problems:
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/v1/admin/data-requests
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/v1/makers
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-500-normal.woff2
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-600-normal.woff2
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-600-normal.woff2
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/fraunces/files/fraunces-latin-600-normal.woff2
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-500-normal.woff
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/makers
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/admin/data-requests
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/admin/data-requests
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/makers
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/makers
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff2
[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff

expect(received).toEqual(expected) // deep equality

- Expected  -  1
+ Received  + 16

- Array []
+ Array [
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/v1/admin/data-requests",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_RESET @ http://127.0.0.1:5177/v1/makers",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-500-normal.woff2",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-600-normal.woff2",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-600-normal.woff2",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/fraunces/files/fraunces-latin-600-normal.woff2",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/inter/files/inter-latin-500-normal.woff",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/makers",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/admin/data-requests",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/admin/data-requests",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/makers",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/v1/makers",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff2",
+   "[admin-privacy] console.error: Failed to load resource: net::ERR_CONNECTION_REFUSED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff",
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
        - /url: /admin
        - generic [ref=f1e13]: SANGAMA
      - navigation "Main" [ref=f1e14]:
        - link "Clusters" [ref=f1e15] [cursor=pointer]:
          - /url: /admin
        - link "Crafts" [ref=f1e16] [cursor=pointer]:
          - /url: /admin/crafts
        - link "Fees" [ref=f1e17] [cursor=pointer]:
          - /url: /admin/fees
        - link "Privacy" [ref=f1e18] [cursor=pointer]:
          - /url: /admin/privacy
        - link "Audit" [ref=f1e19] [cursor=pointer]:
          - /url: /admin/audit
      - generic [ref=f1e20]:
        - radiogroup "Language / ಭಾಷೆ" [ref=f1e21]:
          - radio "EN" [checked] [ref=f1e22]
          - radio "ಕನ್ನಡ" [ref=f1e23]
        - combobox "Dev role" [ref=f1e24]:
          - generic: Admin
        - button "Sign out" [ref=f1e29]
  - main [ref=f1e33]:
    - generic [ref=f1e35]:
      - paragraph [ref=f1e36]: Admin
      - heading "Consent and data" [level=1] [ref=f1e37]
      - paragraph [ref=f1e38]: Makers' rights to see and erase what SANGAMA holds about them. Every export and erasure is recorded.
    - region "Data requests" [ref=f1e39]:
      - generic [ref=f1e40]:
        - heading "Data requests" [level=2] [ref=f1e41]
        - paragraph [ref=f1e42]: Newest first, last 200.
      - alert [ref=f1e43]:
        - heading "This did not load" [level=2] [ref=f1e47]
        - paragraph [ref=f1e48]: The network request did not reach the server. Try again, or reload the page.
        - button "Try again" [ref=f1e49]
    - region "Makers" [ref=f1e52]:
      - generic [ref=f1e53]:
        - heading "Makers" [level=2] [ref=f1e54]
        - paragraph [ref=f1e55]: Export downloads everything held about a maker as JSON. Erase removes her personal data.
      - alert [ref=f1e56]:
        - heading "This did not load" [level=2] [ref=f1e60]
        - paragraph [ref=f1e61]: The network request did not reach the server. Try again, or reload the page.
        - button "Try again" [ref=f1e62]
    - region "What each consent means" [ref=f1e65]:
      - generic [ref=f1e66]:
        - heading "What each consent means" [level=2] [ref=f1e67]
        - paragraph [ref=f1e68]: Makers grant each item separately, by phone, and can withdraw it.
      - generic [ref=f1e69]:
        - generic [ref=f1e70]:
          - term [ref=f1e71]: mandate
          - definition [ref=f1e72]: Store the quantity, date and least price she agrees to, to match her to orders.
        - generic [ref=f1e73]:
          - term [ref=f1e74]: phone
          - definition [ref=f1e75]: Call and message her about orders and payments.
        - generic [ref=f1e76]:
          - term [ref=f1e77]: voice_public
          - definition [ref=f1e78]: Play her recorded story on the public craft passport page.
        - generic [ref=f1e79]:
          - term [ref=f1e80]: story_public
          - definition [ref=f1e81]: Show her written story and first name on the public craft passport page.
        - generic [ref=f1e82]:
          - term [ref=f1e83]: photo
          - definition [ref=f1e84]: Store photos of her work for quality checks.
  - contentinfo [ref=f1e85]:
    - generic [ref=f1e87]:
      - generic [ref=f1e88]:
        - paragraph [ref=f1e89]: SANGAMA
        - paragraph [ref=f1e90]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=f1e91]:
        - paragraph [ref=f1e92]: Product
        - list [ref=f1e93]:
          - listitem [ref=f1e94]:
            - link "How it works" [ref=f1e95] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=f1e96]:
            - link "Run the demo" [ref=f1e97] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=f1e98]:
            - link "Sign in" [ref=f1e99] [cursor=pointer]:
              - /url: /signin
      - generic [ref=f1e100]:
        - paragraph [ref=f1e101]: Privacy
        - list [ref=f1e102]:
          - listitem [ref=f1e103]: Makers' prices stay private.
          - listitem [ref=f1e104]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=f1e105]: Data requests go to the cluster admin.
      - generic [ref=f1e106]:
        - paragraph [ref=f1e107]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=f1e109]:
          - radio "EN" [checked] [ref=f1e110]
          - radio "ಕನ್ನಡ" [ref=f1e111]
        - paragraph [ref=f1e112]: "Pilot: Channapatna. Payments run in sandbox mode."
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