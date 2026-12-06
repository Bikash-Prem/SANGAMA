# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: roles.smoke.spec.ts >> landing (public)
- Location: e2e\web\roles.smoke.spec.ts:158:1

# Error details

```
Test timeout of 180000ms exceeded.
```

```
Error: page.waitForTimeout: Target page, context or browser has been closed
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
      - navigation "Main" [ref=e14]:
        - link "How it works" [ref=e15] [cursor=pointer]:
          - /url: "#how"
        - link "For makers" [ref=e16] [cursor=pointer]:
          - /url: "#makers"
        - link "Run the demo" [ref=e17] [cursor=pointer]:
          - /url: /demo
      - generic [ref=e18]:
        - radiogroup "Language / ಭಾಷೆ" [ref=e19]:
          - radio "EN" [checked] [ref=e20]
          - radio "ಕನ್ನಡ" [ref=e21]
        - link "Sign in" [ref=e22] [cursor=pointer]:
          - /url: /signin
  - main [ref=e23]:
    - region "One order. Many hands." [ref=e24]:
      - generic [ref=e25]:
        - paragraph [ref=e26]: Bulk orders from craft clusters
        - heading "One order. Many hands." [level=1] [ref=e27]
        - paragraph [ref=e28]: Each maker signs, by phone, how many pieces they can make, by when and at what least price, and every quote you get is checked against that signed capacity.
        - generic [ref=e29]:
          - link "Request a bulk order" [ref=e30] [cursor=pointer]:
            - /url: /signin?next=/buyer/new
          - link "Watch the demo run" [ref=e33] [cursor=pointer]:
            - /url: /demo
        - paragraph [ref=e37]: Payments run in sandbox mode during the pilot.
      - region "Signed capacity in the pilot cluster Channapatna cluster (pilot)" [ref=e39]:
        - generic [ref=e40]:
          - status [ref=e41]: Live from demo data
          - generic [ref=e43]: SYNTHETIC DEMO DATA
        - heading "Signed capacity in the pilot cluster Channapatna cluster (pilot)" [level=2] [ref=e46]:
          - text: Signed capacity in the pilot cluster
          - generic [ref=e47]: Channapatna cluster (pilot)
        - generic [ref=e48]:
          - paragraph [ref=e49]:
            - generic [ref=e50]:
              - text: "40"
              - generic [ref=e51]: "40"
            - generic [ref=e52]: pieces signed
          - generic [ref=e53]:
            - img "Firm 20 of 40 pieces, 20 being sourced, 0 unsourced" [ref=e54]
            - list [ref=e57]:
              - listitem [ref=e58]:
                - text: Firm
                - generic [ref=e60]: "20"
              - listitem [ref=e61]:
                - text: Being sourced
                - generic [ref=e63]: "20"
              - listitem [ref=e64]:
                - text: Unsourced
                - generic [ref=e66]: "0"
        - generic [ref=e67]:
          - generic [ref=e68]:
            - term [ref=e69]: Open orders
            - definition [ref=e70]: "1"
          - generic [ref=e71]:
            - term [ref=e72]: As of
            - definition [ref=e73]:
              - time [ref=e74]: 15:05
        - paragraph [ref=e75]: Pieces makers have signed for, added up. This is not an order.
    - region "Four steps, and nothing is promised before it is signed" [ref=e77]:
      - generic [ref=e78]:
        - paragraph [ref=e79]: How it works
        - heading "Four steps, and nothing is promised before it is signed" [level=2] [ref=e80]
      - list [ref=e81]:
        - listitem [ref=e82]:
          - generic [aria-hidden] [ref=e84]: "01"
          - heading "1. Buyer asks" [level=3] [ref=e88]:
            - generic [ref=e89]: "1."
            - text: Buyer asks
          - paragraph [ref=e90]: Tell us the product, quantity and the date you need it by. The assistant helps you shape the request.
        - listitem [ref=e91]:
          - generic [aria-hidden] [ref=e93]: "02"
          - heading "2. Makers sign by phone" [level=3] [ref=e99]:
            - generic [ref=e100]: "2."
            - text: Makers sign by phone
          - paragraph [ref=e101]: Each maker gives a capacity mandate on a call, in their own language.
          - list [ref=e102]:
            - listitem [ref=e103]: Quantity
            - listitem [ref=e104]: Date
            - listitem [ref=e105]: Private least price
            - listitem [ref=e106]: Read back
            - listitem [ref=e107]: Press 1
        - listitem [ref=e108]:
          - generic [aria-hidden] [ref=e110]: "03"
          - heading "3. Guard checks every quote" [level=3] [ref=e115]:
            - generic [ref=e116]: "3."
            - text: Guard checks every quote
          - paragraph [ref=e117]: A rule-checker compares each quote with signed capacity. If the pieces, date or price are not covered, it refuses and says why.
        - listitem [ref=e118]:
          - generic [aria-hidden] [ref=e120]: "04"
          - heading "4. Makers approve, work, get paid" [level=3] [ref=e125]:
            - generic [ref=e126]: "4."
            - text: Makers approve, work, get paid
          - paragraph [ref=e127]: Each maker approves their share before work starts. Payouts settle in sandbox mode during the pilot.
    - region "Where the makers are" [ref=e129]:
      - generic [ref=e130]:
        - paragraph [ref=e131]: Clusters
        - heading "Where the makers are" [level=2] [ref=e132]
        - paragraph [ref=e133]: Dots show clusters with makers on SANGAMA. A dot pulses when a new mandate lands.
      - generic [ref=e135]:
        - img "Map of clusters" [ref=e138]:
          - generic:
            - region "Map" [ref=e139]
            - button "Map marker" [ref=e140] [cursor=pointer]:
              - generic [ref=e141]: Channapatna cluster (pilot)
            - button "Map marker" [ref=e142] [cursor=pointer]:
              - generic [ref=e143]: Ilkal cluster
          - generic [ref=e144]:
            - button "Zoom in" [ref=e145] [cursor=pointer]
            - button "Zoom out" [ref=e147] [cursor=pointer]
        - generic [ref=e149]:
          - heading "Clusters" [level=3] [ref=e150]
          - list [ref=e151]:
            - listitem [ref=e152]:
              - generic [ref=e154]:
                - paragraph [ref=e155]: Channapatna cluster (pilot)
                - paragraph [ref=e156]: Ramanagara
                - paragraph [ref=e157]: 5 active mandates
            - listitem [ref=e158]:
              - generic [ref=e160]:
                - paragraph [ref=e161]: Ilkal cluster
                - paragraph [ref=e162]: Bagalkot
                - paragraph [ref=e163]: "Fewer than 5 makers: hidden for privacy"
    - region "AI talks. A rule-checker approves." [ref=e170]:
      - generic [ref=e171]:
        - paragraph [ref=e172]: Who decides
        - heading "AI talks. A rule-checker approves." [level=2] [ref=e173]
      - generic [ref=e174]:
        - generic [ref=e175]:
          - heading "The AI assistant" [level=3] [ref=e181]
          - paragraph [ref=e182]: Talks with buyers. Never commits anything.
          - list [ref=e183]:
            - listitem [ref=e184]: Answers questions about crafts, sizes and timing
            - listitem [ref=e187]: Explains what the guard decided, in plain words
            - listitem [ref=e190]: Drafts the request with you before it is sent
        - generic [ref=e193]:
          - heading "The deterministic guard" [level=3] [ref=e199]
          - paragraph [ref=e200]: Approves only what makers have signed.
          - list [ref=e201]:
            - listitem [ref=e202]: Checks quantity, date and price against signed mandates
            - listitem [ref=e205]: Refuses anything not covered and gives the reason word for word
            - listitem [ref=e208]: Never sees a promise the makers did not make
          - figure [ref=e211]:
            - generic [ref=e212]:
              - generic [ref=e213]: Example
              - generic [ref=e214]: Example refusal. Not a live order.
            - status [ref=e215]:
              - generic [ref=e216]:
                - heading "Not enough signed capacity" [level=3] [ref=e219]
                - generic [ref=e220]: SHORT
              - generic [ref=e221]:
                - paragraph [ref=e222]: "Guard says:"
                - blockquote [ref=e223]: only 240 of 300 are signed for 2027-02-14
                - paragraph [ref=e225]: The buyer can wait for more makers to sign or lower the quantity. Nothing is quoted for the missing 60.
    - region "Built for a phone call, not an app" [ref=e227]:
      - generic [ref=e228]:
        - generic [ref=e229]:
          - generic [ref=e230]:
            - paragraph [ref=e231]: For makers
            - heading "Built for a phone call, not an app" [level=2] [ref=e232]
            - paragraph [ref=e233]: Makers never need a smartphone. A missed call gets a call back, and the whole flow works on the keypad.
          - list [ref=e234]:
            - listitem [ref=e235]:
              - heading "Voice first" [level=3] [ref=e239]
              - paragraph [ref=e240]: Say the number or type it on the keypad. Every answer is read back before it is saved.
            - listitem [ref=e241]:
              - heading "Kannada first" [level=3] [ref=e246]
              - paragraph [ref=e247]: Calls start in Kannada. English is one key away.
            - listitem [ref=e248]:
              - heading "Prices stay private" [level=3] [ref=e253]
              - paragraph [ref=e254]: A maker's least price is never shown to buyers or other makers.
            - listitem [ref=e255]:
              - heading "No penalties" [level=3] [ref=e259]
              - paragraph [ref=e260]: Makers can decline an order or withdraw. Nobody is charged for saying no.
        - figure [ref=e261]:
          - generic [ref=e268]:
            - paragraph [ref=e269]: Example call
            - generic [ref=e270]: Lines from the phone flow. Kannada first, English below.
          - list [ref=e271]:
            - listitem [ref=e272]:
              - paragraph [ref=e273]: ಎಷ್ಟು ತುಣುಕುಗಳನ್ನು ಮಾಡಬಹುದು? ಸಂಖ್ಯೆಯನ್ನು ಹೇಳಿ, ಅಥವಾ ಒತ್ತಿ ನಂತರ ಹ್ಯಾಶ್ ಒತ್ತಿ.
              - paragraph [ref=e274]: How many pieces can you make? Say the number, or type it and press hash.
            - listitem [ref=e275]:
              - paragraph [ref=e276]: ಒಂದು ತುಣುಕಿಗೆ ನೀವು ಒಪ್ಪುವ ಕನಿಷ್ಠ ಬೆಲೆ ಎಷ್ಟು ರೂಪಾಯಿ? ಒತ್ತಿ, ನಂತರ ಹ್ಯಾಶ್. ಇದು ನಿಮಗೆ ಮಾತ್ರ ಕಾಣುತ್ತದೆ.
              - paragraph [ref=e277]: What is the least price per piece you accept, in rupees? Type it, then hash. Only you will see this.
            - listitem [ref=e278]:
              - paragraph [ref=e279]: ನೀವು ನಿರಾಕರಿಸಿದ್ದೀರಿ. ಯಾವುದೇ ದಂಡವಿಲ್ಲ.
              - paragraph [ref=e280]: You declined. There is no penalty.
          - paragraph [ref=e281]: Kannada lines are waiting for review by speakers from the cluster.
  - contentinfo [ref=e282]:
    - generic [ref=e284]:
      - generic [ref=e285]:
        - paragraph [ref=e286]: SANGAMA
        - paragraph [ref=e287]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=e288]:
        - paragraph [ref=e289]: Product
        - list [ref=e290]:
          - listitem [ref=e291]:
            - link "How it works" [ref=e292] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=e293]:
            - link "Run the demo" [ref=e294] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=e295]:
            - link "Sign in" [ref=e296] [cursor=pointer]:
              - /url: /signin
      - generic [ref=e297]:
        - paragraph [ref=e298]: Privacy
        - list [ref=e299]:
          - listitem [ref=e300]: Makers' prices stay private.
          - listitem [ref=e301]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=e302]: Data requests go to the cluster admin.
      - generic [ref=e303]:
        - paragraph [ref=e304]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=e306]:
          - radio "EN" [checked] [ref=e307]
          - radio "ಕನ್ನಡ" [ref=e308]
        - paragraph [ref=e309]: "Pilot: Channapatna. Payments run in sandbox mode."
```

