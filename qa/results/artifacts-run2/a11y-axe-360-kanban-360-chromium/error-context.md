# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: a11y.spec.ts >> axe @360 >> kanban @360
- Location: e2e\web\a11y.spec.ts:52:7

# Error details

```
Error: critical/serious axe violations:
serious label-content-name-mismatch (2 nodes): Elements must have their visible text as part of their accessible name
    #card-ord_7e084339c01c
    #card-ord_b7fd18bf187c

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 5

- Array []
+ Array [
+   "serious label-content-name-mismatch (2 nodes): Elements must have their visible text as part of their accessible name
+     #card-ord_7e084339c01c
+     #card-ord_b7fd18bf187c",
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
        - /url: /coordinator
        - generic [ref=f1e13]: SANGAMA
      - button "Open menu" [ref=f1e14]
  - main [ref=f1e16]:
    - generic [ref=f1e17]:
      - generic [ref=f1e19]:
        - paragraph [ref=f1e20]: Coordinator · Channapatna cluster
        - heading "Order board" [level=1] [ref=f1e21]
      - generic [ref=f1e22]:
        - generic [ref=f1e23]:
          - term [ref=f1e24]: Open orders
          - definition [ref=f1e25]:
            - generic [ref=f1e26]:
              - generic [ref=f1e27]: "1"
              - text: "1"
            - generic [ref=f1e28]: orders
        - generic [ref=f1e29]:
          - term [ref=f1e30]: Pieces to source
          - definition [ref=f1e31]:
            - generic [ref=f1e32]:
              - generic [ref=f1e33]: "20"
              - text: "20"
            - generic [ref=f1e34]: pieces not yet signed
        - generic [ref=f1e35]:
          - term [ref=f1e36]: Maker approvals pending
          - definition [ref=f1e37]:
            - generic [ref=f1e38]:
              - generic [ref=f1e39]: "0"
              - text: "0"
            - generic [ref=f1e40]: lines
        - generic [ref=f1e41]:
          - term [ref=f1e42]: Quality queue
          - definition [ref=f1e43]:
            - generic [ref=f1e44]:
              - generic [ref=f1e45]: "0"
              - text: "0"
            - generic [ref=f1e46]: lots waiting
      - group "Board filters"
      - generic [ref=f1e48]:
        - navigation "Jump to column" [ref=f1e49]:
          - button "Mandate pending 1" [ref=f1e50]:
            - text: Mandate pending
            - generic [ref=f1e51]: "1"
          - button "Confirmed 0" [ref=f1e52]:
            - text: Confirmed
            - generic [ref=f1e53]: "0"
          - button "In production 0" [ref=f1e54]:
            - text: In production
            - generic [ref=f1e55]: "0"
          - button "QC 0" [ref=f1e56]:
            - text: QC
            - generic [ref=f1e57]: "0"
          - button "Dispatched 1" [ref=f1e58]:
            - text: Dispatched
            - generic [ref=f1e59]: "1"
        - generic [ref=f1e61]:
          - region "Mandate pending" [ref=f1e62]:
            - generic [ref=f1e63]:
              - heading "Mandate pending" [level=2] [ref=f1e64]
              - generic [ref=f1e65]: "1"
            - list [ref=f1e66]:
              - listitem [ref=f1e67]:
                - button "Order 7E084339, Lacquered rattle (synthetic), Sourcing makers. Press Enter to open, Space to move." [ref=f1e68]:
                  - generic [ref=f1e69]:
                    - generic [ref=f1e70]: "7E084339"
                    - generic [ref=f1e71]: Sourcing makers
                  - paragraph [ref=f1e77]: Lacquered rattle (synthetic)
                  - paragraph [ref=f1e78]: 20 pieces ordered
                  - generic [ref=f1e79]:
                    - img "Firm 0 of 20 pieces, 20 being sourced, 0 unsourced" [ref=f1e81]
                    - paragraph [ref=f1e83]: Firm 0 · 20 being sourced
                  - paragraph [ref=f1e84]:
                    - text: Needed by
                    - time [ref=f1e87]: 1 Mar 2027
          - region "Confirmed" [ref=f1e88]:
            - generic [ref=f1e89]:
              - heading "Confirmed" [level=2] [ref=f1e90]
              - generic [ref=f1e91]: "0"
            - list [ref=f1e92]:
              - listitem [ref=f1e93]: No orders here
          - region "In production" [ref=f1e94]:
            - generic [ref=f1e95]:
              - heading "In production" [level=2] [ref=f1e96]
              - generic [ref=f1e97]: "0"
            - list [ref=f1e98]:
              - listitem [ref=f1e99]: No orders here
          - region "QC" [ref=f1e100]:
            - generic [ref=f1e101]:
              - heading "QC" [level=2] [ref=f1e102]
              - generic [ref=f1e103]: "0"
            - list [ref=f1e104]:
              - listitem [ref=f1e105]: No orders here
          - region "Dispatched" [ref=f1e106]:
            - generic [ref=f1e107]:
              - heading "Dispatched" [level=2] [ref=f1e108]
              - generic [ref=f1e109]: "1"
            - list [ref=f1e110]:
              - listitem [ref=f1e111]:
                - button "Order B7FD18BF, Lacquered rattle (synthetic), Delivered and settled. Press Enter to open, Space to move." [ref=f1e112]:
                  - generic [ref=f1e113]:
                    - generic [ref=f1e114]: B7FD18BF
                    - generic [ref=f1e115]: Delivered and settled
                  - paragraph [ref=f1e119]: Lacquered rattle (synthetic)
                  - paragraph [ref=f1e120]: 300 pieces ordered
                  - generic [ref=f1e121]:
                    - img "Firm 300 of 300 pieces, 0 being sourced, 0 unsourced" [ref=f1e123]
                    - paragraph [ref=f1e125]: Firm 300
                  - paragraph [ref=f1e126]:
                    - text: Needed by
                    - time [ref=f1e129]: 6 Jan 2027
        - status [ref=f1e130]
  - contentinfo [ref=f1e131]:
    - generic [ref=f1e133]:
      - generic [ref=f1e134]:
        - paragraph [ref=f1e135]: SANGAMA
        - paragraph [ref=f1e136]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=f1e137]:
        - paragraph [ref=f1e138]: Product
        - list [ref=f1e139]:
          - listitem [ref=f1e140]:
            - link "How it works" [ref=f1e141] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=f1e142]:
            - link "Run the demo" [ref=f1e143] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=f1e144]:
            - link "Sign in" [ref=f1e145] [cursor=pointer]:
              - /url: /signin
      - generic [ref=f1e146]:
        - paragraph [ref=f1e147]: Privacy
        - list [ref=f1e148]:
          - listitem [ref=f1e149]: Makers' prices stay private.
          - listitem [ref=f1e150]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=f1e151]: Data requests go to the cluster admin.
      - generic [ref=f1e152]:
        - paragraph [ref=f1e153]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=f1e155]:
          - radio "EN" [checked] [ref=f1e156]
          - radio "ಕನ್ನಡ" [ref=f1e157]
        - paragraph [ref=f1e158]: "Pilot: Channapatna. Payments run in sandbox mode."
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