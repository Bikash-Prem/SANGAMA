# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: a11y.spec.ts >> axe @1440 >> landing @1440
- Location: e2e\web\a11y.spec.ts:52:7

# Error details

```
Error: critical/serious axe violations:
serious label-content-name-mismatch (2 nodes): Elements must have their visible text as part of their accessible name
    .group.min-h-11.min-w-11:nth-child(2)
    .group.min-h-11.min-w-11:nth-child(3)
serious nested-interactive (1 nodes): Interactive controls must not be nested
    .min-h-\[320px\]

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 7

- Array []
+ Array [
+   "serious label-content-name-mismatch (2 nodes): Elements must have their visible text as part of their accessible name
+     .group.min-h-11.min-w-11:nth-child(2)
+     .group.min-h-11.min-w-11:nth-child(3)",
+   "serious nested-interactive (1 nodes): Interactive controls must not be nested
+     .min-h-\\[320px\\]",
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
  1  | import AxeBuilder from "@axe-core/playwright";
  2  | import fs from "node:fs";
  3  | import path from "node:path";
  4  | import { api, expect, resetApi, signInUi, test, type Role } from "./helpers";
  5  | 
  6  | const STEPS = ["request_300", "fifth_maker_signs", "quote", "buyer_accept", "maker_approvals", "withdrawal", "replan", "quality", "settle", "passport"];
  7  | const key = () => `qa-${Math.random().toString(36).slice(2)}`;
  8  | const OUT = path.resolve(process.cwd(), "../qa/results/axe");
  9  | let settledId = "";
  10 | let openId = "";
  11 | let passportId = "";
  12 | 
  13 | test.beforeAll(async ({ request }) => {
  14 |   await resetApi(request);
  15 |   for (const s of STEPS) {
  16 |     const r = await api(request, "coordinator", `/v1/dev/demo/step/${s}`, { method: "POST", key: key() });
  17 |     expect(r.status).toBe(200);
  18 |     settledId = r.body.order_id ?? settledId;
  19 |     if (s === "passport") passportId = r.body.result.passport_id;
  20 |   }
  21 |   const o = await api(request, "buyer", "/v1/orders", { method: "POST", key: key(), data: { design_class: "channapatna-rattle-v1", qty: 20, deadline: "2027-03-01", sourcing_days: 7 } });
  22 |   openId = o.body.order_id;
  23 |   fs.mkdirSync(OUT, { recursive: true });
  24 | });
  25 | 
  26 | type Screen = { name: string; role: Role | null; path: () => string; ready?: RegExp };
  27 | const SCREENS: Screen[] = [
  28 |   { name: "landing", role: null, path: () => "/" },
  29 |   { name: "signin", role: null, path: () => "/signin" },
  30 |   { name: "demo", role: null, path: () => "/demo" },
  31 |   { name: "passport", role: null, path: () => `/passport/${passportId}` },
  32 |   { name: "passport-404", role: null, path: () => "/passport/doesnotexist" },
  33 |   { name: "notfound", role: null, path: () => "/nope" },
  34 |   { name: "buyer-home", role: "buyer", path: () => "/buyer" },
  35 |   { name: "buyer-new", role: "buyer", path: () => "/buyer/new" },
  36 |   { name: "tracker-open", role: "buyer", path: () => `/buyer/orders/${openId}` },
  37 |   { name: "tracker-settled", role: "buyer", path: () => `/buyer/orders/${settledId}` },
  38 |   { name: "maker-home", role: "maker", path: () => "/maker" },
  39 |   { name: "maker-earnings", role: "maker", path: () => "/maker/earnings" },
  40 |   { name: "kanban", role: "coordinator", path: () => "/coordinator" },
  41 |   { name: "kanban-drawer", role: "coordinator", path: () => `/coordinator/orders/${settledId}` },
  42 |   { name: "admin-clusters", role: "admin", path: () => "/admin" },
  43 |   { name: "admin-crafts", role: "admin", path: () => "/admin/crafts" },
  44 |   { name: "admin-fees", role: "admin", path: () => "/admin/fees" },
  45 |   { name: "admin-privacy", role: "admin", path: () => "/admin/privacy" },
  46 |   { name: "admin-audit", role: "admin", path: () => "/admin/audit" },
  47 | ];
  48 | 
  49 | for (const width of [360, 1440]) {
  50 |   test.describe(`axe @${width}`, () => {
  51 |     for (const s of SCREENS) {
  52 |       test(`${s.name} @${width}`, async ({ page, watch }) => {
  53 |         watch(page, s.name);
  54 |         await page.setViewportSize({ width, height: width === 360 ? 740 : 900 });
  55 |         if (s.role) await signInUi(page, s.role);
  56 |         await page.goto(s.path());
  57 |         await page.waitForLoadState("load");
  58 |         await page.waitForTimeout(1200); // let count-up and entry animations settle
  59 |         const res = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"]).analyze();
  60 |         fs.writeFileSync(path.join(OUT, `${s.name}-${width}.json`), JSON.stringify(res, null, 1));
  61 |         const bad = res.violations.filter((v) => v.impact === "critical" || v.impact === "serious");
  62 |         const list = bad.map((v) => `${v.impact} ${v.id} (${v.nodes.length} nodes): ${v.help}\n    ${v.nodes.slice(0, 3).map((n) => n.target.join(" ")).join("\n    ")}`);
  63 |         console.log(`AXE ${s.name} ${width}: critical=${bad.filter((v) => v.impact === "critical").length} serious=${bad.filter((v) => v.impact === "serious").length} total=${res.violations.length}`);
> 64 |         expect(list, `critical/serious axe violations:\n${list.join("\n")}`).toEqual([]);
     |                                                                              ^ Error: critical/serious axe violations:
  65 |       });
  66 |     }
  67 |   });
  68 | }
  69 | 
```