# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: roles.smoke.spec.ts >> demo
- Location: e2e\web\roles.smoke.spec.ts:251:1

# Error details

```
Error: /demo: DEAD CONTROL Steps: click failed: locator.click: Timeout 3000ms exceeded. / Call log: /   - waiting for locator('button, a[href], [role="button"], [role="tab"], [role="radio"], [role="switch"], [role="checkbox"], [role="menuitem"], summary, select, input[type="checkbox"], input[type="radio"]').nth(7) /     - locator resolved to <button type="button" aria-expanded="false" aria-controls="demo-steps-list" class="flex min-h-11 w-full items-center justify-between gap-2 text-left lg:pointer-events-none lg:min-h-0">…</button> /   - attempting click action /     2 × waiting for element to be visible, enabled and stable /       - element is visible, enabled and stable /       - scrolling into view if needed HTML: <button type="button" aria-expanded="false" aria-controls="demo-steps-list" class="flex min-h-11 w-full items-center justify-between gap-2 text-left lg:pointer-events-none lg:min-h-0"><span>Steps</spa

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 3

- Array []
+ Array [
+   "/demo: DEAD CONTROL Steps: click failed: locator.click: Timeout 3000ms exceeded. / Call log: /   - waiting for locator('button, a[href], [role=\"button\"], [role=\"tab\"], [role=\"radio\"], [role=\"switch\"], [role=\"checkbox\"], [role=\"menuitem\"], summary, select, input[type=\"checkbox\"], input[type=\"radio\"]').nth(7) /     - locator resolved to <button type=\"button\" aria-expanded=\"false\" aria-controls=\"demo-steps-list\" class=\"flex min-h-11 w-full items-center justify-between gap-2 text-left lg:pointer-events-none lg:min-h-0\">…</button> /   - attempting click action /     2 × waiting for element to be visible, enabled and stable /       - element is visible, enabled and stable /       - scrolling into view if needed HTML: <button type=\"button\" aria-expanded=\"false\" aria-controls=\"demo-steps-list\" class=\"flex min-h-11 w-full items-center justify-between gap-2 text-left lg:pointer-events-none lg:min-h-0\"><span>Steps</spa",
+ ]
```

# Page snapshot

