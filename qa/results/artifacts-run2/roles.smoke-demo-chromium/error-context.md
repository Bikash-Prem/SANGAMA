# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: roles.smoke.spec.ts >> demo
- Location: e2e\web\roles.smoke.spec.ts:249:1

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
- generic [ref=f27e3]:
  - link "ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ಹೋಗಿ" [ref=f27e4] [cursor=pointer]:
    - /url: "#main"
  - banner [ref=f27e5]:
    - generic [ref=f27e6]:
      - link "SANGAMA home" [ref=f27e7] [cursor=pointer]:
        - /url: /
        - generic [ref=f27e13]: SANGAMA
      - radiogroup "Language / ಭಾಷೆ" [ref=f27e14]:
        - radio "EN" [ref=f27e15]
        - radio "ಕನ್ನಡ" [checked] [ref=f27e16]
  - main [ref=f27e17]:
    - generic [ref=f27e18]:
      - generic [ref=f27e19]:
        - heading "ಡೆಮೊ ರನ್ನರ್" [level=1] [ref=f27e20]
        - generic [ref=f27e21]: SYNTHETIC DEMO DATA
      - paragraph [ref=f27e24]: ನಿಜವಾದ API ಅನ್ನು ಕೃತಕ ಡೇಟಾದ ಮೇಲೆ ನಡೆಸುತ್ತದೆ. ಇಲ್ಲಿ ಯಾವುದೂ ನಿಜವಲ್ಲ.
    - status [ref=f27e25]
    - generic [ref=f27e26]:
      - button "ಹಂತ ನಡೆಸಿ" [ref=f27e27]
      - button "ಎಲ್ಲವನ್ನೂ ನಡೆಸಿ" [ref=f27e31]
      - button "ಮರುಹೊಂದಿಸಿ" [ref=f27e36]
      - paragraph [ref=f27e41]: ಮೊದಲ ಬಾರಿ ಡೆಮೊ ಮರುಹೊಂದಿಸಿ, ಹಂತ 1 ರಿಂದ ಆರಂಭಿಸುತ್ತದೆ.
    - generic [ref=f27e43]:
      - navigation "ಹಂತಗಳು" [ref=f27e44]:
        - heading "ಹಂತಗಳು" [level=2] [ref=f27e45]:
          - button "ಹಂತಗಳು"
        - list [ref=f27e46]:
          - listitem [ref=f27e47]:
            - generic [aria-hidden] [ref=f27e48]: "1"
            - generic [ref=f27e51]: ಖರೀದಿದಾರ 300 ತುಣುಕು ಕೇಳುತ್ತಾರೆ
            - generic [ref=f27e52]: ಬಾಕಿ
          - listitem [ref=f27e53]:
            - generic [aria-hidden] [ref=f27e54]: "2"
            - generic [ref=f27e57]: ಐದನೇ ಕುಶಲಕರ್ಮಿ ಫೋನಿನಲ್ಲಿ ಸಹಿ
            - generic [ref=f27e58]: ಬಾಕಿ
          - listitem [ref=f27e59]:
            - generic [aria-hidden] [ref=f27e60]: "3"
            - generic [ref=f27e63]: ಸಂಯೋಜಕರ ದರಪಟ್ಟಿ
            - generic [ref=f27e64]: ಬಾಕಿ
          - listitem [ref=f27e65]:
            - generic [aria-hidden] [ref=f27e66]: "4"
            - generic [ref=f27e69]: ಖರೀದಿದಾರ ಒಪ್ಪುತ್ತಾರೆ
            - generic [ref=f27e70]: ಬಾಕಿ
          - listitem [ref=f27e71]:
            - generic [aria-hidden] [ref=f27e72]: "5"
            - generic [ref=f27e75]: ಕುಶಲಕರ್ಮಿಗಳ ಒಪ್ಪಿಗೆ
            - generic [ref=f27e76]: ಬಾಕಿ
          - listitem [ref=f27e77]:
            - generic [aria-hidden] [ref=f27e78]: "6"
            - generic [ref=f27e81]: ಒಬ್ಬ ಕುಶಲಕರ್ಮಿ ಹಿಂದೆ ಸರಿಯುತ್ತಾರೆ
            - generic [ref=f27e82]: ಬಾಕಿ
          - listitem [ref=f27e83]:
            - generic [aria-hidden] [ref=f27e84]: "7"
            - generic [ref=f27e87]: ಆರ್ಡರ್ ಮರುಯೋಜನೆ
            - generic [ref=f27e88]: ಬಾಕಿ
          - listitem [ref=f27e89]:
            - generic [aria-hidden] [ref=f27e90]: "8"
            - generic [ref=f27e93]: ಫೋಟೋ ಗುಣಮಟ್ಟ ಪರಿಶೀಲನೆ
            - generic [ref=f27e94]: ಬಾಕಿ
          - listitem [ref=f27e95]:
            - generic [aria-hidden] [ref=f27e96]: "9"
            - generic [ref=f27e99]: ಸ್ಯಾಂಡ್‌ಬಾಕ್ಸ್ ಪಾವತಿ
            - generic [ref=f27e100]: ಬಾಕಿ
          - listitem [ref=f27e101]:
            - generic [aria-hidden] [ref=f27e102]: "10"
            - generic [ref=f27e105]: ಕರಕುಶಲ ಪಾಸ್‌ಪೋರ್ಟ್
            - generic [ref=f27e106]: ಬಾಕಿ
      - region "ಫಲಿತಾಂಶಗಳು" [ref=f27e107]:
        - heading "ಫಲಿತಾಂಶಗಳು" [level=2] [ref=f27e108]
        - generic [ref=f27e109]:
          - heading "ಇನ್ನೂ ಯಾವ ಹಂತವೂ ನಡೆದಿಲ್ಲ" [level=2] [ref=f27e115]
          - paragraph [ref=f27e116]: ಹಂತ ನಡೆಸಿ ಒಂದೊಂದೇ ಹಂತ ತೋರಿಸುತ್ತದೆ. ಎಲ್ಲವನ್ನೂ ನಡೆಸಿ ಉಳಿದವನ್ನು ಕ್ರಮವಾಗಿ ನಡೆಸಿ, ಮೊದಲ ವೈಫಲ್ಯದಲ್ಲಿ ನಿಲ್ಲುತ್ತದೆ.
  - contentinfo [ref=f27e117]:
    - generic [ref=f27e119]:
      - generic [ref=f27e120]:
        - paragraph [ref=f27e121]: SANGAMA
        - paragraph [ref=f27e122]: One order. Many hands. Every quote is checked against capacity makers signed for.
      - generic [ref=f27e123]:
        - paragraph [ref=f27e124]: Product
        - list [ref=f27e125]:
          - listitem [ref=f27e126]:
            - link "How it works" [ref=f27e127] [cursor=pointer]:
              - /url: /#how
          - listitem [ref=f27e128]:
            - link "Run the demo" [ref=f27e129] [cursor=pointer]:
              - /url: /demo
          - listitem [ref=f27e130]:
            - link "Sign in" [ref=f27e131] [cursor=pointer]:
              - /url: /signin
      - generic [ref=f27e132]:
        - paragraph [ref=f27e133]: Privacy
        - list [ref=f27e134]:
          - listitem [ref=f27e135]: Makers' prices stay private.
          - listitem [ref=f27e136]: Consent recorded under the DPDP Act, 2023.
          - listitem [ref=f27e137]: Data requests go to the cluster admin.
      - generic [ref=f27e138]:
        - paragraph [ref=f27e139]: Language
        - radiogroup "Language / ಭಾಷೆ" [ref=f27e141]:
          - radio "EN" [ref=f27e142]
          - radio "ಕನ್ನಡ" [checked] [active] [ref=f27e143]
        - paragraph [ref=f27e144]: "Pilot: Channapatna. Payments run in sandbox mode."
