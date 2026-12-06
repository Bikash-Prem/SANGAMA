# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: roles.smoke.spec.ts >> not found route
- Location: e2e\web\roles.smoke.spec.ts:246:1

# Error details

```
Error: page.goto: net::ERR_CONNECTION_REFUSED at http://127.0.0.1:5177/definitely-not-a-page
Call log:
  - navigating to "http://127.0.0.1:5177/definitely-not-a-page", waiting until "load"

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
  29  | const BASE_SELECTOR = 'button, a[href], [role="button"], [role="tab"], [role="radio"], [role="switch"], [role="checkbox"], [role="menuitem"], summary, select, input[type="checkbox"], input[type="radio"]';
  30  | 
  31  | let SELECTOR = BASE_SELECTOR;
  32  | async function scope(page: Page) {
  33  |   const modal = await page.locator('[role="dialog"]').count();
  34  |   SELECTOR = modal ? BASE_SELECTOR.split(", ").map((x) => `[role="dialog"] ${x}`).join(", ") : BASE_SELECTOR;
  35  | }
  36  | 
  37  | async function describe(page: Page): Promise<Ctl[]> {
  38  |   return page.evaluate((sel) => {
  39  |     const seen: Record<string, number> = {};
  40  |     const out: { key: string; kind: "click" | "select"; name: string; skip?: string }[] = [];
  41  |     const vis = (e: Element) => {
  42  |       const r = (e as HTMLElement).getBoundingClientRect();
  43  |       const cs = getComputedStyle(e);
  44  |       return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none";
  45  |     };
  46  |     for (const e of Array.from(document.querySelectorAll(sel))) {
  47  |       if (!vis(e)) continue;
  48  |       const tag = e.tagName.toLowerCase();
  49  |       const name = ((e.getAttribute("aria-label") || (e as HTMLElement).innerText || e.getAttribute("title") || e.getAttribute("href") || e.id || "") + "").replace(/\s+/g, " ").trim().slice(0, 60);
  50  |       const href = e.getAttribute("href") || "";
  51  |       const base = `${tag}|${e.getAttribute("role") || ""}|${name}|${href}`;
  52  |       seen[base] = (seen[base] ?? 0) + 1;
  53  |       const key = `${base}#${seen[base]}`;
  54  |       out.push({ key, kind: tag === "select" ? "select" : "click", name });
  55  |     }
  56  |     return out;
  57  |   }, SELECTOR);
  58  | }
  59  | 
  60  | async function locate(page: Page, key: string) {
  61  |   const idx = await page.evaluate(
  62  |     ({ sel, key }) => {
  63  |       const seen: Record<string, number> = {};
  64  |       const els = Array.from(document.querySelectorAll(sel));
  65  |       for (let i = 0; i < els.length; i++) {
  66  |         const e = els[i];
  67  |         const r = (e as HTMLElement).getBoundingClientRect();
  68  |         const cs = getComputedStyle(e);
  69  |         if (!(r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none")) continue;
  70  |         const tag = e.tagName.toLowerCase();
  71  |         const name = ((e.getAttribute("aria-label") || (e as HTMLElement).innerText || e.getAttribute("title") || e.getAttribute("href") || e.id || "") + "").replace(/\s+/g, " ").trim().slice(0, 60);
  72  |         const base = `${tag}|${e.getAttribute("role") || ""}|${name}|${e.getAttribute("href") || ""}`;
  73  |         seen[base] = (seen[base] ?? 0) + 1;
  74  |         if (`${base}#${seen[base]}` === key) return i;
  75  |       }
  76  |       return -1;
  77  |     },
  78  |     { sel: SELECTOR, key },
  79  |   );
  80  |   return idx < 0 ? null : page.locator(SELECTOR).nth(idx);
  81  | }
  82  | 
  83  | const snapshot = (page: Page) =>
  84  |   page.evaluate(() => ({
  85  |     url: location.href,
  86  |     dom: document.documentElement.outerHTML.length + ":" + (document.body.innerText || "").length,
  87  |     html: document.body.innerHTML,
  88  |     focus: document.activeElement ? document.activeElement.tagName + (document.activeElement as HTMLElement).id : '',
  89  |     dialogs: document.querySelectorAll('[role="dialog"],[role="alertdialog"]').length,
  90  |   }));
  91  | 
  92  | export type Report = { route: string; clicked: number; skipped: string[]; dead: string[] };
  93  | 
  94  | async function exerciseRoute(page: Page, w: Watch, route: string, role: Role | null, report: Report[]) {
  95  |   const rep: Report = { route, clicked: 0, skipped: [], dead: [] };
  96  |   report.push(rep);
  97  |   const open = async () => {
> 98  |     await page.goto(route);
      |                ^ Error: page.goto: net::ERR_CONNECTION_REFUSED at http://127.0.0.1:5177/definitely-not-a-page
  99  |     if (await page.evaluate(() => localStorage.length > 0)) {
  100 |       await page.evaluate(() => localStorage.clear());
  101 |       await page.goto(route); // language is read at load; reload in English
  102 |     }
  103 |     await page.waitForLoadState("load");
  104 |     if (route === "/") await page.locator(".maplibregl-marker").first().waitFor({ timeout: 6000 }).catch(() => {});
  105 |     await page.waitForTimeout(900);
  106 |   };
  107 |   await open();
  108 |   await scope(page);
  109 |   const ctls = await describe(page);
  110 |   const origin = new URL(page.url()).origin;
  111 |   for (const c of ctls) {
  112 |     if (SKIP_NAME.test(c.name)) { rep.skipped.push(`${c.name} (destructive/session)`); continue; }
  113 |     await page.evaluate(() => localStorage.clear()).catch(() => {});
  114 |     await open();
  115 |     await scope(page); // fresh page per control: earlier clicks (language, filters, dialogs) must not shift the others
  116 |     let el = await locate(page, c.key);
  117 |     if (!el) { rep.skipped.push(`${c.name} (gone after earlier click)`); continue; }
  118 |     const info = await el.evaluate((e) => ({
  119 |       marker: !!e.closest(".maplibregl-marker"),
  120 |       skipLink: e.classList.contains("skip-link"),
  121 |       self: e.tagName === "A" && new URL((e as HTMLAnchorElement).href, location.href).href === location.href,
  122 |     }));
  123 |     if (info.self) { rep.skipped.push(`${c.name} (link to the current page)`); continue; }
  124 |     const href = await el.getAttribute("href");
  125 |     if (href && (/^(https?:)?\/\//.test(href) && !href.startsWith(origin) || /^(tel|mailto):/.test(href))) { rep.skipped.push(`${c.name} (external ${href})`); continue; }
  126 |     if ((await el.getAttribute("aria-disabled")) === "true" || (await el.isDisabled().catch(() => false))) { rep.skipped.push(`${c.name} (disabled with reason)`); continue; }
  127 |     await el.scrollIntoViewIfNeeded().catch(() => {});
  128 |     const before = await snapshot(page);
  129 |     const reqBefore = w.requests;
  130 |     let downloaded = false;
  131 |     const onDl = () => (downloaded = true);
  132 |     page.once("download", onDl);
  133 |     const tag = await el.evaluate((e) => e.tagName.toLowerCase());
  134 |     try {
  135 |       if (tag === "select") {
  136 |         const vals = await el.evaluate((e) => Array.from((e as HTMLSelectElement).options).map((o) => o.value));
  137 |         const cur = await el.inputValue();
  138 |         const other = vals.find((v) => v !== cur);
  139 |         if (!other) { rep.skipped.push(`${c.name} (select with one option)`); continue; }
  140 |         await el.selectOption(other, { timeout: 3000 });
  141 |       } else if (info.skipLink) {
  142 |         await el.focus();
  143 |         await page.keyboard.press("Enter");
  144 |       } else {
  145 |         // Visually hidden native inputs (sr-only radios behind a label card) are clicked through their label.
  146 |         const hiddenInput = tag === "input" && (await el.evaluate((n) => (n as HTMLElement).getBoundingClientRect().width <= 2));
  147 |         if (hiddenInput) await el.evaluate((n) => ((n.closest("label") ?? n) as HTMLElement).click());
  148 |         else await el.click({ timeout: 3000 });
  149 |       }
  150 |     } catch (e) {
  151 |       const html = await el.evaluate((n) => n.outerHTML.slice(0, 200)).catch(() => "?");
  152 |       rep.dead.push(`${c.name}: click failed: ${(e as Error).message.split(String.fromCharCode(10)).slice(0, 8).join(" / ")} HTML: ${html}`);
  153 |       await page.keyboard.press("Escape").catch(() => {});
  154 |       continue;
  155 |     }
  156 |     rep.clicked++;
  157 |     let changed = false;
  158 |     for (let i = 0; i < 12 && !changed; i++) {
  159 |       await page.waitForTimeout(150);
  160 |       const after = await snapshot(page).catch(() => null);
  161 |       if (!after) { changed = true; break; }
  162 |       changed = after.url !== before.url || after.dialogs !== before.dialogs || after.html !== before.html || (info.skipLink && after.focus !== before.focus) || w.requests > reqBefore || downloaded;
  163 |     }
  164 |     page.off("download", onDl);
  165 |     if (!changed) rep.dead.push(`${c.name} [${c.key.split("|").slice(0, 2).join("|")}]`);
  166 |     // Return to a clean state for the next control.
  167 |     await page.keyboard.press("Escape").catch(() => {});
  168 |     if (tag === "select") await open();
  169 |   }
  170 |   void role;
  171 | }
  172 | 
  173 | function assertReport(report: Report[]) {
  174 |   const dead = report.flatMap((r) => r.dead.map((d) => `${r.route}: DEAD CONTROL ${d}`));
  175 |   test.info().annotations.push({ type: "controls", description: report.map((r) => `${r.route} clicked=${r.clicked} skipped=${r.skipped.length} dead=${r.dead.length}`).join(" | ") });
  176 |   console.log("SMOKE " + test.info().title + "\n" + report.map((r) => `  ${r.route}: clicked ${r.clicked}, skipped ${r.skipped.length} [${r.skipped.join("; ")}], dead ${r.dead.length}`).join("\n"));
  177 |   expect(dead, dead.join("\n")).toEqual([]);
  178 | }
  179 | 
  180 | async function suite(page: Page, w: Watch, routes: string[], role: Role | null) {
  181 |   test.setTimeout(420_000);
  182 |   const report: Report[] = [];
  183 |   for (const r of routes) await exerciseRoute(page, w, r, role, report);
  184 |   assertReport(report);
  185 | }
  186 | 
  187 | test("landing (public)", async ({ page, watch }) => {
  188 |   const w = watch(page, "landing");
  189 |   await suite(page, w, ["/"], null);
  190 | });
  191 | 
  192 | test("signin (public)", async ({ page, watch }) => {
  193 |   const w = watch(page, "signin");
  194 |   await suite(page, w, ["/signin"], null);
  195 | });
  196 | 
  197 | test("signin form: send code, wrong code is handled", async ({ page, watch }) => {
  198 |   const w = watch(page, "signin-otp");
```