import type { Page } from "@playwright/test";
import { api, expect, resetApi, signInUi, test, type Role, type Watch } from "./helpers";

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

let settledId = "";
let openId = "";
let passportId = "";

test.beforeAll(async ({ request }) => {
  await resetApi(request);
  for (const s of STEPS) {
    const r = await api(request, "coordinator", `/v1/dev/demo/step/${s}`, { method: "POST", key: key() });
    expect(r.status, `${s}: ${JSON.stringify(r.body)}`).toBe(200);
    settledId = r.body.order_id ?? settledId;
    if (s === "passport") passportId = r.body.result.passport_id;
  }
  const o = await api(request, "buyer", "/v1/orders", {
    method: "POST",
    key: key(),
    data: { design_class: "channapatna-rattle-v1", qty: 20, deadline: "2027-03-01", sourcing_days: 7 },
  });
  expect(o.status, JSON.stringify(o.body)).toBe(201 === o.status ? 201 : 200);
  openId = o.body.order_id;
});

/** Never clicked: ends the session, deletes data, or leaves the app. */
const SKIP_NAME = /sign out|erase|delete|remove maker|withdraw passport|ಹೊರಗೆ ಹೋಗಿ|ಅಳಿಸ/i;

type Ctl = { key: string; kind: "click" | "select"; name: string };

const BASE_SELECTOR =
  'button, a[href], [role="button"], [role="tab"], [role="radio"], [role="switch"], [role="checkbox"], [role="menuitem"], summary, select, input[type="checkbox"], input[type="radio"]';

let SELECTOR = BASE_SELECTOR;
async function scope(page: Page) {
  const modal = await page.locator('[role="dialog"]').count();
  SELECTOR = modal
    ? BASE_SELECTOR.split(", ")
        .map((x) => `[role="dialog"] ${x}`)
        .join(", ")
    : BASE_SELECTOR;
}

async function describe(page: Page): Promise<Ctl[]> {
  return page.evaluate((sel) => {
    const seen: Record<string, number> = {};
    const out: { key: string; kind: "click" | "select"; name: string; skip?: string }[] = [];
    const vis = (e: Element) => {
      const r = (e as HTMLElement).getBoundingClientRect();
      const cs = getComputedStyle(e);
      return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none";
    };
    for (const e of Array.from(document.querySelectorAll(sel))) {
      if (!vis(e)) continue;
      const tag = e.tagName.toLowerCase();
      const name = (
        (e.getAttribute("aria-label") || (e as HTMLElement).innerText || e.getAttribute("title") || e.getAttribute("href") || e.id || "") +
        ""
      )
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, 60);
      const href = e.getAttribute("href") || "";
      const base = `${tag}|${e.getAttribute("role") || ""}|${name}|${href}`;
      seen[base] = (seen[base] ?? 0) + 1;
      const key = `${base}#${seen[base]}`;
      out.push({ key, kind: tag === "select" ? "select" : "click", name });
    }
    return out;
  }, SELECTOR);
}

