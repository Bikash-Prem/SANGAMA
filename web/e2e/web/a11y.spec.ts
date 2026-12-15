import AxeBuilder from "@axe-core/playwright";
import fs from "node:fs";
import path from "node:path";
import { api, expect, resetApi, signInUi, test, type Role } from "./helpers";

const STEPS = [
  "request_300",
  "fifth_maker_signs",
  "quote",
  "buyer_accept",
  "maker_approvals",
  "withdrawal",
  "replan",
  "quality",
  "settle",
  "passport",
];
const key = () => `qa-${Math.random().toString(36).slice(2)}`;
const OUT = path.resolve(process.cwd(), "../qa/results/axe");
let settledId = "";
let openId = "";
let passportId = "";
let signedMandateId = "";

test.beforeAll(async ({ request }) => {
  await resetApi(request);
  for (const s of STEPS) {
    const r = await api(request, "coordinator", `/v1/dev/demo/step/${s}`, { method: "POST", key: key() });
    expect(r.status).toBe(200);
    settledId = r.body.order_id ?? settledId;
    if (s === "passport") passportId = r.body.result.passport_id;
  }
  const o = await api(request, "buyer", "/v1/orders", {
    method: "POST",
    key: key(),
    data: { design_class: "channapatna-rattle-v1", qty: 20, deadline: "2027-03-01", sourcing_days: 7 },
  });
  openId = o.body.order_id;
  const mine = await api(request, "maker", "/v1/order-mandates");
  signedMandateId = mine.body.items.find((m: any) => m.status === "SIGNED")?.id ?? "";
  expect(signedMandateId, "the demo run leaves a signed order agreement for maker1").not.toBe("");
  fs.mkdirSync(OUT, { recursive: true });
});

type Screen = { name: string; role: Role | null; path: () => string; ready?: RegExp };
const SCREENS: Screen[] = [
  { name: "shop-home", role: null, path: () => "/" },
  { name: "landing", role: null, path: () => "/about" },
  { name: "shop-search", role: null, path: () => "/search?category=toys" },
  { name: "shop-product", role: null, path: () => "/item/gift-set-five" },
  { name: "shop-product-buyer", role: "buyer", path: () => "/item/gift-set-five" },
  { name: "reviews-queue", role: "coordinator", path: () => "/coordinator/reviews" },
  { name: "shop-cart", role: null, path: () => "/cart" },
  { name: "shop-custom", role: null, path: () => "/custom" },
  { name: "shop-account", role: null, path: () => "/account" },
  { name: "shop-orders", role: "buyer", path: () => "/orders" },
  { name: "signin", role: null, path: () => "/signin" },
  { name: "privacy", role: null, path: () => "/privacy" },
  { name: "demo", role: null, path: () => "/demo" },
  { name: "passport", role: null, path: () => `/passport/${passportId}` },
  { name: "passport-404", role: null, path: () => "/passport/doesnotexist" },
  { name: "notfound", role: null, path: () => "/nope" },
  { name: "buyer-home", role: "buyer", path: () => "/buyer" },
  { name: "buyer-new", role: "buyer", path: () => "/buyer/new" },
  { name: "tracker-open", role: "buyer", path: () => `/buyer/orders/${openId}` },
  { name: "tracker-settled", role: "buyer", path: () => `/buyer/orders/${settledId}` },
  { name: "maker-home", role: "maker", path: () => "/maker" },
  { name: "seller", role: "maker", path: () => "/sell" },
  { name: "maker-mandate", role: "maker", path: () => "/maker/mandate" },
  { name: "sell-explainer", role: null, path: () => "/become-a-seller" },
  { name: "sell-apply", role: "buyer", path: () => "/seller/apply" },
  { name: "sell-shop", role: "maker", path: () => "/seller/shop" },
  { name: "sell-listing-new", role: "maker", path: () => "/seller/listing/new" },
  { name: "sell-staff", role: "coordinator", path: () => "/coordinator/sellers" },
  { name: "sell-admin", role: "admin", path: () => "/admin/sellers" },
  { name: "sell-messages", role: "buyer", path: () => "/notifications" },
  { name: "maker-agreements", role: "maker", path: () => "/maker/agreements" },
  { name: "maker-radio", role: "maker", path: () => "/maker/radio" },
  { name: "staff-radio", role: "coordinator", path: () => "/radio" },
  { name: "maker-agreement-signed", role: "maker", path: () => `/maker/agreements/${signedMandateId}` },
  { name: "staff-agreement", role: "coordinator", path: () => `/agreements/${signedMandateId}` },
  { name: "maker-earnings", role: "maker", path: () => "/maker/earnings" },
  { name: "kanban", role: "coordinator", path: () => "/coordinator" },
  { name: "kanban-drawer", role: "coordinator", path: () => `/coordinator/orders/${settledId}` },
  { name: "admin-clusters", role: "admin", path: () => "/admin" },
  { name: "admin-crafts", role: "admin", path: () => "/admin/crafts" },
  { name: "admin-fees", role: "admin", path: () => "/admin/fees" },
  { name: "admin-privacy", role: "admin", path: () => "/admin/privacy" },
  { name: "admin-audit", role: "admin", path: () => "/admin/audit" },
];

for (const width of [360, 1440]) {
  test.describe(`axe @${width}`, () => {
    for (const s of SCREENS) {
      test(`${s.name} @${width}`, async ({ page, watch }) => {
        watch(page, s.name);
        await page.setViewportSize({ width, height: width === 360 ? 740 : 900 });
        if (s.role) await signInUi(page, s.role);
        await page.goto(s.path());
        await page.waitForLoadState("load");
        await page.waitForTimeout(1200); // let count-up and entry animations settle
        const res = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"]).analyze();
        fs.writeFileSync(path.join(OUT, `${s.name}-${width}.json`), JSON.stringify(res, null, 1));
        const bad = res.violations.filter((v) => v.impact === "critical" || v.impact === "serious");
        const list = bad.map(
          (v) =>
            `${v.impact} ${v.id} (${v.nodes.length} nodes): ${v.help}\n    ${v.nodes
              .slice(0, 3)
              .map((n) => n.target.join(" "))
              .join("\n    ")}`,
        );
        console.log(
          `AXE ${s.name} ${width}: critical=${bad.filter((v) => v.impact === "critical").length} serious=${bad.filter((v) => v.impact === "serious").length} total=${res.violations.length}`,
        );
        expect(list, `critical/serious axe violations:\n${list.join("\n")}`).toEqual([]);
      });
    }
  });
}