# Test source

```ts
  1   | import type { Page } from "@playwright/test";
  2   | import { api, expect, resetApi, signInUi, test, type Role, type Watch } from "./helpers";
  3   | 
  4   | const STEPS = ["request_300", "fifth_maker_signs", "quote", "buyer_accept", "maker_approvals", "withdrawal", "replan", "quality", "settle", "passport"];
  5   | const key = () => `qa-${Math.random().toString(36).slice(2)}`;
  6   | 
  7   | let settledId = "";
  8   | let openId = "";
  9   | let passportId = "";
  10  | 
  11  | test.beforeAll(async ({ request }) => {
  12  |   await resetApi(request);
  13  |   for (const s of STEPS) {
  14  |     const r = await api(request, "coordinator", `/v1/dev/demo/step/${s}`, { method: "POST", key: key() });
  15  |     expect(r.status, `${s}: ${JSON.stringify(r.body)}`).toBe(200);
  16  |     settledId = r.body.order_id ?? settledId;
  17  |     if (s === "passport") passportId = r.body.result.passport_id;
  18  |   }
  19  |   const o = await api(request, "buyer", "/v1/orders", { method: "POST", key: key(), data: { design_class: "channapatna-rattle-v1", qty: 20, deadline: "2027-03-01", sourcing_days: 7 } });
  20  |   expect(o.status, JSON.stringify(o.body)).toBe(201 === o.status ? 201 : 200);
  21  |   openId = o.body.order_id;
  22  | });
  23  | 
  24  | /** Never clicked: ends the session, deletes data, or leaves the app. */
  25  | const SKIP_NAME = /sign out|erase|delete|remove maker|withdraw passport/i;
  26  | 
  27  | type Ctl = { key: string; kind: "click" | "select"; name: string };
  28  | 
  29  | const SELECTOR = 'button, a[href], [role="button"], [role="tab"], [role="radio"], [role="switch"], [role="checkbox"], [role="menuitem"], summary, select, input[type="checkbox"], input[type="radio"]';
  30  | 
  31  | async function describe(page: Page): Promise<Ctl[]> {
  32  |   return page.evaluate((sel) => {
  33  |     const seen: Record<string, number> = {};
  34  |     const out: { key: string; kind: "click" | "select"; name: string; skip?: string }[] = [];
  35  |     const vis = (e: Element) => {
  36  |       const r = (e as HTMLElement).getBoundingClientRect();
  37  |       const cs = getComputedStyle(e);
  38  |       return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none";
  39  |     };
  40  |     for (const e of Array.from(document.querySelectorAll(sel))) {
  41  |       if (!vis(e)) continue;
  42  |       const tag = e.tagName.toLowerCase();
  43  |       const name = ((e.getAttribute("aria-label") || (e as HTMLElement).innerText || e.getAttribute("title") || e.getAttribute("href") || e.id || "") + "").replace(/\s+/g, " ").trim().slice(0, 60);
  44  |       const href = e.getAttribute("href") || "";
  45  |       const base = `${tag}|${e.getAttribute("role") || ""}|${name}|${href}`;
  46  |       seen[base] = (seen[base] ?? 0) + 1;
  47  |       const key = `${base}#${seen[base]}`;
  48  |       out.push({ key, kind: tag === "select" ? "select" : "click", name });
  49  |     }
  50  |     return out;
  51  |   }, SELECTOR);
  52  | }
  53  | 
  54  | async function locate(page: Page, key: string) {
  55  |   const idx = await page.evaluate(
  56  |     ({ sel, key }) => {
  57  |       const seen: Record<string, number> = {};
  58  |       const els = Array.from(document.querySelectorAll(sel));
  59  |       for (let i = 0; i < els.length; i++) {
  60  |         const e = els[i];
  61  |         const r = (e as HTMLElement).getBoundingClientRect();
  62  |         const cs = getComputedStyle(e);
  63  |         if (!(r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none")) continue;
  64  |         const tag = e.tagName.toLowerCase();
  65  |         const name = ((e.getAttribute("aria-label") || (e as HTMLElement).innerText || e.getAttribute("title") || e.getAttribute("href") || e.id || "") + "").replace(/\s+/g, " ").trim().slice(0, 60);
  66  |         const base = `${tag}|${e.getAttribute("role") || ""}|${name}|${e.getAttribute("href") || ""}`;
  67  |         seen[base] = (seen[base] ?? 0) + 1;
  68  |         if (`${base}#${seen[base]}` === key) return i;
  69  |       }
  70  |       return -1;
  71  |     },
  72  |     { sel: SELECTOR, key },
  73  |   );
  74  |   return idx < 0 ? null : page.locator(SELECTOR).nth(idx);
  75  | }
  76  | 
  77  | const snapshot = (page: Page) =>
  78  |   page.evaluate(() => ({
  79  |     url: location.href,
  80  |     dom: document.documentElement.outerHTML.length + ":" + (document.body.innerText || "").length,
  81  |     html: document.body.innerHTML,
  82  |     dialogs: document.querySelectorAll('[role="dialog"],[role="alertdialog"]').length,
  83  |   }));
  84  | 
  85  | export type Report = { route: string; clicked: number; skipped: string[]; dead: string[] };
  86  | 
  87  | async function exerciseRoute(page: Page, w: Watch, route: string, role: Role | null, report: Report[]) {
  88  |   const rep: Report = { route, clicked: 0, skipped: [], dead: [] };
  89  |   report.push(rep);
  90  |   const open = async () => {
  91  |     await page.goto(route);
  92  |     await page.waitForLoadState("networkidle").catch(() => {});
> 93  |     await page.waitForTimeout(400);
      |                ^ Error: page.waitForTimeout: Target page, context or browser has been closed
  94  |   };
  95  |   await open();
  96  |   const ctls = await describe(page);
  97  |   const origin = new URL(page.url()).origin;
  98  |   for (const c of ctls) {
  99  |     if (SKIP_NAME.test(c.name)) { rep.skipped.push(`${c.name} (destructive/session)`); continue; }
  100 |     if (new URL(page.url()).pathname !== new URL(route, origin).pathname) await open();
  101 |     let el = await locate(page, c.key);
  102 |     if (!el) { rep.skipped.push(`${c.name} (gone after earlier click)`); continue; }
  103 |     const href = await el.getAttribute("href");
  104 |     if (href && (/^(https?:)?\/\//.test(href) && !href.startsWith(origin) || /^(tel|mailto):/.test(href))) { rep.skipped.push(`${c.name} (external ${href})`); continue; }
  105 |     if ((await el.getAttribute("aria-disabled")) === "true" || (await el.isDisabled().catch(() => false))) { rep.skipped.push(`${c.name} (disabled with reason)`); continue; }
  106 |     await el.scrollIntoViewIfNeeded().catch(() => {});
  107 |     const before = await snapshot(page);
  108 |     const reqBefore = w.requests;
  109 |     let downloaded = false;
  110 |     const onDl = () => (downloaded = true);
  111 |     page.once("download", onDl);
  112 |     const tag = await el.evaluate((e) => e.tagName.toLowerCase());
  113 |     try {
  114 |       if (tag === "select") {
  115 |         const vals = await el.evaluate((e) => Array.from((e as HTMLSelectElement).options).map((o) => o.value));
  116 |         const cur = await el.inputValue();
  117 |         const other = vals.find((v) => v !== cur);
  118 |         if (!other) { rep.skipped.push(`${c.name} (select with one option)`); continue; }
  119 |         await el.selectOption(other, { timeout: 3000 });
  120 |       } else {
  121 |         await el.click({ timeout: 3000 });
  122 |       }
  123 |     } catch (e) {
  124 |       rep.dead.push(`${c.name}: click failed: ${(e as Error).message.split("\n")[0]}`);
  125 |       await page.keyboard.press("Escape").catch(() => {});
  126 |       continue;
  127 |     }
  128 |     rep.clicked++;
  129 |     let changed = false;
  130 |     for (let i = 0; i < 12 && !changed; i++) {
  131 |       await page.waitForTimeout(150);
  132 |       const after = await snapshot(page).catch(() => null);
  133 |       if (!after) { changed = true; break; }
  134 |       changed = after.url !== before.url || after.dialogs !== before.dialogs || after.html !== before.html || w.requests > reqBefore || downloaded;
  135 |     }
  136 |     page.off("download", onDl);
  137 |     if (!changed) rep.dead.push(`${c.name} [${c.key.split("|").slice(0, 2).join("|")}]`);
  138 |     // Return to a clean state for the next control.
  139 |     await page.keyboard.press("Escape").catch(() => {});
  140 |     if (tag === "select") await open();
  141 |   }
  142 |   void role;
  143 | }
  144 | 
  145 | function assertReport(report: Report[]) {
  146 |   const dead = report.flatMap((r) => r.dead.map((d) => `${r.route}: DEAD CONTROL ${d}`));
  147 |   test.info().annotations.push({ type: "controls", description: report.map((r) => `${r.route} clicked=${r.clicked} skipped=${r.skipped.length} dead=${r.dead.length}`).join(" | ") });
  148 |   console.log("SMOKE " + test.info().title + "\n" + report.map((r) => `  ${r.route}: clicked ${r.clicked}, skipped ${r.skipped.length} [${r.skipped.join("; ")}], dead ${r.dead.length}`).join("\n"));
  149 |   expect(dead, dead.join("\n")).toEqual([]);
  150 | }
  151 | 
  152 | async function suite(page: Page, w: Watch, routes: string[], role: Role | null) {
  153 |   const report: Report[] = [];
  154 |   for (const r of routes) await exerciseRoute(page, w, r, role, report);
  155 |   assertReport(report);
  156 | }
  157 | 
  158 | test("landing (public)", async ({ page, watch }) => {
  159 |   const w = watch(page, "landing");
  160 |   await suite(page, w, ["/"], null);
  161 | });
  162 | 
  163 | test("signin (public)", async ({ page, watch }) => {
  164 |   const w = watch(page, "signin");
  165 |   await suite(page, w, ["/signin"], null);
  166 | });
  167 | 
  168 | test("signin form: send code, wrong code is handled", async ({ page, watch }) => {
  169 |   const w = watch(page, "signin-otp");
  170 |   w.permit(401, /\/v1\/auth\/token$/);
  171 |   w.permit(400, /\/v1\/auth\/token$/);
  172 |   await page.goto("/signin");
  173 |   await page.getByLabel(/phone|email|login/i).first().fill("buyer@demo.sangama.example");
  174 |   await page.getByRole("button", { name: /send code/i }).click();
  175 |   await expect(page.getByLabel(/code/i).first()).toBeVisible();
  176 |   await page.getByLabel(/^code|one-time|code/i).last().fill("000000");
  177 |   await page.getByRole("button", { name: /verify|sign in/i }).first().click();
  178 |   await expect(page.getByRole("alert")).toContainText("did not match");
  179 | });
  180 | 
  181 | test("buyer", async ({ page, watch }) => {
  182 |   const w = watch(page, "buyer");
  183 |   await signInUi(page, "buyer");
  184 |   await suite(page, w, ["/buyer", "/buyer/new", `/buyer/orders/${openId}`, `/buyer/orders/${settledId}`], "buyer");
  185 | });
  186 | 
  187 | test("maker", async ({ page, watch }) => {
  188 |   const w = watch(page, "maker");
  189 |   await page.setViewportSize({ width: 360, height: 740 });
  190 |   await signInUi(page, "maker");
  191 |   await suite(page, w, ["/maker", "/maker/earnings"], "maker");
  192 | });
  193 | 
```