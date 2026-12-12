#!/usr/bin/env node
/**
 * Phone-sized check of the Android build (dist from `vite build --mode mobile`) in Chromium,
 * with the Capacitor bridge faked so the app takes its native code paths.
 * Writes screenshots/mobile/<name>.png and fails on console errors or failed API calls.
 *
 *   node scripts/mobile-check.mjs [base=http://localhost:4175]
 */
import { chromium } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const base = process.argv[2] ?? "http://localhost:4175";
const out = (n) => path.join(root, "screenshots", "mobile", `${n}.png`);
const IGNORE = /GL Driver Message|GPU stall|Native shell setup incomplete/;

const browser = await chromium.launch();
const problems = [];
const results = [];

async function visit(name, route, session) {
  const ctx = await browser.newContext({ viewport: { width: 412, height: 915 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ctx.addInitScript((s) => {
    window.Capacitor = { isNativePlatform: () => true, getPlatform: () => "android" };
    if (s) localStorage.setItem("sangama.session", JSON.stringify(s));
  }, session ?? null);
  const page = await ctx.newPage();
  page.on("console", (m) => {
    if (m.type() === "error" && !IGNORE.test(m.text())) problems.push(`${name}: console: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`${name}: pageerror: ${e.message}`));
  page.on("response", (r) => {
    if (r.url().includes("/v1/") && r.status() >= 500) problems.push(`${name}: ${r.status()} ${r.url()}`);
  });
  page.on("requestfailed", (r) => {
    if (r.url().includes("/v1/") && !/stream|ws\//.test(r.url())) problems.push(`${name}: failed ${r.url()} ${r.failure()?.errorText}`);
  });
  await page.goto(base + route, { waitUntil: "load" });
  await page
    .locator("h1")
    .first()
    .waitFor({ timeout: 15000 })
    .catch(() => problems.push(`${name}: no h1`));
  await page.waitForTimeout(1500);
  const info = await page.evaluate(() => ({
    path: location.pathname,
    native: document.documentElement.classList.contains("cap-native"),
    h1: document.querySelector("h1")?.textContent?.trim(),
  }));
  await page.screenshot({ path: out(name) });
  results.push({ name, ...info });
  await ctx.close();
}

await visit("start-signed-out", "/", null);
await visit("maker", "/", { kind: "dev", role: "maker", actorId: "maker1" });
await visit("maker-earnings", "/maker/earnings", { kind: "dev", role: "maker", actorId: "maker1" });
await visit("buyer", "/", { kind: "dev", role: "buyer", actorId: "buyer1" });
await visit("buyer-new", "/buyer/new", { kind: "dev", role: "buyer", actorId: "buyer1" });
await visit("coordinator", "/", { kind: "dev", role: "coordinator", actorId: "coord1" });
await visit("admin", "/", { kind: "dev", role: "admin", actorId: "admin1" });
await browser.close();

console.table(results);
if (problems.length) {
  console.log("PROBLEMS:\n" + problems.join("\n"));
  process.exit(1);
}
console.log("OK: no console errors, page errors or failed API calls");
