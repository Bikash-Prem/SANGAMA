# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: a11y.spec.ts >> axe @1440 >> kanban @1440
- Location: e2e\web\a11y.spec.ts:52:7

# Error details

```
Error: critical/serious axe violations:
serious label-content-name-mismatch (2 nodes): Elements must have their visible text as part of their accessible name
    #card-ord_71531962e6cb
    #card-ord_328da20d2f28

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 5

- Array []
+ Array [
+   "serious label-content-name-mismatch (2 nodes): Elements must have their visible text as part of their accessible name
+     #card-ord_71531962e6cb
+     #card-ord_328da20d2f28",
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
      - navigation "Main" [ref=f1e14]:
        - link "Board" [ref=f1e15] [cursor=pointer]:
          - /url: /coordinator
      - generic [ref=f1e16]:
        - status [ref=f1e17]: Live
        - radiogroup "Language / ಭಾಷೆ" [ref=f1e19]:
          - radio "EN" [checked] [ref=f1e20]
          - radio "ಕನ್ನಡ" [ref=f1e21]
        - combobox "Dev role" [ref=f1e22]:
          - generic: Coordinator
        - button "Sign out" [ref=f1e27]
  - main [ref=f1e31]:
    - generic [ref=f1e32]:
      - generic [ref=f1e34]:
        - paragraph [ref=f1e35]: Coordinator · Channapatna cluster
        - heading "Order board" [level=1] [ref=f1e36]
      - generic [ref=f1e37]:
        - generic [ref=f1e38]:
          - term [ref=f1e39]: Open orders
          - definition [ref=f1e40]:
            - generic [ref=f1e41]:
              - generic [ref=f1e42]: "1"
              - text: "1"
            - generic [ref=f1e43]: orders
        - generic [ref=f1e44]:
          - term [ref=f1e45]: Pieces to source
          - definition [ref=f1e46]:
            - generic [ref=f1e47]:
              - generic [ref=f1e48]: "20"
              - text: "20"
            - generic [ref=f1e49]: pieces not yet signed
        - generic [ref=f1e50]:
          - term [ref=f1e51]: Maker approvals pending
          - definition [ref=f1e52]:
            - generic [ref=f1e53]:
              - generic [ref=f1e54]: "0"
              - text: "0"
            - generic [ref=f1e55]: lines
        - generic [ref=f1e56]:
          - term [ref=f1e57]: Quality queue
          - definition [ref=f1e58]:
            - generic [ref=f1e59]:
              - generic [ref=f1e60]: "0"
              - text: "0"
            - generic [ref=f1e61]: lots waiting
      - group "Board filters"
      - generic [ref=f1e63]:
        - generic [ref=f1e65]:
          - region "Mandate pending" [ref=f1e66]:
            - generic [ref=f1e67]:
              - heading "Mandate pending" [level=2] [ref=f1e68]
              - generic [ref=f1e69]: "1"
            - list [ref=f1e70]:
              - listitem [ref=f1e71]:
                - button "Order 71531962, Lacquered rattle (synthetic), Sourcing makers. Press Enter to open, Space to move." [ref=f1e72]:
                  - generic [ref=f1e73]:
                    - generic [ref=f1e74]: "71531962"
                    - generic [ref=f1e75]: Sourcing makers
                  - paragraph [ref=f1e81]: Lacquered rattle (synthetic)
                  - paragraph [ref=f1e82]: 20 pieces ordered
                  - generic [ref=f1e83]:
                    - img "Firm 0 of 20 pieces, 20 being sourced, 0 unsourced" [ref=f1e85]
                    - paragraph [ref=f1e87]: Firm 0 · 20 being sourced
                  - paragraph [ref=f1e88]:
                    - text: Needed by
                    - time [ref=f1e91]: 1 Mar 2027
          - region "Confirmed" [ref=f1e92]:
            - generic [ref=f1e93]:
              - heading "Confirmed" [level=2] [ref=f1e94]
              - generic [ref=f1e95]: "0"
            - list [ref=f1e96]:
              - listitem [ref=f1e97]: No orders here
          - region "In production" [ref=f1e98]:
            - generic [ref=f1e99]:
              - heading "In production" [level=2] [ref=f1e100]
              - generic [ref=f1e101]: "0"
            - list [ref=f1e102]:
              - listitem [ref=f1e103]: No orders here
          - region "QC" [ref=f1e104]:
            - generic [ref=f1e105]:
              - heading "QC" [level=2] [ref=f1e106]
              - generic [ref=f1e107]: "0"
            - list [ref=f1e108]:
              - listitem [ref=f1e109]: No orders here
          - region "Dispatched" [ref=f1e110]:
            - generic [ref=f1e111]:
              - heading "Dispatched" [level=2] [ref=f1e112]
              - generic [ref=f1e113]: "1"
            - list [ref=f1e114]:
              - listitem [ref=f1e115]:
                - button "Order 328DA20D, Lacquered rattle (synthetic), Delivered and settled. Press Enter to open, Space to move." [ref=f1e116]:
                  - generic [ref=f1e117]:
                    - generic [ref=f1e118]: 328DA20D
                    - generic [ref=f1e119]: Delivered and settled
                  - paragraph [ref=f1e123]: Lacquered rattle (synthetic)
                  - paragraph [ref=f1e124]: 300 pieces ordered
                  - generic [ref=f1e125]:
                    - img "Firm 300 of 300 pieces, 0 being sourced, 0 unsourced" [ref=f1e127]
                    - paragraph [ref=f1e129]: Firm 300
                  - paragraph [ref=f1e130]:
                    - text: Needed by
                    - time [ref=f1e133]: 6 Jan 2027
        - status [ref=f1e134]
  - contentinfo [ref=f1e135]:
    - generic [ref=f1e137]:
      - generic [ref=f1e138]:
        - paragraph [ref=f1e139]: SANGAMA
        - paragraph [ref=f1e140]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=f1e141]:
        - paragraph [ref=f1e142]: Product
        - list [ref=f1e143]:
          - listitem [ref=f1e144]:
            - link "How it works" [ref=f1e145] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=f1e146]:
            - link "Run the demo" [ref=f1e147] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=f1e148]:
            - link "Sign in" [ref=f1e149] [cursor=pointer]:
              - /url: /signin
      - generic [ref=f1e150]:
        - paragraph [ref=f1e151]: Privacy
        - list [ref=f1e152]:
          - listitem [ref=f1e153]: Makers' prices stay private.
          - listitem [ref=f1e154]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=f1e155]: Data requests go to the cluster admin.
      - generic [ref=f1e156]:
        - paragraph [ref=f1e157]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=f1e159]:
          - radio "EN" [checked] [ref=f1e160]
          - radio "ಕನ್ನಡ" [ref=f1e161]
        - paragraph [ref=f1e162]: "Pilot: Channapatna. Payments run in sandbox mode."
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