# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: a11y.spec.ts >> axe @360 >> landing @360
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
      - button "Menu" [ref=e14]
  - main [ref=e16]:
    - region "One order. Many hands." [ref=e17]:
      - generic [ref=e18]:
        - paragraph [ref=e19]: Bulk orders from craft clusters
        - heading "One order. Many hands." [level=1] [ref=e20]
        - paragraph [ref=e21]: Each maker signs, by phone, how many pieces they can make, by when and at what least price, and every quote you get is checked against that signed capacity.
        - generic [ref=e22]:
          - link "Request a bulk order" [ref=e23] [cursor=pointer]:
            - /url: /signin?next=/buyer/new
          - link "Watch the demo run" [ref=e26] [cursor=pointer]:
            - /url: /demo
        - paragraph [ref=e30]: Payments run in sandbox mode during the pilot.
      - region "Signed capacity in the pilot cluster Channapatna cluster (pilot)" [ref=e32]:
        - generic [ref=e33]:
          - status [ref=e34]: Live from demo data
          - generic [ref=e36]: SYNTHETIC DEMO DATA
        - heading "Signed capacity in the pilot cluster Channapatna cluster (pilot)" [level=2] [ref=e39]:
          - text: Signed capacity in the pilot cluster
          - generic [ref=e40]: Channapatna cluster (pilot)
        - generic [ref=e41]:
          - paragraph [ref=e42]:
            - generic [ref=e43]:
              - text: "40"
              - generic [ref=e44]: "40"
            - generic [ref=e45]: pieces signed
          - generic [ref=e46]:
            - img "Firm 20 of 40 pieces, 20 being sourced, 0 unsourced" [ref=e47]
            - list [ref=e50]:
              - listitem [ref=e51]:
                - text: Firm
                - generic [ref=e53]: "20"
              - listitem [ref=e54]:
                - text: Being sourced
                - generic [ref=e56]: "20"
              - listitem [ref=e57]:
                - text: Unsourced
                - generic [ref=e59]: "0"
        - generic [ref=e60]:
          - generic [ref=e61]:
            - term [ref=e62]: Open orders
            - definition [ref=e63]: "1"
          - generic [ref=e64]:
            - term [ref=e65]: As of
            - definition [ref=e66]:
              - time [ref=e67]: 15:05
        - paragraph [ref=e68]: Pieces makers have signed for, added up. This is not an order.
    - region "Four steps, and nothing is promised before it is signed" [ref=e70]:
      - generic [ref=e71]:
        - paragraph [ref=e72]: How it works
        - heading "Four steps, and nothing is promised before it is signed" [level=2] [ref=e73]
      - list [ref=e74]:
        - listitem [ref=e75]:
          - generic [aria-hidden] [ref=e77]: "01"
          - heading "1. Buyer asks" [level=3] [ref=e81]:
            - generic [ref=e82]: "1."
            - text: Buyer asks
          - paragraph [ref=e83]: Tell us the product, quantity and the date you need it by. The assistant helps you shape the request.
        - listitem [ref=e84]:
          - generic [aria-hidden] [ref=e86]: "02"
          - heading "2. Makers sign by phone" [level=3] [ref=e92]:
            - generic [ref=e93]: "2."
            - text: Makers sign by phone
          - paragraph [ref=e94]: Each maker gives a capacity mandate on a call, in their own language.
          - list [ref=e95]:
            - listitem [ref=e96]: Quantity
            - listitem [ref=e97]: Date
            - listitem [ref=e98]: Private least price
            - listitem [ref=e99]: Read back
            - listitem [ref=e100]: Press 1
        - listitem [ref=e101]:
          - generic [aria-hidden] [ref=e103]: "03"
          - heading "3. Guard checks every quote" [level=3] [ref=e108]:
            - generic [ref=e109]: "3."
            - text: Guard checks every quote
          - paragraph [ref=e110]: A rule-checker compares each quote with signed capacity. If the pieces, date or price are not covered, it refuses and says why.
        - listitem [ref=e111]:
          - generic [aria-hidden] [ref=e113]: "04"
          - heading "4. Makers approve, work, get paid" [level=3] [ref=e118]:
            - generic [ref=e119]: "4."
            - text: Makers approve, work, get paid
          - paragraph [ref=e120]: Each maker approves their share before work starts. Payouts settle in sandbox mode during the pilot.
    - region "Where the makers are" [ref=e122]:
      - generic [ref=e123]:
        - paragraph [ref=e124]: Clusters
        - heading "Where the makers are" [level=2] [ref=e125]
        - paragraph [ref=e126]: Dots show clusters with makers on SANGAMA. A dot pulses when a new mandate lands.
      - generic [ref=e128]:
        - img "Map of clusters" [ref=e131]:
          - generic:
            - region "Map" [ref=e132]
            - button "Map marker" [ref=e133] [cursor=pointer]:
              - generic [ref=e134]: Channapatna cluster (pilot)
            - button "Map marker" [ref=e135] [cursor=pointer]:
              - generic [ref=e136]: Ilkal cluster
          - generic [ref=e137]:
            - button "Zoom in" [ref=e138] [cursor=pointer]
            - button "Zoom out" [ref=e140] [cursor=pointer]
        - generic [ref=e142]:
          - heading "Clusters" [level=3] [ref=e143]
          - list [ref=e144]:
            - listitem [ref=e145]:
              - generic [ref=e147]:
                - paragraph [ref=e148]: Channapatna cluster (pilot)
                - paragraph [ref=e149]: Ramanagara
                - paragraph [ref=e150]: 5 active mandates
            - listitem [ref=e151]:
              - generic [ref=e153]:
                - paragraph [ref=e154]: Ilkal cluster
                - paragraph [ref=e155]: Bagalkot
                - paragraph [ref=e156]: "Fewer than 5 makers: hidden for privacy"
    - region "AI talks. A rule-checker approves." [ref=e163]:
      - generic [ref=e164]:
        - paragraph [ref=e165]: Who decides
        - heading "AI talks. A rule-checker approves." [level=2] [ref=e166]
      - generic [ref=e167]:
        - generic [ref=e168]:
          - heading "The AI assistant" [level=3] [ref=e174]
          - paragraph [ref=e175]: Talks with buyers. Never commits anything.
          - list [ref=e176]:
            - listitem [ref=e177]: Answers questions about crafts, sizes and timing
            - listitem [ref=e180]: Explains what the guard decided, in plain words
            - listitem [ref=e183]: Drafts the request with you before it is sent
        - generic [ref=e186]:
          - heading "The deterministic guard" [level=3] [ref=e192]
          - paragraph [ref=e193]: Approves only what makers have signed.
          - list [ref=e194]:
            - listitem [ref=e195]: Checks quantity, date and price against signed mandates
            - listitem [ref=e198]: Refuses anything not covered and gives the reason word for word
            - listitem [ref=e201]: Never sees a promise the makers did not make
          - figure [ref=e204]:
            - generic [ref=e205]:
              - generic [ref=e206]: Example
              - generic [ref=e207]: Example refusal. Not a live order.
            - status [ref=e208]:
              - generic [ref=e209]:
                - heading "Not enough signed capacity" [level=3] [ref=e212]
                - generic [ref=e213]: SHORT
              - generic [ref=e214]:
                - paragraph [ref=e215]: "Guard says:"
                - blockquote [ref=e216]: only 240 of 300 are signed for 2027-02-14
                - paragraph [ref=e218]: The buyer can wait for more makers to sign or lower the quantity. Nothing is quoted for the missing 60.
    - region "Built for a phone call, not an app" [ref=e220]:
      - generic [ref=e221]:
        - generic [ref=e222]:
          - generic [ref=e223]:
            - paragraph [ref=e224]: For makers
            - heading "Built for a phone call, not an app" [level=2] [ref=e225]
            - paragraph [ref=e226]: Makers never need a smartphone. A missed call gets a call back, and the whole flow works on the keypad.
          - list [ref=e227]:
            - listitem [ref=e228]:
              - heading "Voice first" [level=3] [ref=e232]
              - paragraph [ref=e233]: Say the number or type it on the keypad. Every answer is read back before it is saved.
            - listitem [ref=e234]:
              - heading "Kannada first" [level=3] [ref=e239]
              - paragraph [ref=e240]: Calls start in Kannada. English is one key away.
            - listitem [ref=e241]:
              - heading "Prices stay private" [level=3] [ref=e246]
              - paragraph [ref=e247]: A maker's least price is never shown to buyers or other makers.
            - listitem [ref=e248]:
              - heading "No penalties" [level=3] [ref=e252]
              - paragraph [ref=e253]: Makers can decline an order or withdraw. Nobody is charged for saying no.
        - figure [ref=e254]:
          - generic [ref=e261]:
            - paragraph [ref=e262]: Example call
            - generic [ref=e263]: Lines from the phone flow. Kannada first, English below.
          - list [ref=e264]:
            - listitem [ref=e265]:
              - paragraph [ref=e266]: ಎಷ್ಟು ತುಣುಕುಗಳನ್ನು ಮಾಡಬಹುದು? ಸಂಖ್ಯೆಯನ್ನು ಹೇಳಿ, ಅಥವಾ ಒತ್ತಿ ನಂತರ ಹ್ಯಾಶ್ ಒತ್ತಿ.
              - paragraph [ref=e267]: How many pieces can you make? Say the number, or type it and press hash.
            - listitem [ref=e268]:
              - paragraph [ref=e269]: ಒಂದು ತುಣುಕಿಗೆ ನೀವು ಒಪ್ಪುವ ಕನಿಷ್ಠ ಬೆಲೆ ಎಷ್ಟು ರೂಪಾಯಿ? ಒತ್ತಿ, ನಂತರ ಹ್ಯಾಶ್. ಇದು ನಿಮಗೆ ಮಾತ್ರ ಕಾಣುತ್ತದೆ.
              - paragraph [ref=e270]: What is the least price per piece you accept, in rupees? Type it, then hash. Only you will see this.
            - listitem [ref=e271]:
              - paragraph [ref=e272]: ನೀವು ನಿರಾಕರಿಸಿದ್ದೀರಿ. ಯಾವುದೇ ದಂಡವಿಲ್ಲ.
              - paragraph [ref=e273]: You declined. There is no penalty.
          - paragraph [ref=e274]: Kannada lines are waiting for review by speakers from the cluster.
  - contentinfo [ref=e275]:
    - generic [ref=e277]:
      - generic [ref=e278]:
        - paragraph [ref=e279]: SANGAMA
        - paragraph [ref=e280]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=e281]:
        - paragraph [ref=e282]: Product
        - list [ref=e283]:
          - listitem [ref=e284]:
            - link "How it works" [ref=e285] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=e286]:
            - link "Run the demo" [ref=e287] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=e288]:
            - link "Sign in" [ref=e289] [cursor=pointer]:
              - /url: /signin
      - generic [ref=e290]:
        - paragraph [ref=e291]: Privacy
        - list [ref=e292]:
          - listitem [ref=e293]: Makers' prices stay private.
          - listitem [ref=e294]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=e295]: Data requests go to the cluster admin.
      - generic [ref=e296]:
        - paragraph [ref=e297]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=e299]:
          - radio "EN" [checked] [ref=e300]
          - radio "ಕನ್ನಡ" [ref=e301]
        - paragraph [ref=e302]: "Pilot: Channapatna. Payments run in sandbox mode."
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