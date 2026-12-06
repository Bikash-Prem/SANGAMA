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
              - text: "20"
              - generic [ref=e44]: "20"
            - generic [ref=e45]: pieces signed
          - generic [ref=e46]:
            - img "Firm 20 of 20 pieces, 0 being sourced, 0 unsourced" [ref=e47]
            - list [ref=e49]:
              - listitem [ref=e50]:
                - text: Firm
                - generic [ref=e52]: "20"
              - listitem [ref=e53]:
                - text: Being sourced
                - generic [ref=e55]: "0"
              - listitem [ref=e56]:
                - text: Unsourced
                - generic [ref=e58]: "0"
        - generic [ref=e59]:
          - generic [ref=e60]:
            - term [ref=e61]: Open orders
            - definition [ref=e62]: "1"
          - generic [ref=e63]:
            - term [ref=e64]: As of
            - definition [ref=e65]:
              - time [ref=e66]: 15:05
        - paragraph [ref=e67]: Pieces makers have signed for, added up. This is not an order.
    - region "Four steps, and nothing is promised before it is signed" [ref=e69]:
      - generic [ref=e70]:
        - paragraph [ref=e71]: How it works
        - heading "Four steps, and nothing is promised before it is signed" [level=2] [ref=e72]
      - list [ref=e73]:
        - listitem [ref=e74]:
          - generic [aria-hidden] [ref=e76]: "01"
          - heading "1. Buyer asks" [level=3] [ref=e80]:
            - generic [ref=e81]: "1."
            - text: Buyer asks
          - paragraph [ref=e82]: Tell us the product, quantity and the date you need it by. The assistant helps you shape the request.
        - listitem [ref=e83]:
          - generic [aria-hidden] [ref=e85]: "02"
          - heading "2. Makers sign by phone" [level=3] [ref=e91]:
            - generic [ref=e92]: "2."
            - text: Makers sign by phone
          - paragraph [ref=e93]: Each maker gives a capacity mandate on a call, in their own language.
          - list [ref=e94]:
            - listitem [ref=e95]: Quantity
            - listitem [ref=e96]: Date
            - listitem [ref=e97]: Private least price
            - listitem [ref=e98]: Read back
            - listitem [ref=e99]: Press 1
        - listitem [ref=e100]:
          - generic [aria-hidden] [ref=e102]: "03"
          - heading "3. Guard checks every quote" [level=3] [ref=e107]:
            - generic [ref=e108]: "3."
            - text: Guard checks every quote
          - paragraph [ref=e109]: A rule-checker compares each quote with signed capacity. If the pieces, date or price are not covered, it refuses and says why.
        - listitem [ref=e110]:
          - generic [aria-hidden] [ref=e112]: "04"
          - heading "4. Makers approve, work, get paid" [level=3] [ref=e117]:
            - generic [ref=e118]: "4."
            - text: Makers approve, work, get paid
          - paragraph [ref=e119]: Each maker approves their share before work starts. Payouts settle in sandbox mode during the pilot.
    - region "Where the makers are" [ref=e121]:
      - generic [ref=e122]:
        - paragraph [ref=e123]: Clusters
        - heading "Where the makers are" [level=2] [ref=e124]
        - paragraph [ref=e125]: Dots show clusters with makers on SANGAMA. A dot pulses when a new mandate lands.
      - generic [ref=e127]:
        - img "Map of clusters" [ref=e130]:
          - generic:
            - region "Map" [ref=e131]
            - button "Map marker" [ref=e132] [cursor=pointer]:
              - generic [ref=e133]: Channapatna cluster (pilot)
            - button "Map marker" [ref=e134] [cursor=pointer]:
              - generic [ref=e135]: Ilkal cluster
          - generic [ref=e136]:
            - button "Zoom in" [ref=e137] [cursor=pointer]
            - button "Zoom out" [ref=e139] [cursor=pointer]
        - generic [ref=e141]:
          - heading "Clusters" [level=3] [ref=e142]
          - list [ref=e143]:
            - listitem [ref=e144]:
              - generic [ref=e146]:
                - paragraph [ref=e147]: Channapatna cluster (pilot)
                - paragraph [ref=e148]: Ramanagara
                - paragraph [ref=e149]: "Fewer than 5 makers: hidden for privacy"
            - listitem [ref=e155]:
              - generic [ref=e157]:
                - paragraph [ref=e158]: Ilkal cluster
                - paragraph [ref=e159]: Bagalkot
                - paragraph [ref=e160]: "Fewer than 5 makers: hidden for privacy"
    - region "AI talks. A rule-checker approves." [ref=e167]:
      - generic [ref=e168]:
        - paragraph [ref=e169]: Who decides
        - heading "AI talks. A rule-checker approves." [level=2] [ref=e170]
      - generic [ref=e171]:
        - generic [ref=e172]:
          - heading "The AI assistant" [level=3] [ref=e178]
          - paragraph [ref=e179]: Talks with buyers. Never commits anything.
          - list [ref=e180]:
            - listitem [ref=e181]: Answers questions about crafts, sizes and timing
            - listitem [ref=e184]: Explains what the guard decided, in plain words
            - listitem [ref=e187]: Drafts the request with you before it is sent
        - generic [ref=e190]:
          - heading "The deterministic guard" [level=3] [ref=e196]
          - paragraph [ref=e197]: Approves only what makers have signed.
          - list [ref=e198]:
            - listitem [ref=e199]: Checks quantity, date and price against signed mandates
            - listitem [ref=e202]: Refuses anything not covered and gives the reason word for word
            - listitem [ref=e205]: Never sees a promise the makers did not make
          - figure [ref=e208]:
            - generic [ref=e209]:
              - generic [ref=e210]: Example
              - generic [ref=e211]: Example refusal. Not a live order.
            - status [ref=e212]:
              - generic [ref=e213]:
                - heading "Not enough signed capacity" [level=3] [ref=e216]
                - generic [ref=e217]: SHORT
              - generic [ref=e218]:
                - paragraph [ref=e219]: "Guard says:"
                - blockquote [ref=e220]: only 240 of 300 are signed for 2027-02-14
                - paragraph [ref=e222]: The buyer can wait for more makers to sign or lower the quantity. Nothing is quoted for the missing 60.
    - region "Built for a phone call, not an app" [ref=e224]:
      - generic [ref=e225]:
        - generic [ref=e226]:
          - generic [ref=e227]:
            - paragraph [ref=e228]: For makers
            - heading "Built for a phone call, not an app" [level=2] [ref=e229]
            - paragraph [ref=e230]: Makers never need a smartphone. A missed call gets a call back, and the whole flow works on the keypad.
          - list [ref=e231]:
            - listitem [ref=e232]:
              - heading "Voice first" [level=3] [ref=e236]
              - paragraph [ref=e237]: Say the number or type it on the keypad. Every answer is read back before it is saved.
            - listitem [ref=e238]:
              - heading "Kannada first" [level=3] [ref=e243]
              - paragraph [ref=e244]: Calls start in Kannada. English is one key away.
            - listitem [ref=e245]:
              - heading "Prices stay private" [level=3] [ref=e250]
              - paragraph [ref=e251]: A maker's least price is never shown to buyers or other makers.
            - listitem [ref=e252]:
              - heading "No penalties" [level=3] [ref=e256]
              - paragraph [ref=e257]: Makers can decline an order or withdraw. Nobody is charged for saying no.
        - figure [ref=e258]:
          - generic [ref=e265]:
            - paragraph [ref=e266]: Example call
            - generic [ref=e267]: Lines from the phone flow. Kannada first, English below.
          - list [ref=e268]:
            - listitem [ref=e269]:
              - paragraph [ref=e270]: ಎಷ್ಟು ತುಣುಕುಗಳನ್ನು ಮಾಡಬಹುದು? ಸಂಖ್ಯೆಯನ್ನು ಹೇಳಿ, ಅಥವಾ ಒತ್ತಿ ನಂತರ ಹ್ಯಾಶ್ ಒತ್ತಿ.
              - paragraph [ref=e271]: How many pieces can you make? Say the number, or type it and press hash.
            - listitem [ref=e272]:
              - paragraph [ref=e273]: ಒಂದು ತುಣುಕಿಗೆ ನೀವು ಒಪ್ಪುವ ಕನಿಷ್ಠ ಬೆಲೆ ಎಷ್ಟು ರೂಪಾಯಿ? ಒತ್ತಿ, ನಂತರ ಹ್ಯಾಶ್. ಇದು ನಿಮಗೆ ಮಾತ್ರ ಕಾಣುತ್ತದೆ.
              - paragraph [ref=e274]: What is the least price per piece you accept, in rupees? Type it, then hash. Only you will see this.
            - listitem [ref=e275]:
              - paragraph [ref=e276]: ನೀವು ನಿರಾಕರಿಸಿದ್ದೀರಿ. ಯಾವುದೇ ದಂಡವಿಲ್ಲ.
              - paragraph [ref=e277]: You declined. There is no penalty.
          - paragraph [ref=e278]: Kannada lines are waiting for review by speakers from the cluster.
  - contentinfo [ref=e279]:
    - generic [ref=e281]:
      - generic [ref=e282]:
        - paragraph [ref=e283]: SANGAMA
        - paragraph [ref=e284]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=e285]:
        - paragraph [ref=e286]: Product
        - list [ref=e287]:
          - listitem [ref=e288]:
            - link "How it works" [ref=e289] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=e290]:
            - link "Run the demo" [ref=e291] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=e292]:
            - link "Sign in" [ref=e293] [cursor=pointer]:
              - /url: /signin
      - generic [ref=e294]:
        - paragraph [ref=e295]: Privacy
        - list [ref=e296]:
          - listitem [ref=e297]: Makers' prices stay private.
          - listitem [ref=e298]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=e299]: Data requests go to the cluster admin.
      - generic [ref=e300]:
        - paragraph [ref=e301]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=e303]:
          - radio "EN" [checked] [ref=e304]
          - radio "ಕನ್ನಡ" [ref=e305]
        - paragraph [ref=e306]: "Pilot: Channapatna. Payments run in sandbox mode."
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