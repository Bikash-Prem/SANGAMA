// Round-2 capture helpers (QA). Node script helpers, not a Playwright spec.
import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
export const API = "http://127.0.0.1:8000";
export const BASE = "http://127.0.0.1:5175";
export const ROOT = "D:/SANGAMA";
const actors = { buyer: "buyer1", maker: "maker1", coordinator: "coord1", admin: "admin1" };
let n = 0;
export async function api(method, p, role = "coordinator", actor, body) {
  const headers = { "X-Role": role, "X-Actor-Id": actor ?? actors[role], "Content-Type": "application/json" };
  if (method !== "GET") headers["Idempotency-Key"] = `qa-r3-${Date.now()}-${n++}`;
  const r = await fetch(API + p, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const t = await r.text();
  let j;
  try {
    j = JSON.parse(t);
  } catch {
    j = t;
  }
  return { status: r.status, body: j };
}
export const step = (name) => api("POST", `/v1/dev/demo/step/${name}`, "coordinator", "coord1");
export const reset = () => api("POST", "/v1/dev/demo/reset", "coordinator", "coord1");
export const log = [];
let browser;
export async function B() {
  return (browser ??= await chromium.launch());
}
export async function close() {
  await browser?.close();
  fs.writeFileSync(`${ROOT}/web/e2e/round3-results.json`, JSON.stringify(log, null, 1));
}
export async function shoot(name, route, role, o = {}) {
  const b = await B();
  const outDir = path.join(ROOT, "screenshots", name);
  fs.mkdirSync(outDir, { recursive: true });
  const rec = { name, route, role: role ?? "-", state: o.state ?? "", files: [], errors: [], overflow: {}, bad: [] };
  for (const width of o.widths ?? [360, 768, 1440]) {
    const ctx = await b.newContext({
      viewport: { width, height: width === 360 ? 780 : width === 768 ? 1024 : 900 },
      reducedMotion: "reduce",
    });
    if (role && role !== "-")
      await ctx.addInitScript(
        ([r, a]) => sessionStorage.setItem("sangama.session", JSON.stringify({ kind: "dev", role: r, actorId: a })),
        [role, actors[role] ?? role],
      );
    const page = await ctx.newPage();
    page.on(
      "console",
      (m) =>
        (m.type() === "error" || m.type() === "warning") &&
        !/GL Driver Message|GPU stall/.test(m.text()) &&
        rec.errors.push(`[${width}] ${m.type()}: ${m.text().slice(0, 300)}`),
    );
    page.on("pageerror", (e) => rec.errors.push(`[${width}] pageerror: ${e.message}`));
    page.on(
      "response",
      (r) => r.status() >= 400 && rec.bad.push(`[${width}] ${r.status()} ${r.request().method()} ${r.url().replace(BASE, "")}`),
    );
    await page.goto(BASE + route, { waitUntil: "load" });
    if (o.wait) await page.waitForSelector(o.wait, { timeout: 15000 }).catch((e) => rec.errors.push(`[${width}] wait ${o.wait} failed`));
    else await page.waitForSelector("h1", { timeout: 15000 }).catch(() => {});
    await page.waitForTimeout(1200);
    if (o.pre) await o.pre(page, width);
    await page.waitForTimeout(600);
    rec.overflow[width] = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    const file = path.join(outDir, `${o.file ?? "round3"}-${width}.png`.replace(/^round3-/, "round3-"));
    await page.screenshot({ path: file, fullPage: !!o.full });
    rec.files.push(file.replace(ROOT + "/", ""));
    if (o.after) rec.extra = await o.after(page, width);
    await ctx.close();
  }
  log.push(rec);
  console.log(
    name,
    "files",
    rec.files.length,
    "errors",
    rec.errors.length,
    "bad",
    rec.bad.length,
    "overflow",
    JSON.stringify(rec.overflow),
  );
  rec.errors.forEach((e) => console.log("  ", e));
  rec.bad.forEach((e) => console.log("  ", e));
  return rec;
}
