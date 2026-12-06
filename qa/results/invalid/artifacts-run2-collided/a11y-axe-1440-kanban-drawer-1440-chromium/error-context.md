# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: a11y.spec.ts >> axe @1440 >> kanban-drawer @1440
- Location: e2e\web\a11y.spec.ts:52:7

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: 200
Received: 409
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
> 17 |     expect(r.status).toBe(200);
     |                      ^ Error: expect(received).toBe(expected) // Object.is equality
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
  64 |         expect(list, `critical/serious axe violations:\n${list.join("\n")}`).toEqual([]);
  65 |       });
  66 |     }
  67 |   });
  68 | }
  69 | 
```