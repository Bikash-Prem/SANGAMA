# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: a11y.spec.ts >> axe @1440 >> demo @1440
- Location: e2e\web\a11y.spec.ts:52:7

# Error details

```
Error: unexpected browser problems:
[demo] console.error: Failed to load resource: net::ERR_NETWORK_IO_SUSPENDED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff2
[demo] console.error: Failed to load resource: net::ERR_NETWORK_IO_SUSPENDED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 4

- Array []
+ Array [
+   "[demo] console.error: Failed to load resource: net::ERR_NETWORK_IO_SUSPENDED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff2",
+   "[demo] console.error: Failed to load resource: net::ERR_NETWORK_IO_SUSPENDED @ http://127.0.0.1:5177/@fs/D:/SANGAMA/web/node_modules/@fontsource/noto-sans-kannada/files/noto-sans-kannada-kannada-400-normal.woff",
+ ]
```

# Page snapshot

```yaml
- generic [ref=e3]:
  - link "Skip to content" [ref=e4] [cursor=pointer]:
    - /url: "#main"
  - banner [ref=e5]:
    - generic [ref=e6]:
      - link "SANGAMA home" [ref=e7] [cursor=pointer]:
        - /url: /
        - generic [ref=e13]: SANGAMA
      - radiogroup "Language / ಭಾಷೆ" [ref=e14]:
        - radio "EN" [checked] [ref=e15]
        - radio "ಕನ್ನಡ" [ref=e16]
  - main [ref=e17]:
    - generic [ref=e18]:
      - generic [ref=e19]:
        - heading "Demo runner" [level=1] [ref=e20]
        - generic [ref=e21]: SYNTHETIC DEMO DATA
      - paragraph [ref=e24]: Runs the real API on synthetic data. Nothing here is real.
    - status [ref=e25]
    - generic [ref=e26]:
      - button "Run step" [ref=e27]
      - button "Run all" [ref=e31]
      - button "Reset" [ref=e36]
      - paragraph [ref=e41]: The first run resets the demo world, then starts at step 1.
    - generic [ref=e43]:
      - navigation "Steps" [ref=e44]:
        - heading "Steps" [level=2] [ref=e45]:
          - button "Steps"
        - list [ref=e46]:
          - listitem [ref=e47]:
            - generic [aria-hidden] [ref=e48]: "1"
            - generic [ref=e51]: Buyer asks for 300 pieces
            - generic [ref=e52]: Pending
          - listitem [ref=e53]:
            - generic [aria-hidden] [ref=e54]: "2"
            - generic [ref=e57]: A fifth maker signs by phone
            - generic [ref=e58]: Pending
          - listitem [ref=e59]:
            - generic [aria-hidden] [ref=e60]: "3"
            - generic [ref=e63]: Coordinator quotes
            - generic [ref=e64]: Pending
          - listitem [ref=e65]:
            - generic [aria-hidden] [ref=e66]: "4"
            - generic [ref=e69]: Buyer accepts
            - generic [ref=e70]: Pending
          - listitem [ref=e71]:
            - generic [aria-hidden] [ref=e72]: "5"
            - generic [ref=e75]: Makers approve their lines
            - generic [ref=e76]: Pending
          - listitem [ref=e77]:
            - generic [aria-hidden] [ref=e78]: "6"
            - generic [ref=e81]: A maker withdraws
            - generic [ref=e82]: Pending
          - listitem [ref=e83]:
            - generic [aria-hidden] [ref=e84]: "7"
            - generic [ref=e87]: Re-plan the order
            - generic [ref=e88]: Pending
          - listitem [ref=e89]:
            - generic [aria-hidden] [ref=e90]: "8"
            - generic [ref=e93]: Photo quality check
            - generic [ref=e94]: Pending
          - listitem [ref=e95]:
            - generic [aria-hidden] [ref=e96]: "9"
            - generic [ref=e99]: Sandbox settlement
            - generic [ref=e100]: Pending
          - listitem [ref=e101]:
            - generic [aria-hidden] [ref=e102]: "10"
            - generic [ref=e105]: Craft passport issued
            - generic [ref=e106]: Pending
      - region "Results" [ref=e107]:
        - heading "Results" [level=2] [ref=e108]
        - generic [ref=e109]:
          - heading "No steps run yet" [level=2] [ref=e115]
          - paragraph [ref=e116]: Run step plays the scenario one step at a time. Run all plays the rest in order and stops at the first failure.
  - contentinfo [ref=e117]:
    - generic [ref=e119]:
      - generic [ref=e120]:
        - paragraph [ref=e121]: SANGAMA
        - paragraph [ref=e122]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=e123]:
        - paragraph [ref=e124]: Product
        - list [ref=e125]:
          - listitem [ref=e126]:
            - link "How it works" [ref=e127] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=e128]:
            - link "Run the demo" [ref=e129] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=e130]:
            - link "Sign in" [ref=e131] [cursor=pointer]:
              - /url: /signin
      - generic [ref=e132]:
        - paragraph [ref=e133]: Privacy
        - list [ref=e134]:
          - listitem [ref=e135]: Makers' prices stay private.
          - listitem [ref=e136]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=e137]: Data requests go to the cluster admin.
      - generic [ref=e138]:
        - paragraph [ref=e139]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=e141]:
          - radio "EN" [checked] [ref=e142]
          - radio "ಕನ್ನಡ" [ref=e143]
        - paragraph [ref=e144]: "Pilot: Channapatna. Payments run in sandbox mode."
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