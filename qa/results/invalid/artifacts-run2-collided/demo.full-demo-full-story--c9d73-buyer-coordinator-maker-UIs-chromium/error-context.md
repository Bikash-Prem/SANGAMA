# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: demo.full.spec.ts >> demo full story: UI + backend state, buyer / coordinator / maker UIs
- Location: e2e\web\demo.full.spec.ts:5:1

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: "QUALITY_CHECK"
Received: undefined
```

```
Error: unexpected browser problems:
[buyer] HTTP 404 GET http://127.0.0.1:5177/v1/orders/ord_d10cbbe37774
[buyer] HTTP 404 GET http://127.0.0.1:5177/v1/orders/ord_d10cbbe37774/makers

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 4

- Array []
+ Array [
+   "[buyer] HTTP 404 GET http://127.0.0.1:5177/v1/orders/ord_d10cbbe37774",
+   "[buyer] HTTP 404 GET http://127.0.0.1:5177/v1/orders/ord_d10cbbe37774/makers",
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
    - status [ref=e25]: "Step 8 of 10, Photo quality check: done."
    - generic [ref=e26]:
      - button "Run step" [ref=e27]
      - button "Run all" [ref=e31]
      - button "Reset" [ref=e36]
      - paragraph [ref=e41]: 8 of 10 steps done
    - paragraph [ref=e42]: "Seeded 4 makers with 4 signed mandates. Demo buyer login: buyer@demo.sangama.example"
    - generic [ref=e44]:
      - navigation "Steps" [ref=e45]:
        - heading "Steps" [level=2] [ref=e46]:
          - button "Steps"
        - list [ref=e47]:
          - listitem [ref=e48]:
            - generic [aria-hidden] [ref=e49]: "1"
            - generic [ref=e53]: Buyer asks for 300 pieces
            - generic [ref=e54]: Done
          - listitem [ref=e55]:
            - generic [aria-hidden] [ref=e56]: "2"
            - generic [ref=e60]: A fifth maker signs by phone
            - generic [ref=e61]: Done
          - listitem [ref=e62]:
            - generic [aria-hidden] [ref=e63]: "3"
            - generic [ref=e67]: Coordinator quotes
            - generic [ref=e68]: Done
          - listitem [ref=e69]:
            - generic [aria-hidden] [ref=e70]: "4"
            - generic [ref=e74]: Buyer accepts
            - generic [ref=e75]: Done
          - listitem [ref=e76]:
            - generic [aria-hidden] [ref=e77]: "5"
            - generic [ref=e81]: Makers approve their lines
            - generic [ref=e82]: Done
          - listitem [ref=e83]:
            - generic [aria-hidden] [ref=e84]: "6"
            - generic [ref=e88]: A maker withdraws
            - generic [ref=e89]: Done
          - listitem [ref=e90]:
            - generic [aria-hidden] [ref=e91]: "7"
            - generic [ref=e95]: Re-plan the order
            - generic [ref=e96]: Done
          - listitem [ref=e97]:
            - generic [aria-hidden] [ref=e98]: "8"
            - generic [ref=e102]: Photo quality check
            - generic [ref=e103]: Done
          - listitem [ref=e104]:
            - generic [aria-hidden] [ref=e105]: "9"
            - generic [ref=e108]: Sandbox settlement
            - generic [ref=e109]: Pending
          - listitem [ref=e110]:
            - generic [aria-hidden] [ref=e111]: "10"
            - generic [ref=e114]: Craft passport issued
            - generic [ref=e115]: Pending
      - region "Results" [ref=e116]:
        - heading "Results" [level=2] [ref=e117]
        - generic [ref=e118]:
          - article [ref=e120]:
            - generic [ref=e121]:
              - generic [aria-hidden] [ref=e122]: "1"
              - 'heading "Step 1: Buyer asks for 300 pieces" [level=3] [ref=e123]':
                - generic [ref=e124]: "Step 1:"
                - text: Buyer asks for 300 pieces
              - generic [ref=e125]: SYNTHETIC DEMO DATA
            - generic [ref=e129]:
              - paragraph [ref=e130]: The guard checks the request against capacity makers have signed for.
              - status [ref=e131]:
                - generic [ref=e132]:
                  - heading "Not enough signed capacity" [level=3] [ref=e135]
                  - generic [ref=e136]: SHORT
                - generic [ref=e137]:
                  - paragraph [ref=e138]: "Guard says:"
                  - blockquote [ref=e139]: only 240 of 300 are signed for 2027-01-05
                  - generic [ref=e141]:
                    - img "Firm 240 of 300 pieces, 60 being sourced, 0 unsourced" [ref=e142]
                    - list [ref=e145]:
                      - listitem [ref=e146]:
                        - text: Firm
                        - generic [ref=e148]: "240"
                      - listitem [ref=e149]:
                        - text: Being sourced
                        - generic [ref=e151]: "60"
                      - listitem [ref=e152]:
                        - text: Unsourced
                        - generic [ref=e154]: "0"
              - generic [ref=e155]:
                - paragraph [ref=e156]: What the buyer sees
                - paragraph [ref=e157]: firm 240, 60 still being sourced
                - paragraph [ref=e158]: Options offered to the buyer
                - list [ref=e159]:
                  - listitem [ref=e160]: split delivery
                  - listitem [ref=e161]: later date
                  - listitem [ref=e162]: smaller order
              - paragraph [ref=e163]: Firm 240 of 300 pieces
            - generic [ref=e164]:
              - text: Demo order
              - generic [ref=e165]: ord_d10cbbe37774
          - article [ref=e167]:
            - generic [ref=e168]:
              - generic [aria-hidden] [ref=e169]: "2"
              - 'heading "Step 2: A fifth maker signs by phone" [level=3] [ref=e170]':
                - generic [ref=e171]: "Step 2:"
                - text: A fifth maker signs by phone
              - generic [ref=e172]: SYNTHETIC DEMO DATA
            - generic [ref=e176]:
              - paragraph [ref=e177]: Phone call, 12 turns
              - list [ref=e182]:
                - listitem [ref=e183]:
                  - generic [ref=e185]:
                    - paragraph [ref=e186]: Maker
                    - paragraph [ref=e187]: (call connects)
                  - generic [ref=e189]:
                    - paragraph [ref=e190]: IVR
                    - paragraph [ref=e191]: ಕನ್ನಡಕ್ಕೆ 1, ಇಂಗ್ಲಿಷ್‌ಗೆ 2 ಒತ್ತಿ.
                - listitem [ref=e192]:
                  - generic [ref=e194]:
                    - paragraph [ref=e195]: Maker
                    - paragraph [ref=e196]: 1 (Kannada)
                  - generic [ref=e198]:
                    - paragraph [ref=e199]: IVR
                    - paragraph [ref=e200]: ನೀವು ಒಪ್ಪುವ ಪ್ರಮಾಣ, ದಿನಾಂಕ ಮತ್ತು ಕನಿಷ್ಠ ಬೆಲೆಯನ್ನು ಆರ್ಡರ್‌ಗಳಿಗೆ ಹೊಂದಿಸಲು ನಾವು ಉಳಿಸುತ್ತೇವೆ. ಒಪ್ಪಿದರೆ 1, ಇಲ್ಲದಿದ್ದರೆ 2 ಒತ್ತಿ.
                - listitem [ref=e201]:
                  - generic [ref=e203]:
                    - paragraph [ref=e204]: Maker
                    - paragraph [ref=e205]: 1 (consent)
                  - generic [ref=e207]:
                    - paragraph [ref=e208]: IVR
                    - paragraph [ref=e209]: ಹೊಸ ಒಪ್ಪಂದಕ್ಕೆ 1. ಕೆಲಸದ ಪ್ರಗತಿ ಹೇಳಲು 2. ಬಾಕಿ ಇರುವ ಒಪ್ಪಿಗೆಗಳಿಗೆ 3 ಒತ್ತಿ.
                - listitem [ref=e210]:
                  - generic [ref=e212]:
                    - paragraph [ref=e213]: Maker
                    - paragraph [ref=e214]: 1 (new commitment)
                  - generic [ref=e216]:
                    - paragraph [ref=e217]: IVR
                    - paragraph [ref=e218]: ಯಾವ ವಿನ್ಯಾಸ? Lacquered rattle (synthetic)ಕ್ಕೆ 1
              - button "Show all 12 turns" [ref=e219]
              - paragraph [ref=e222]: The IVR speaks Kannada, as the maker heard it. The maker's side is described in English.
            - generic [ref=e223]:
              - text: Demo order
              - generic [ref=e224]: ord_d10cbbe37774
          - article [ref=e226]:
            - generic [ref=e227]:
              - generic [aria-hidden] [ref=e228]: "3"
              - 'heading "Step 3: Coordinator quotes" [level=3] [ref=e229]':
                - generic [ref=e230]: "Step 3:"
                - text: Coordinator quotes
              - generic [ref=e231]: SYNTHETIC DEMO DATA
            - status [ref=e235]:
              - generic [ref=e241]:
                - heading "Approved quote" [level=3] [ref=e242]
                - generic [ref=e244]:
                  - generic [ref=e245]:
                    - term [ref=e246]: Price
                    - definition [ref=e247]: ₹66,300
                  - generic [ref=e248]:
                    - term [ref=e249]: Makers on the order
                    - definition [ref=e250]: "5"
                  - generic [ref=e251]:
                    - term [ref=e252]: On-time chance
                    - definition [ref=e253]: Not enough delivery history yet
            - generic [ref=e254]:
              - text: Demo order
              - generic [ref=e255]: ord_d10cbbe37774
          - article [ref=e257]:
            - generic [ref=e258]:
              - generic [aria-hidden] [ref=e259]: "4"
              - 'heading "Step 4: Buyer accepts" [level=3] [ref=e260]':
                - generic [ref=e261]: "Step 4:"
                - text: Buyer accepts
              - generic [ref=e262]: SYNTHETIC DEMO DATA
            - generic [ref=e266]:
              - generic [ref=e267]:
                - paragraph [ref=e268]: Buyer accepted. 5 makers now approve their lines.
                - generic [ref=e269]: Quote ready
              - list "Makers on the order" [ref=e273]:
                - listitem [ref=e274]: maker1
                - listitem [ref=e275]: maker2
                - listitem [ref=e276]: maker3
                - listitem [ref=e277]: maker4
                - listitem [ref=e278]: maker5
            - generic [ref=e279]:
              - text: Demo order
              - generic [ref=e280]: ord_d10cbbe37774
          - article [ref=e282]:
            - generic [ref=e283]:
              - generic [aria-hidden] [ref=e284]: "5"
              - 'heading "Step 5: Makers approve their lines" [level=3] [ref=e285]':
                - generic [ref=e286]: "Step 5:"
                - text: Makers approve their lines
              - generic [ref=e287]: SYNTHETIC DEMO DATA
            - generic [ref=e291]:
              - generic [ref=e292]:
                - paragraph [ref=e293]: 5 makers approved.
                - generic [ref=e294]: Approved
              - list [ref=e298]:
                - listitem [ref=e299]:
                  - generic [ref=e303]: maker1
                  - generic [ref=e304]: In the app
                  - generic [ref=e307]: approved in the maker app
                - listitem [ref=e308]:
                  - generic [ref=e312]: maker2
                  - generic [ref=e313]: In the app
                  - generic [ref=e316]: approved in the maker app
                - listitem [ref=e317]:
                  - generic [ref=e321]: maker3
                  - generic [ref=e322]: In the app
                  - generic [ref=e325]: approved in the maker app
                - listitem [ref=e326]:
                  - generic [ref=e330]: maker4
                  - generic [ref=e331]: In the app
                  - generic [ref=e334]: approved in the maker app
                - listitem [ref=e335]:
                  - generic [ref=e339]: maker5
                  - generic [ref=e340]: By phone (IVR)
                  - generic [ref=e343]: ನಿಮ್ಮ ಒಪ್ಪಿಗೆ ಉಳಿಸಲಾಗಿದೆ. ಧನ್ಯವಾದ.
            - generic [ref=e344]:
              - text: Demo order
              - generic [ref=e345]: ord_d10cbbe37774
          - article [ref=e347]:
            - generic [ref=e348]:
              - generic [aria-hidden] [ref=e349]: "6"
              - 'heading "Step 6: A maker withdraws" [level=3] [ref=e350]':
                - generic [ref=e351]: "Step 6:"
                - text: A maker withdraws
              - generic [ref=e352]: SYNTHETIC DEMO DATA
            - generic [ref=e356]:
              - generic [ref=e361]:
                - paragraph [ref=e362]: "Withdrew from the order: maker3"
                - paragraph [ref=e363]: Work had not started, so nothing is owed for this line.
              - generic [ref=e364]:
                - generic [ref=e365]:
                  - term [ref=e366]: Order state
                  - definition [ref=e367]:
                    - generic [ref=e368]: Re-planning
                - generic [ref=e374]:
                  - term [ref=e375]: What the buyer sees
                  - definition [ref=e376]: firm 240, 60 being re-sourced
            - generic [ref=e377]:
              - text: Demo order
              - generic [ref=e378]: ord_d10cbbe37774
          - article [ref=e380]:
            - generic [ref=e381]:
              - generic [aria-hidden] [ref=e382]: "7"
              - 'heading "Step 7: Re-plan the order" [level=3] [ref=e383]':
                - generic [ref=e384]: "Step 7:"
                - text: Re-plan the order
              - generic [ref=e385]: SYNTHETIC DEMO DATA
            - generic [ref=e389]:
              - generic [ref=e390]:
                - paragraph [ref=e391]: 1 maker was added to cover the gap.
                - generic [ref=e392]: In production
              - table "Order lines after re-planning" [ref=e397]:
                - caption [ref=e398]: Order lines after re-planning
                - rowgroup [ref=e399]:
                  - row [ref=e400]:
                    - columnheader "Maker" [ref=e401]
                    - columnheader "Pieces" [ref=e402]
                - rowgroup [ref=e403]:
                  - row [ref=e404]:
                    - cell "maker5" [ref=e405]
                    - cell "60" [ref=e408]
                  - row [ref=e409]:
                    - cell "maker2" [ref=e410]
                    - cell "60" [ref=e413]
                  - row [ref=e414]:
                    - cell "maker4" [ref=e415]
                    - cell "60" [ref=e418]
                  - row [ref=e419]:
                    - cell "maker1" [ref=e420]
                    - cell "60" [ref=e423]
                  - row [ref=e424]:
                    - cell "maker6 Added" [ref=e425]:
                      - generic [ref=e426]:
                        - generic [ref=e427]: maker6
                        - generic [ref=e428]: Added
                    - cell "60" [ref=e429]
                - rowgroup [ref=e430]:
                  - row [ref=e431]:
                    - rowheader "Total" [ref=e432]
                    - cell "300" [ref=e433]
            - generic [ref=e434]:
              - text: Demo order
              - generic [ref=e435]: ord_d10cbbe37774
          - article [ref=e437]:
            - generic [ref=e438]:
              - generic [aria-hidden] [ref=e439]: "8"
              - 'heading "Step 8: Photo quality check" [level=3] [ref=e440]':
                - generic [ref=e441]: "Step 8:"
                - text: Photo quality check
              - generic [ref=e442]: SYNTHETIC DEMO DATA
            - generic [ref=e446]:
              - generic [ref=e448]:
                - term [ref=e449]: Lots passed
                - definition [ref=e450]: "5"
              - generic [ref=e451]:
                - generic [ref=e452]:
                  - text: Photo check
                  - generic [ref=e456]: qc_4bc20aa00e94
                - paragraph [ref=e457]:
                  - generic [ref=e458]: ΔE2000
                  - generic [ref=e459]: "0.84"
                - paragraph [ref=e460]: ΔE2000 is the colour difference between the photo and the approved reference. Lower is closer; under 1 is usually not visible to the eye.
                - paragraph [ref=e461]: No flags raised.
            - generic [ref=e462]:
              - text: Demo order
              - generic [ref=e463]: ord_d10cbbe37774
  - contentinfo [ref=e464]:
    - generic [ref=e466]:
      - generic [ref=e467]:
        - paragraph [ref=e468]: SANGAMA
        - paragraph [ref=e469]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=e470]:
        - paragraph [ref=e471]: Product
        - list [ref=e472]:
          - listitem [ref=e473]:
            - link "How it works" [ref=e474] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=e475]:
            - link "Run the demo" [ref=e476] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=e477]:
            - link "Sign in" [ref=e478] [cursor=pointer]:
              - /url: /signin
      - generic [ref=e479]:
        - paragraph [ref=e480]: Privacy
        - list [ref=e481]:
          - listitem [ref=e482]: Makers' prices stay private.
          - listitem [ref=e483]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=e484]: Data requests go to the cluster admin.
      - generic [ref=e485]:
        - paragraph [ref=e486]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=e488]:
          - radio "EN" [checked] [ref=e489]
          - radio "ಕನ್ನಡ" [ref=e490]
        - paragraph [ref=e491]: "Pilot: Channapatna. Payments run in sandbox mode."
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