```yaml
- generic [ref=f13e3]:
  - link "ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ಹೋಗಿ" [ref=f13e4] [cursor=pointer]:
    - /url: "#main"
  - banner [ref=f13e5]:
    - generic [ref=f13e6]:
      - link "SANGAMA home" [ref=f13e7] [cursor=pointer]:
        - /url: /
        - generic [ref=f13e13]: SANGAMA
      - radiogroup "Language / ಭಾಷೆ" [ref=f13e14]:
        - radio "EN" [ref=f13e15]
        - radio "ಕನ್ನಡ" [checked] [ref=f13e16]
  - main [ref=f13e17]:
    - generic [ref=f13e18]:
      - generic [ref=f13e19]:
        - heading "ಡೆಮೊ ರನ್ನರ್" [level=1] [ref=f13e20]
        - generic [ref=f13e21]: SYNTHETIC DEMO DATA
      - paragraph [ref=f13e24]: ನಿಜವಾದ API ಅನ್ನು ಕೃತಕ ಡೇಟಾದ ಮೇಲೆ ನಡೆಸುತ್ತದೆ. ಇಲ್ಲಿ ಯಾವುದೂ ನಿಜವಲ್ಲ.
    - status [ref=f13e25]
    - generic [ref=f13e26]:
      - button "ಹಂತ ನಡೆಸಿ" [ref=f13e27]
      - button "ಎಲ್ಲವನ್ನೂ ನಡೆಸಿ" [ref=f13e31]
      - button "ಮರುಹೊಂದಿಸಿ" [ref=f13e36]
      - paragraph [ref=f13e41]: ಮೊದಲ ಬಾರಿ ಡೆಮೊ ಮರುಹೊಂದಿಸಿ, ಹಂತ 1 ರಿಂದ ಆರಂಭಿಸುತ್ತದೆ.
    - generic [ref=f13e43]:
      - navigation "ಹಂತಗಳು" [ref=f13e44]:
        - heading "ಹಂತಗಳು" [level=2] [ref=f13e45]:
          - button "ಹಂತಗಳು"
        - list [ref=f13e46]:
          - listitem [ref=f13e47]:
            - generic [aria-hidden] [ref=f13e48]: "1"
            - generic [ref=f13e51]: ಖರೀದಿದಾರ 300 ತುಣುಕು ಕೇಳುತ್ತಾರೆ
            - generic [ref=f13e52]: ಬಾಕಿ
          - listitem [ref=f13e53]:
            - generic [aria-hidden] [ref=f13e54]: "2"
            - generic [ref=f13e57]: ಐದನೇ ಕುಶಲಕರ್ಮಿ ಫೋನಿನಲ್ಲಿ ಸಹಿ
            - generic [ref=f13e58]: ಬಾಕಿ
          - listitem [ref=f13e59]:
            - generic [aria-hidden] [ref=f13e60]: "3"
            - generic [ref=f13e63]: ಸಂಯೋಜಕರ ದರಪಟ್ಟಿ
            - generic [ref=f13e64]: ಬಾಕಿ
          - listitem [ref=f13e65]:
            - generic [aria-hidden] [ref=f13e66]: "4"
            - generic [ref=f13e69]: ಖರೀದಿದಾರ ಒಪ್ಪುತ್ತಾರೆ
            - generic [ref=f13e70]: ಬಾಕಿ
          - listitem [ref=f13e71]:
            - generic [aria-hidden] [ref=f13e72]: "5"
            - generic [ref=f13e75]: ಕುಶಲಕರ್ಮಿಗಳ ಒಪ್ಪಿಗೆ
            - generic [ref=f13e76]: ಬಾಕಿ
          - listitem [ref=f13e77]:
            - generic [aria-hidden] [ref=f13e78]: "6"
            - generic [ref=f13e81]: ಒಬ್ಬ ಕುಶಲಕರ್ಮಿ ಹಿಂದೆ ಸರಿಯುತ್ತಾರೆ
            - generic [ref=f13e82]: ಬಾಕಿ
          - listitem [ref=f13e83]:
            - generic [aria-hidden] [ref=f13e84]: "7"
            - generic [ref=f13e87]: ಆರ್ಡರ್ ಮರುಯೋಜನೆ
            - generic [ref=f13e88]: ಬಾಕಿ
          - listitem [ref=f13e89]:
            - generic [aria-hidden] [ref=f13e90]: "8"
            - generic [ref=f13e93]: ಫೋಟೋ ಗುಣಮಟ್ಟ ಪರಿಶೀಲನೆ
            - generic [ref=f13e94]: ಬಾಕಿ
          - listitem [ref=f13e95]:
            - generic [aria-hidden] [ref=f13e96]: "9"
            - generic [ref=f13e99]: ಸ್ಯಾಂಡ್‌ಬಾಕ್ಸ್ ಪಾವತಿ
            - generic [ref=f13e100]: ಬಾಕಿ
          - listitem [ref=f13e101]:
            - generic [aria-hidden] [ref=f13e102]: "10"
            - generic [ref=f13e105]: ಕರಕುಶಲ ಪಾಸ್‌ಪೋರ್ಟ್
            - generic [ref=f13e106]: ಬಾಕಿ
      - region "ಫಲಿತಾಂಶಗಳು" [ref=f13e107]:
        - heading "ಫಲಿತಾಂಶಗಳು" [level=2] [ref=f13e108]
        - generic [ref=f13e109]:
          - heading "ಇನ್ನೂ ಯಾವ ಹಂತವೂ ನಡೆದಿಲ್ಲ" [level=2] [ref=f13e115]
          - paragraph [ref=f13e116]: ಹಂತ ನಡೆಸಿ ಒಂದೊಂದೇ ಹಂತ ತೋರಿಸುತ್ತದೆ. ಎಲ್ಲವನ್ನೂ ನಡೆಸಿ ಉಳಿದವನ್ನು ಕ್ರಮವಾಗಿ ನಡೆಸಿ, ಮೊದಲ ವೈಫಲ್ಯದಲ್ಲಿ ನಿಲ್ಲುತ್ತದೆ.
  - contentinfo [ref=f13e117]:
    - generic [ref=f13e119]:
      - generic [ref=f13e120]:
        - paragraph [ref=f13e121]: SANGAMA
        - paragraph [ref=f13e122]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=f13e123]:
        - paragraph [ref=f13e124]: Product
        - list [ref=f13e125]:
          - listitem [ref=f13e126]:
            - link "How it works" [ref=f13e127] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=f13e128]:
            - link "Run the demo" [ref=f13e129] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=f13e130]:
            - link "Sign in" [ref=f13e131] [cursor=pointer]:
              - /url: /signin
      - generic [ref=f13e132]:
        - paragraph [ref=f13e133]: Privacy
        - list [ref=f13e134]:
          - listitem [ref=f13e135]: Makers' prices stay private.
          - listitem [ref=f13e136]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=f13e137]: Data requests go to the cluster admin.
      - generic [ref=f13e138]:
        - paragraph [ref=f13e139]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=f13e141]:
          - radio "EN" [ref=f13e142]
          - radio "ಕನ್ನಡ" [checked] [active] [ref=f13e143]
        - paragraph [ref=f13e144]: "Pilot: Channapatna. Payments run in sandbox mode."
```

# Test source