```

# Test source

```ts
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
  98  |     await page.goto(route);
  99  |     await page.evaluate(() => localStorage.clear());
  100 |     await page.goto(route); // always the same two-load sequence, so the language (stored in localStorage) is identical for every control
  101 |     await page.waitForLoadState("load");
  102 |     if (route === "/") await page.locator(".maplibregl-marker").first().waitFor({ timeout: 6000 }).catch(() => {});
  103 |     await page.waitForTimeout(900);
  104 |   };
  105 |   await open();
  106 |   await scope(page);
  107 |   const ctls = await describe(page);
  108 |   const origin = new URL(page.url()).origin;
  109 |   for (const c of ctls) {
  110 |     if (SKIP_NAME.test(c.name)) { rep.skipped.push(`${c.name} (destructive/session)`); continue; }
  111 |     await page.evaluate(() => localStorage.clear()).catch(() => {});
  112 |     await open();
  113 |     await scope(page); // fresh page per control: earlier clicks (language, filters, dialogs) must not shift the others
  114 |     let el = await locate(page, c.key);
  115 |     if (!el) { rep.skipped.push(`${c.name} (gone after earlier click)`); continue; }
  116 |     const info = await el.evaluate((e) => ({
  117 |       marker: !!e.closest(".maplibregl-marker"),
  118 |       skipLink: e.classList.contains("skip-link"),
  119 |       self: e.tagName === "A" && new URL((e as HTMLAnchorElement).href, location.href).href === location.href,
  120 |     }));
  121 |     if (info.self) { rep.skipped.push(`${c.name} (link to the current page)`); continue; }
  122 |     const href = await el.getAttribute("href");
  123 |     if (href && (/^(https?:)?\/\//.test(href) && !href.startsWith(origin) || /^(tel|mailto):/.test(href))) { rep.skipped.push(`${c.name} (external ${href})`); continue; }
  124 |     if ((await el.getAttribute("aria-disabled")) === "true" || (await el.isDisabled().catch(() => false))) { rep.skipped.push(`${c.name} (disabled with reason)`); continue; }
  125 |     await el.scrollIntoViewIfNeeded().catch(() => {});
  126 |     const before = await snapshot(page);
  127 |     const reqBefore = w.requests;
  128 |     let downloaded = false;
  129 |     const onDl = () => (downloaded = true);
  130 |     page.once("download", onDl);
  131 |     const tag = await el.evaluate((e) => e.tagName.toLowerCase());
  132 |     try {
  133 |       if (tag === "select") {
  134 |         const vals = await el.evaluate((e) => Array.from((e as HTMLSelectElement).options).map((o) => o.value));
  135 |         const cur = await el.inputValue();
  136 |         const other = vals.find((v) => v !== cur);
  137 |         if (!other) { rep.skipped.push(`${c.name} (select with one option)`); continue; }
  138 |         await el.selectOption(other, { timeout: 3000 });
  139 |       } else if (info.skipLink) {
  140 |         await el.focus();
  141 |         await page.keyboard.press("Enter");
  142 |       } else {
  143 |         // Visually hidden native inputs (sr-only radios behind a label card) are clicked through their label.
  144 |         const hiddenInput = tag === "input" && (await el.evaluate((n) => (n as HTMLElement).getBoundingClientRect().width <= 2));
  145 |         if (hiddenInput) await el.evaluate((n) => ((n.closest("label") ?? n) as HTMLElement).click());
  146 |         else await el.click({ timeout: 3000 });
  147 |       }
  148 |     } catch (e) {
  149 |       const html = await el.evaluate((n) => n.outerHTML.slice(0, 200)).catch(() => "?");
  150 |       rep.dead.push(`${c.name}: click failed: ${(e as Error).message.split(String.fromCharCode(10)).slice(0, 8).join(" / ")} HTML: ${html}`);
  151 |       await page.keyboard.press("Escape").catch(() => {});
  152 |       continue;
  153 |     }
  154 |     rep.clicked++;
  155 |     let changed = false;
  156 |     for (let i = 0; i < 12 && !changed; i++) {
  157 |       await page.waitForTimeout(150);
  158 |       const after = await snapshot(page).catch(() => null);
  159 |       if (!after) { changed = true; break; }
  160 |       changed = after.url !== before.url || after.dialogs !== before.dialogs || after.html !== before.html || (info.skipLink && after.focus !== before.focus) || w.requests > reqBefore || downloaded;
  161 |     }
  162 |     page.off("download", onDl);
  163 |     if (!changed) rep.dead.push(`${c.name} [${c.key.split("|").slice(0, 2).join("|")}]`);
  164 |     // Return to a clean state for the next control.
  165 |     await page.keyboard.press("Escape").catch(() => {});
  166 |     if (tag === "select") await open();
  167 |   }
  168 |   void role;
  169 | }
  170 | 
  171 | function assertReport(report: Report[]) {
  172 |   const dead = report.flatMap((r) => r.dead.map((d) => `${r.route}: DEAD CONTROL ${d}`));
  173 |   test.info().annotations.push({ type: "controls", description: report.map((r) => `${r.route} clicked=${r.clicked} skipped=${r.skipped.length} dead=${r.dead.length}`).join(" | ") });
  174 |   console.log("SMOKE " + test.info().title + "\n" + report.map((r) => `  ${r.route}: clicked ${r.clicked}, skipped ${r.skipped.length} [${r.skipped.join("; ")}], dead ${r.dead.length}`).join("\n"));
> 175 |   expect(dead, dead.join("\n")).toEqual([]);
      |                                 ^ Error: /demo: DEAD CONTROL Steps: click failed: locator.click: Timeout 3000ms exceeded. / Call log: /   - waiting for locator('button, a[href], [role="button"], [role="tab"], [role="radio"], [role="switch"], [role="checkbox"], [role="menuitem"], summary, select, input[type="checkbox"], input[type="radio"]').nth(7) /     - locator resolved to <button type="button" aria-expanded="false" aria-controls="demo-steps-list" class="flex min-h-11 w-full items-center justify-between gap-2 text-left lg:pointer-events-none lg:min-h-0">…</button> /   - attempting click action /     2 × waiting for element to be visible, enabled and stable /       - element is visible, enabled and stable /       - scrolling into view if needed HTML: <button type="button" aria-expanded="false" aria-controls="demo-steps-list" class="flex min-h-11 w-full items-center justify-between gap-2 text-left lg:pointer-events-none lg:min-h-0"><span>Steps</spa
  176 | }
  177 | 
  178 | async function suite(page: Page, w: Watch, routes: string[], role: Role | null) {
  179 |   test.setTimeout(420_000);
  180 |   const report: Report[] = [];
  181 |   for (const r of routes) await exerciseRoute(page, w, r, role, report);
  182 |   assertReport(report);
  183 | }
  184 | 
  185 | test("landing (public)", async ({ page, watch }) => {
  186 |   const w = watch(page, "landing");
  187 |   await suite(page, w, ["/"], null);
  188 | });
  189 | 
  190 | test("signin (public)", async ({ page, watch }) => {
  191 |   const w = watch(page, "signin");
  192 |   await suite(page, w, ["/signin"], null);
  193 | });
  194 | 
  195 | test("signin form: send code, wrong code is handled", async ({ page, watch }) => {
  196 |   const w = watch(page, "signin-otp");
  197 |   w.permit(401, /\/v1\/auth\/token$/);
  198 |   w.permit(400, /\/v1\/auth\/token$/);
  199 |   await page.goto("/signin");
  200 |   await page.getByLabel(/phone|email|login/i).first().fill("buyer@demo.sangama.example");
  201 |   await page.getByRole("button", { name: /send code/i }).click();
  202 |   await expect(page.getByLabel(/code/i).first()).toBeVisible();
  203 |   await page.getByLabel(/^code|one-time|code/i).last().fill("000000");
  204 |   await page.getByRole("button", { name: /verify|sign in/i }).first().click();
  205 |   await expect(page.getByRole("alert")).toContainText("did not match");
  206 | });
  207 | 
  208 | test("buyer", async ({ page, watch }) => {
  209 |   const w = watch(page, "buyer");
  210 |   await signInUi(page, "buyer");
  211 |   await suite(page, w, ["/buyer", "/buyer/new", `/buyer/orders/${openId}`, `/buyer/orders/${settledId}`], "buyer");
  212 | });
  213 | 
  214 | test("maker", async ({ page, watch }) => {
  215 |   const w = watch(page, "maker");
  216 |   await page.setViewportSize({ width: 360, height: 740 });
  217 |   await signInUi(page, "maker");
  218 |   await suite(page, w, ["/maker", "/maker/earnings"], "maker");
  219 | });
  220 | 
  221 | test("coordinator", async ({ page, watch }) => {
  222 |   const w = watch(page, "coordinator");
  223 |   await signInUi(page, "coordinator");
  224 |   await suite(page, w, ["/coordinator", `/coordinator/orders/${openId}`, `/coordinator/orders/${settledId}`], "coordinator");
  225 | });
  226 | 
  227 | test("admin", async ({ page, watch }) => {
  228 |   const w = watch(page, "admin");
  229 |   await signInUi(page, "admin");
  230 |   await suite(page, w, ["/admin", "/admin/crafts", "/admin/fees", "/admin/privacy", "/admin/audit"], "admin");
  231 | });
  232 | 
  233 | test("passport (public)", async ({ page, watch }) => {
  234 |   const w = watch(page, "passport");
  235 |   await suite(page, w, [`/passport/${passportId}`], null);
  236 | });
  237 | 
  238 | test("passport missing shows the 404 page without unhandled errors", async ({ page, watch }) => {
  239 |   watch(page, "passport-404");
  240 |   await page.goto("/passport/doesnotexist");
  241 |   await expect(page.getByRole("heading", { level: 2, name: "This passport does not exist or was withdrawn." })).toBeVisible();
  242 | });
  243 | 
  244 | test("not found route", async ({ page, watch }) => {
  245 |   const w = watch(page, "notfound");
  246 |   await suite(page, w, ["/definitely-not-a-page"], null);
  247 | });
  248 | 
  249 | test("demo", async ({ page, watch }) => {
  250 |   const w = watch(page, "demo");
  251 |   await suite(page, w, ["/demo"], null);
  252 | });
  253 | 
  254 | test("role guards: signed out and wrong role are redirected", async ({ page, watch }) => {
  255 |   watch(page, "guards");
  256 |   await page.goto("/buyer");
  257 |   await expect(page).toHaveURL(/\/signin\?next=%2Fbuyer/);
  258 |   await signInUi(page, "buyer");
  259 |   for (const p of ["/admin", "/coordinator", "/maker"]) {
  260 |     await page.goto(p);
  261 |     await expect(page).toHaveURL(/\/buyer$/);
  262 |   }
  263 | });
  264 | 
  265 | test("API role guards answer 401/403 (not handled by UI, checked directly)", async ({ request }) => {
  266 |   const r = await api(request, "buyer", `/v1/orders/${openId}/makers/maker1/approve`, { method: "POST", data: {}, key: key() });
  267 |   expect([401, 403]).toContain(r.status);
  268 |   const r2 = await api(request, "maker", "/v1/dev/demo/reset", { method: "POST", key: key() });
  269 |   expect([401, 403]).toContain(r2.status);
  270 | });
  271 | 
```