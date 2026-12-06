# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: roles.smoke.spec.ts >> signin (public)
- Location: e2e\web\roles.smoke.spec.ts:163:1

# Error details

```
Error: /signin: DEAD CONTROL Skip to content: click failed: locator.click: Timeout 3000ms exceeded.

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 3

- Array []
+ Array [
+   "/signin: DEAD CONTROL Skip to content: click failed: locator.click: Timeout 3000ms exceeded.",
+ ]
```

# Page snapshot

```yaml
- generic [ref=f1e3]:
  - link "ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ಹೋಗಿ" [ref=f1e4] [cursor=pointer]:
    - /url: "#main"
  - banner [ref=f1e5]:
    - link "SANGAMA home" [ref=f1e6] [cursor=pointer]:
      - /url: /
      - generic [ref=f1e12]: SANGAMA
    - radiogroup "Language / ಭಾಷೆ" [ref=f1e13]:
      - radio "EN" [ref=f1e14]
      - radio "ಕನ್ನಡ" [checked] [active] [ref=f1e15]
  - main [ref=f1e16]:
    - generic [ref=f1e17]:
      - heading "ಸಂಗಮಕ್ಕೆ ಒಳಗೆ ಬನ್ನಿ" [level=1] [ref=f1e18]
      - paragraph [ref=f1e19]: Makers sign in by phone. Buyers and coordinators use the email their organisation registered.
      - generic [ref=f1e21]:
        - generic [ref=f1e22]:
          - generic [ref=f1e23]: ಫೋನ್ ಅಥವಾ ಇಮೇಲ್ (required)
          - textbox "ಫೋನ್ ಅಥವಾ ಇಮೇಲ್ (required)" [ref=f1e25]
        - button "ಕೋಡ್ ಕಳುಹಿಸಿ Enter your phone or email first" [disabled] [ref=f1e26]:
          - generic [ref=f1e30]: ಕೋಡ್ ಕಳುಹಿಸಿ
          - generic [ref=f1e31]: Enter your phone or email first
    - region "ಅಭಿವೃದ್ಧಿ ಪ್ರವೇಶ" [ref=f1e32]:
      - heading "ಅಭಿವೃದ್ಧಿ ಪ್ರವೇಶ" [level=2] [ref=f1e33]
      - paragraph [ref=f1e34]: ಪಾತ್ರ ಆಯ್ಕೆ ಮಾಡಿ.
      - list [ref=f1e35]:
        - listitem [ref=f1e36]:
          - button "ಖರೀದಿದಾರ buyer1" [ref=f1e37]:
            - generic [ref=f1e42]:
              - generic [ref=f1e43]: ಖರೀದಿದಾರ
              - generic [ref=f1e44]: buyer1
        - listitem [ref=f1e47]:
          - button "ಕುಶಲಕರ್ಮಿ maker1" [ref=f1e48]:
            - generic [ref=f1e54]:
              - generic [ref=f1e55]: ಕುಶಲಕರ್ಮಿ
              - generic [ref=f1e56]: maker1
        - listitem [ref=f1e59]:
          - button "ಸಂಯೋಜಕ coord1" [ref=f1e60]:
            - generic [ref=f1e67]:
              - generic [ref=f1e68]: ಸಂಯೋಜಕ
              - generic [ref=f1e69]: coord1
        - listitem [ref=f1e72]:
          - button "ನಿರ್ವಾಹಕ admin1" [ref=f1e73]:
            - generic [ref=f1e77]:
              - generic [ref=f1e78]: ನಿರ್ವಾಹಕ
              - generic [ref=f1e79]: admin1
      - status [ref=f1e82]:
        - generic [ref=f1e85]: Demo data. Nothing here is real.
```

# Test source

```ts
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
  93  |     await page.waitForTimeout(400);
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
> 149 |   expect(dead, dead.join("\n")).toEqual([]);
      |                                 ^ Error: /signin: DEAD CONTROL Skip to content: click failed: locator.click: Timeout 3000ms exceeded.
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
  194 | test("coordinator", async ({ page, watch }) => {
  195 |   const w = watch(page, "coordinator");
  196 |   await signInUi(page, "coordinator");
  197 |   await suite(page, w, ["/coordinator", `/coordinator/orders/${openId}`, `/coordinator/orders/${settledId}`], "coordinator");
  198 | });
  199 | 
  200 | test("admin", async ({ page, watch }) => {
  201 |   const w = watch(page, "admin");
  202 |   await signInUi(page, "admin");
  203 |   await suite(page, w, ["/admin", "/admin/crafts", "/admin/fees", "/admin/privacy", "/admin/audit"], "admin");
  204 | });
  205 | 
  206 | test("passport (public)", async ({ page, watch }) => {
  207 |   const w = watch(page, "passport");
  208 |   await suite(page, w, [`/passport/${passportId}`], null);
  209 | });
  210 | 
  211 | test("passport missing shows the 404 page without unhandled errors", async ({ page, watch }) => {
  212 |   watch(page, "passport-404");
  213 |   await page.goto("/passport/doesnotexist");
  214 |   await expect(page.getByText("This passport does not exist or was withdrawn.")).toBeVisible();
  215 | });
  216 | 
  217 | test("not found route", async ({ page, watch }) => {
  218 |   const w = watch(page, "notfound");
  219 |   await suite(page, w, ["/definitely-not-a-page"], null);
  220 | });
  221 | 
  222 | test("demo", async ({ page, watch }) => {
  223 |   const w = watch(page, "demo");
  224 |   await suite(page, w, ["/demo"], null);
  225 | });
  226 | 
  227 | test("role guards: signed out and wrong role are redirected", async ({ page, watch }) => {
  228 |   watch(page, "guards");
  229 |   await page.goto("/buyer");
  230 |   await expect(page).toHaveURL(/\/signin\?next=%2Fbuyer/);
  231 |   await signInUi(page, "buyer");
  232 |   for (const p of ["/admin", "/coordinator", "/maker"]) {
  233 |     await page.goto(p);
  234 |     await expect(page).toHaveURL(/\/buyer$/);
  235 |   }
  236 | });
  237 | 
  238 | test("API role guards answer 401/403 (not handled by UI, checked directly)", async ({ request }) => {
  239 |   const r = await api(request, "buyer", `/v1/orders/${openId}/makers/maker1/approve`, { method: "POST", data: {}, key: key() });
  240 |   expect([401, 403]).toContain(r.status);
  241 |   const r2 = await api(request, "maker", "/v1/dev/demo/reset", { method: "POST", key: key() });
  242 |   expect([401, 403]).toContain(r2.status);
  243 | });
  244 | 
```