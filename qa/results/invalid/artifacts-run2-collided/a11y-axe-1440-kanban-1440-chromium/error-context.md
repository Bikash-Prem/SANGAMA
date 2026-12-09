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
serious label-content-name-mismatch (1 nodes): Elements must have their visible text as part of their accessible name
    #card-ord_980cbc1dfede

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 4

- Array []
+ Array [
+   "serious label-content-name-mismatch (1 nodes): Elements must have their visible text as part of their accessible name
+     #card-ord_980cbc1dfede",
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
              - generic [ref=f1e48]: "60"
              - text: "60"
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
      - group "Board filters" [ref=f1e63]:
        - button "Needs attention 1" [ref=f1e64]:
          - text: Needs attention
          - generic [ref=f1e67]: "1"
      - generic [ref=f1e68]:
        - generic [ref=f1e70]:
          - region "Mandate pending" [ref=f1e71]:
            - generic [ref=f1e72]:
              - heading "Mandate pending" [level=2] [ref=f1e73]
              - generic [ref=f1e74]: "0"
            - list [ref=f1e75]:
              - listitem [ref=f1e76]: No orders here
          - region "Confirmed" [ref=f1e77]:
            - generic [ref=f1e78]:
              - heading "Confirmed" [level=2] [ref=f1e79]
              - generic [ref=f1e80]: "0"
            - list [ref=f1e81]:
              - listitem [ref=f1e82]: No orders here
          - region "In production" [ref=f1e83]:
            - generic [ref=f1e84]:
              - heading "In production" [level=2] [ref=f1e85]
              - generic [ref=f1e86]: "1"
              - generic [ref=f1e87]:
                - generic [ref=f1e90]: "1"
                - generic [ref=f1e91]: Needs attention
            - list [ref=f1e92]:
              - listitem [ref=f1e93]:
                - button "Order 980CBC1D, Lacquered rattle (synthetic), Re-planning. Press Enter to open, Space to move." [ref=f1e94]:
                  - generic [ref=f1e95]:
                    - generic [ref=f1e96]: 980CBC1D
                    - generic [ref=f1e97]: Re-planning
                  - paragraph [ref=f1e103]: Lacquered rattle (synthetic)
                  - paragraph [ref=f1e104]: 300 pieces ordered
                  - generic [ref=f1e105]:
                    - img "Firm 240 of 300 pieces, 0 being sourced, 60 unsourced" [ref=f1e107]
                    - paragraph [ref=f1e109]: Firm 240 · 60 unsourced
                  - paragraph [ref=f1e110]:
                    - text: Needed by
                    - time [ref=f1e113]: 5 Jan 2027
                  - generic [ref=f1e117]:
                    - generic [ref=f1e118]: "Needs attention:"
                    - text: "Re-planning: needs a new maker plan"
          - region "QC" [ref=f1e119]:
            - generic [ref=f1e120]:
              - heading "QC" [level=2] [ref=f1e121]
              - generic [ref=f1e122]: "0"
            - list [ref=f1e123]:
              - listitem [ref=f1e124]: No orders here
          - region "Dispatched" [ref=f1e125]:
            - generic [ref=f1e126]:
              - heading "Dispatched" [level=2] [ref=f1e127]
              - generic [ref=f1e128]: "0"
            - list [ref=f1e129]:
              - listitem [ref=f1e130]: No orders here
        - status [ref=f1e131]
  - contentinfo [ref=f1e132]:
    - generic [ref=f1e134]:
      - generic [ref=f1e135]:
        - paragraph [ref=f1e136]: SANGAMA
        - paragraph [ref=f1e137]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=f1e138]:
        - paragraph [ref=f1e139]: Product
        - list [ref=f1e140]:
          - listitem [ref=f1e141]:
            - link "How it works" [ref=f1e142] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=f1e143]:
            - link "Run the demo" [ref=f1e144] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=f1e145]:
            - link "Sign in" [ref=f1e146] [cursor=pointer]:
              - /url: /signin
      - generic [ref=f1e147]:
        - paragraph [ref=f1e148]: Privacy
        - list [ref=f1e149]:
          - listitem [ref=f1e150]: Makers' prices stay private.
          - listitem [ref=f1e151]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=f1e152]: Data requests go to the cluster admin.
      - generic [ref=f1e153]:
        - paragraph [ref=f1e154]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=f1e156]:
          - radio "EN" [checked] [ref=f1e157]
          - radio "ಕನ್ನಡ" [ref=f1e158]
        - paragraph [ref=f1e159]: "Pilot: Channapatna. Payments run in sandbox mode."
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