async function locate(page: Page, key: string) {
  const idx = await page.evaluate(
    ({ sel, key }) => {
      const seen: Record<string, number> = {};
      const els = Array.from(document.querySelectorAll(sel));
      for (let i = 0; i < els.length; i++) {
        const e = els[i];
        const r = (e as HTMLElement).getBoundingClientRect();
        const cs = getComputedStyle(e);
        if (!(r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none")) continue;
        const tag = e.tagName.toLowerCase();
        const name = (
          (e.getAttribute("aria-label") ||
            (e as HTMLElement).innerText ||
            e.getAttribute("title") ||
            e.getAttribute("href") ||
            e.id ||
            "") + ""
        )
          .replace(/\s+/g, " ")
          .trim()
          .slice(0, 60);
        const base = `${tag}|${e.getAttribute("role") || ""}|${name}|${e.getAttribute("href") || ""}`;
        seen[base] = (seen[base] ?? 0) + 1;
        if (`${base}#${seen[base]}` === key) return i;
      }
      return -1;
    },
    { sel: SELECTOR, key },
  );
  return idx < 0 ? null : page.locator(SELECTOR).nth(idx);
}

const snapshot = (page: Page) =>
  page.evaluate(() => ({
    url: location.href,
    dom: document.documentElement.outerHTML.length + ":" + (document.body.innerText || "").length,
    html: document.body.innerHTML,
    focus: document.activeElement ? document.activeElement.tagName + (document.activeElement as HTMLElement).id : "",
    dialogs: document.querySelectorAll('[role="dialog"],[role="alertdialog"]').length,
  }));

export type Report = { route: string; clicked: number; skipped: string[]; dead: string[] };

async function exerciseRoute(page: Page, w: Watch, route: string, role: Role | null, report: Report[]) {
  const rep: Report = { route, clicked: 0, skipped: [], dead: [] };
  report.push(rep);
  const open = async () => {
    await page.goto(route);
    await page.evaluate(() => localStorage.clear());
    await page.goto(route); // always the same two-load sequence, so the language (stored in localStorage) is identical for every control
    await page.waitForLoadState("load");
    if (route === "/")
      await page
        .locator(".maplibregl-marker")
        .first()
        .waitFor({ timeout: 6000 })
        .catch(() => {});
    await page.waitForTimeout(900);
  };
  await open();
  await scope(page);
  const ctls = await describe(page);
  const origin = new URL(page.url()).origin;
  for (const c of ctls) {
    if (SKIP_NAME.test(c.name)) {
      rep.skipped.push(`${c.name} (destructive/session)`);
      continue;
    }
    await page.evaluate(() => localStorage.clear()).catch(() => {});
    await open();
    await scope(page); // fresh page per control: earlier clicks (language, filters, dialogs) must not shift the others
    const el = await locate(page, c.key);
    if (!el) {
      rep.skipped.push(`${c.name} (gone after earlier click)`);
      continue;
    }
    const info = await el.evaluate((e) => ({
      marker: !!e.closest(".maplibregl-marker"),
      skipLink: e.classList.contains("skip-link"),
      self: e.tagName === "A" && new URL((e as HTMLAnchorElement).href, location.href).href === location.href,
    }));
    if (info.self) {
      rep.skipped.push(`${c.name} (link to the current page)`);
      continue;
    }
    const href = await el.getAttribute("href");
    if (href && ((/^(https?:)?\/\//.test(href) && !href.startsWith(origin)) || /^(tel|mailto):/.test(href))) {
      rep.skipped.push(`${c.name} (external ${href})`);
      continue;
    }
    if ((await el.getAttribute("aria-disabled")) === "true" || (await el.isDisabled().catch(() => false))) {
      rep.skipped.push(`${c.name} (disabled with reason)`);
      continue;
    }
    await el.scrollIntoViewIfNeeded().catch(() => {});
    const before = await snapshot(page);
    const reqBefore = w.requests;
    let downloaded = false;
    const onDl = () => (downloaded = true);
    page.once("download", onDl);
    const tag = await el.evaluate((e) => e.tagName.toLowerCase());
    try {
      if (tag === "select") {
        const vals = await el.evaluate((e) => Array.from((e as HTMLSelectElement).options).map((o) => o.value));
        const cur = await el.inputValue();
        const other = vals.find((v) => v !== cur);
        if (!other) {
          rep.skipped.push(`${c.name} (select with one option)`);
          continue;
        }
        await el.selectOption(other, { timeout: 3000 });
      } else if (info.skipLink) {
        await el.focus();
        await page.keyboard.press("Enter");
      } else {
        // Visually hidden native inputs (sr-only radios behind a label card) are clicked through their label.
        const hiddenInput = tag === "input" && (await el.evaluate((n) => (n as HTMLElement).getBoundingClientRect().width <= 2));
        if (hiddenInput) await el.evaluate((n) => ((n.closest("label") ?? n) as HTMLElement).click());
        else await el.click({ timeout: 3000 });
      }
    } catch (e) {
      const html = await el.evaluate((n) => n.outerHTML.slice(0, 200)).catch(() => "?");
      rep.dead.push(
        `${c.name}: click failed: ${(e as Error).message.split(String.fromCharCode(10)).slice(0, 8).join(" / ")} HTML: ${html}`,
      );
      await page.keyboard.press("Escape").catch(() => {});
      continue;
    }
    rep.clicked++;
    let changed = false;
    for (let i = 0; i < 12 && !changed; i++) {
      await page.waitForTimeout(150);
      const after = await snapshot(page).catch(() => null);
      if (!after) {
        changed = true;
        break;
      }
      changed =
        after.url !== before.url ||
        after.dialogs !== before.dialogs ||
        after.html !== before.html ||
        (info.skipLink && after.focus !== before.focus) ||
        w.requests > reqBefore ||
        downloaded;
    }
    page.off("download", onDl);
    if (!changed) rep.dead.push(`${c.name} [${c.key.split("|").slice(0, 2).join("|")}]`);
    // Return to a clean state for the next control.
    await page.keyboard.press("Escape").catch(() => {});
    if (tag === "select") await open();
  }
  void role;
}

function assertReport(report: Report[]) {
  const dead = report.flatMap((r) => r.dead.map((d) => `${r.route}: DEAD CONTROL ${d}`));
  test.info().annotations.push({
    type: "controls",
    description: report.map((r) => `${r.route} clicked=${r.clicked} skipped=${r.skipped.length} dead=${r.dead.length}`).join(" | "),
  });
  console.log(
    "SMOKE " +
      test.info().title +
      "\n" +
      report
        .map((r) => `  ${r.route}: clicked ${r.clicked}, skipped ${r.skipped.length} [${r.skipped.join("; ")}], dead ${r.dead.length}`)
        .join("\n"),
  );
  expect(dead, dead.join("\n")).toEqual([]);
}

async function suite(page: Page, w: Watch, routes: string[], role: Role | null, budgetMs = 420_000) {
  test.setTimeout(budgetMs);
  const report: Report[] = [];
  for (const r of routes) await exerciseRoute(page, w, r, role, report);
  assertReport(report);
}

test("landing (public)", async ({ page, watch }) => {
  const w = watch(page, "landing");
  await suite(page, w, ["/about"], null);
});

test("shop home (public)", async ({ page, watch }) => {
  const w = watch(page, "shop");
  // the store home has many product links and buttons; each is exercised with two page loads
  await suite(page, w, ["/"], null, 1_200_000);
});

test("signin (public)", async ({ page, watch }) => {
  const w = watch(page, "signin");
  await suite(page, w, ["/signin"], null);
});

test("signin form: send code, wrong code is handled", async ({ page, watch }) => {
  const w = watch(page, "signin-otp");
  w.permit(401, /\/v1\/auth\/token$/);
  w.permit(400, /\/v1\/auth\/token$/);
  await page.goto("/signin");
  await page
    .getByLabel(/phone|email|login/i)
    .first()
    .fill("buyer@demo.sangama.example");
  await page.getByRole("button", { name: /send code/i }).click();
  await expect(page.getByLabel(/code/i).first()).toBeVisible();
  await page
    .getByLabel(/^code|one-time|code/i)
    .last()
    .fill("000000");
  await page
    .getByRole("button", { name: /verify|sign in/i })
    .first()
    .click();
  await expect(page.getByRole("alert")).toContainText("did not match");
});

test("buyer", async ({ page, watch }) => {
  const w = watch(page, "buyer");
  await signInUi(page, "buyer");
  await suite(page, w, ["/buyer", "/buyer/new", `/buyer/orders/${openId}`, `/buyer/orders/${settledId}`], "buyer");
});

test("maker", async ({ page, watch }) => {
  const w = watch(page, "maker");
  await page.setViewportSize({ width: 360, height: 740 });
  await signInUi(page, "maker");
  await suite(page, w, ["/maker", "/maker/earnings"], "maker");
});

test("coordinator", async ({ page, watch }) => {
  const w = watch(page, "coordinator");
  await signInUi(page, "coordinator");
  await suite(page, w, ["/coordinator", `/coordinator/orders/${openId}`, `/coordinator/orders/${settledId}`], "coordinator");
});

test("admin", async ({ page, watch }) => {
  const w = watch(page, "admin");
  await signInUi(page, "admin");
  await suite(page, w, ["/admin", "/admin/crafts", "/admin/fees", "/admin/privacy", "/admin/audit"], "admin");
});

test("passport (public)", async ({ page, watch }) => {
  const w = watch(page, "passport");
  await suite(page, w, [`/passport/${passportId}`], null);
});

test("passport missing shows the 404 page without unhandled errors", async ({ page, watch }) => {
  watch(page, "passport-404");
  await page.goto("/passport/doesnotexist");
  await expect(page.getByRole("heading", { level: 2, name: "This passport does not exist or was withdrawn." })).toBeVisible();
});

test("not found route", async ({ page, watch }) => {
  const w = watch(page, "notfound");
  await suite(page, w, ["/definitely-not-a-page"], null);
});

test("demo", async ({ page, watch }) => {
  const w = watch(page, "demo");
  await suite(page, w, ["/demo"], null);
});

test("role guards: signed out and wrong role are redirected", async ({ page, watch }) => {
  watch(page, "guards");
  await page.goto("/buyer");
  await expect(page).toHaveURL(/\/signin\?next=%2Fbuyer/);
  await signInUi(page, "buyer");
  for (const p of ["/admin", "/coordinator", "/maker"]) {
    await page.goto(p);
    await expect(page).toHaveURL(/:\d+\/$/); // a buyer's home is the shop
  }
});

test("API role guards answer 401/403 (not handled by UI, checked directly)", async ({ request }) => {
  const r = await api(request, "buyer", `/v1/orders/${openId}/makers/maker1/approve`, { method: "POST", data: {}, key: key() });
  expect([401, 403]).toContain(r.status);
  const r2 = await api(request, "maker", "/v1/dev/demo/reset", { method: "POST", key: key() });
  expect([401, 403]).toContain(r2.status);
});