```ts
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
  98  |     await page.goto(route);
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
> 177 |   expect(dead, dead.join("\n")).toEqual([]);
      |                                 ^ Error: /demo: DEAD CONTROL Steps: click failed: locator.click: Timeout 3000ms exceeded. / Call log: /   - waiting for locator('button, a[href], [role="button"], [role="tab"], [role="radio"], [role="switch"], [role="checkbox"], [role="menuitem"], summary, select, input[type="checkbox"], input[type="radio"]').nth(7) /     - locator resolved to <button type="button" aria-expanded="false" aria-controls="demo-steps-list" class="flex min-h-11 w-full items-center justify-between gap-2 text-left lg:pointer-events-none lg:min-h-0">…</button> /   - attempting click action /     2 × waiting for element to be visible, enabled and stable /       - element is visible, enabled and stable /       - scrolling into view if needed HTML: <button type="button" aria-expanded="false" aria-controls="demo-steps-list" class="flex min-h-11 w-full items-center justify-between gap-2 text-left lg:pointer-events-none lg:min-h-0"><span>Steps</spa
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
  199 |   w.permit(401, /\/v1\/auth\/token$/);
  200 |   w.permit(400, /\/v1\/auth\/token$/);
  201 |   await page.goto("/signin");
  202 |   await page.getByLabel(/phone|email|login/i).first().fill("buyer@demo.sangama.example");
  203 |   await page.getByRole("button", { name: /send code/i }).click();
  204 |   await expect(page.getByLabel(/code/i).first()).toBeVisible();
  205 |   await page.getByLabel(/^code|one-time|code/i).last().fill("000000");
  206 |   await page.getByRole("button", { name: /verify|sign in/i }).first().click();
  207 |   await expect(page.getByRole("alert")).toContainText("did not match");
  208 | });
  209 | 
  210 | test("buyer", async ({ page, watch }) => {
  211 |   const w = watch(page, "buyer");
  212 |   await signInUi(page, "buyer");
  213 |   await suite(page, w, ["/buyer", "/buyer/new", `/buyer/orders/${openId}`, `/buyer/orders/${settledId}`], "buyer");
  214 | });
  215 | 
  216 | test("maker", async ({ page, watch }) => {
  217 |   const w = watch(page, "maker");
  218 |   await page.setViewportSize({ width: 360, height: 740 });
  219 |   await signInUi(page, "maker");
  220 |   await suite(page, w, ["/maker", "/maker/earnings"], "maker");
  221 | });
  222 | 
  223 | test("coordinator", async ({ page, watch }) => {
  224 |   const w = watch(page, "coordinator");
  225 |   await signInUi(page, "coordinator");
  226 |   await suite(page, w, ["/coordinator", `/coordinator/orders/${openId}`, `/coordinator/orders/${settledId}`], "coordinator");
  227 | });
  228 | 
  229 | test("admin", async ({ page, watch }) => {
  230 |   const w = watch(page, "admin");
  231 |   await signInUi(page, "admin");
  232 |   await suite(page, w, ["/admin", "/admin/crafts", "/admin/fees", "/admin/privacy", "/admin/audit"], "admin");
  233 | });
  234 | 
  235 | test("passport (public)", async ({ page, watch }) => {
  236 |   const w = watch(page, "passport");
  237 |   await suite(page, w, [`/passport/${passportId}`], null);
  238 | });
  239 | 
  240 | test("passport missing shows the 404 page without unhandled errors", async ({ page, watch }) => {
  241 |   watch(page, "passport-404");
  242 |   await page.goto("/passport/doesnotexist");
  243 |   await expect(page.getByRole("heading", { level: 2, name: "This passport does not exist or was withdrawn." })).toBeVisible();
  244 | });
  245 | 
  246 | test("not found route", async ({ page, watch }) => {
  247 |   const w = watch(page, "notfound");
  248 |   await suite(page, w, ["/definitely-not-a-page"], null);
  249 | });
  250 | 
  251 | test("demo", async ({ page, watch }) => {
  252 |   const w = watch(page, "demo");
  253 |   await suite(page, w, ["/demo"], null);
  254 | });
  255 | 
  256 | test("role guards: signed out and wrong role are redirected", async ({ page, watch }) => {
  257 |   watch(page, "guards");
  258 |   await page.goto("/buyer");
  259 |   await expect(page).toHaveURL(/\/signin\?next=%2Fbuyer/);
  260 |   await signInUi(page, "buyer");
  261 |   for (const p of ["/admin", "/coordinator", "/maker"]) {
  262 |     await page.goto(p);
  263 |     await expect(page).toHaveURL(/\/buyer$/);
  264 |   }
  265 | });
  266 | 
  267 | test("API role guards answer 401/403 (not handled by UI, checked directly)", async ({ request }) => {
  268 |   const r = await api(request, "buyer", `/v1/orders/${openId}/makers/maker1/approve`, { method: "POST", data: {}, key: key() });
  269 |   expect([401, 403]).toContain(r.status);
  270 |   const r2 = await api(request, "maker", "/v1/dev/demo/reset", { method: "POST", key: key() });
  271 |   expect([401, 403]).toContain(r2.status);
  272 | });
  273 | 
```