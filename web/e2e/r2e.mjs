import { B, BASE, api, close } from "./r2lib.mjs";
import fs from "node:fs";
const actors = { buyer: "buyer1", maker: "maker1", coordinator: "coord1", admin: "admin1" };
const orders = (await api("GET", "/v1/orders", "buyer", "buyer1")).body.items;
const sid = orders.find((o) => o.state === "SETTLED").order_id;
const pid = fs.readFileSync("D:/SANGAMA/web/e2e/pid.txt", "utf8").trim();
const routes = [
  ["/", "-"],
  ["/signin", "-"],
  ["/buyer", "buyer"],
  ["/buyer/new", "buyer"],
  [`/buyer/orders/${sid}`, "buyer"],
  ["/maker", "maker"],
  ["/maker/earnings", "maker"],
  ["/coordinator", "coordinator"],
  [`/coordinator/orders/${sid}`, "coordinator"],
  ["/admin", "admin"],
  ["/admin/privacy", "admin"],
  ["/admin/audit", "admin"],
  [`/passport/${pid}`, "-"],
];
const b = await B();
const out = [];
const lum = (c) => {
  const [r, g, bl] = c.map((v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * bl;
};
const parse = (s) => (s.match(/[\d.]+/g) || []).slice(0, 4).map(Number);
const cr = (a, bb) => {
  const x = lum(a),
    y = lum(bb);
  return ((Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)).toFixed(2);
};
async function open(route, role, width = 1440) {
  const ctx = await b.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  if (role !== "-")
    await ctx.addInitScript(
      ([r, a]) => sessionStorage.setItem("sangama.session", JSON.stringify({ kind: "dev", role: r, actorId: a })),
      [role, actors[role]],
    );
  const page = await ctx.newPage();
  await page.goto(BASE + route, { waitUntil: "load" });
  await page.waitForSelector("h1", { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(1500);
  return { ctx, page };
}
for (const [route, role] of routes) {
  const rec = { route, role, buttons: [], contrast: [], focus: null, dead: [] };
  let { ctx, page } = await open(route, role);
  rec.focus = await page.evaluate(() => {
    const m = document.querySelector("#main");
    if (!m) return "no #main";
    m.focus();
    const s = getComputedStyle(m);
    return `outline:${s.outlineStyle} ${s.outlineWidth} shadow:${s.boxShadow.slice(0, 40)}`;
  });
  rec.contrast = await page.evaluate(() =>
    [...document.querySelectorAll("button,a")]
      .filter((e) => e.offsetParent && /bg-brand|bg-danger|bg-accent/.test(e.className) && !/hover:bg/.test(""))
      .map((e) => {
        const s = getComputedStyle(e);
        return { text: (e.textContent || e.getAttribute("aria-label") || "").trim().slice(0, 30), color: s.color, bg: s.backgroundColor };
      })
      .filter((x) => x.bg !== "rgba(0, 0, 0, 0)"),
  );
  rec.contrast = rec.contrast.map((x) => ({ ...x, ratio: cr(parse(x.color), parse(x.bg)) }));
  const count = await page.evaluate(
    () =>
      [...document.querySelectorAll("button, a[href], [role=tab], [role=switch]")].filter(
        (e) => e.offsetParent && !e.disabled && e.getAttribute("aria-disabled") !== "true",
      ).length,
  );
  await ctx.close();
  for (let i = 0; i < count; i++) {
    ({ ctx, page } = await open(route, role));
    const reqs = [];
    page.on("request", (r) =>
      ["fetch", "xhr"].includes(r.resourceType()) && r.method() !== "GET" ? reqs.push(r.url()) : reqs.push(r.url()),
    );
    const info = await page.evaluate((i) => {
      const e = [...document.querySelectorAll("button, a[href], [role=tab], [role=switch]")].filter(
        (e) => e.offsetParent && !e.disabled && e.getAttribute("aria-disabled") !== "true",
      )[i];
      window.__mut = 0;
      new MutationObserver(() => window.__mut++).observe(document.body, {
        subtree: true,
        childList: true,
        attributes: true,
        characterData: true,
      });
      window.__url = location.href;
      e.setAttribute("data-qa-click", "1");
      return {
        label: (e.getAttribute("aria-label") || e.textContent || "").trim().slice(0, 40),
        tag: e.tagName,
        href: e.getAttribute("href"),
      };
    }, i);
    const before = reqs.length,
      url0 = page.url();
    const pop = page.waitForEvent("popup", { timeout: 800 }).catch(() => null);
    const dl = page.waitForEvent("download", { timeout: 800 }).catch(() => null);
    await page
      .locator("[data-qa-click]")
      .click({ timeout: 4000 })
      .catch((e) => (info.clickErr = e.message.slice(0, 80)));
    await page.waitForTimeout(900);
    const mut = await page.evaluate(() => window.__mut).catch(() => 1);
    const extra = (await pop) || (await dl);
    const changed = page.url() !== url0 || mut > 0 || reqs.length > before || extra || /^(tel:|mailto:|#)/.test(info.href || "");
    rec.buttons.push(`${info.tag}:${info.label}${changed ? "" : " [DEAD]"}${info.clickErr ? " [clickErr " + info.clickErr + "]" : ""}`);
    if (!changed) rec.dead.push(info);
    await ctx.close();
  }
  out.push(rec);
  console.log(route, role, "controls", count, "dead", rec.dead.length, "focus", rec.focus);
  rec.contrast.forEach((c) => console.log("   contrast", c.text, c.color, c.bg, c.ratio));
  rec.dead.forEach((d) => console.log("   DEAD", JSON.stringify(d)));
}
fs.writeFileSync("D:/SANGAMA/web/e2e/round2-controls.json", JSON.stringify(out, null, 1));
await b.close();
