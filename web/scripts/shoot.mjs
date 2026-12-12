// Screenshot one route at 360, 768 and 1440 px against the running preview (default http://127.0.0.1:4175).
// Usage: node scripts/shoot.mjs <path> <screen> <round> [role] [--wait=<css selector>] [--full]
// Writes ../screenshots/<screen>/round<N>-<width>.png and prints console errors (exit 1 if any).
import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const [rawRoute, screen, round, role, ...flags] = process.argv.slice(2);
// Git Bash rewrites "/x" into "C:/Program Files/Git/x"; undo that.
const route = rawRoute && "/" + rawRoute.replace(/^[A-Za-z]:[\\/].*?[\\/]Git[\\/]/, "").replace(/^\//, "");
if (!rawRoute || !screen || !round) {
  console.error("usage: node scripts/shoot.mjs <path> <screen> <round> [role] [--wait=sel] [--full]");
  process.exit(2);
}
const base = process.env.WEB_BASE ?? "http://127.0.0.1:5175";
const waitSel = flags.find((f) => f.startsWith("--wait="))?.slice(7);
const full = flags.includes("--full");
const actors = { buyer: "buyer1", maker: "maker1", coordinator: "coord1", admin: "admin1" };
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const outDir = path.join(root, "screenshots", screen);
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch();
const errors = [];
for (const width of [360, 768, 1440]) {
  const ctx = await browser.newContext({
    viewport: { width, height: width === 360 ? 780 : width === 768 ? 1024 : 900 },
    reducedMotion: "reduce",
  });
  if (role && role !== "-") {
    await ctx.addInitScript(
      ([r, a]) => {
        sessionStorage.setItem("sangama.session", JSON.stringify({ kind: "dev", role: r, actorId: a }));
      },
      [role, actors[role] ?? role],
    );
  }
  const page = await ctx.newPage();
  page.on(
    "console",
    (m) =>
      (m.type() === "error" || m.type() === "warning") &&
      !/GL Driver Message|GPU stall/.test(m.text()) &&
      errors.push(`[${width}] ${m.type()}: ${m.text()}`),
  );
  page.on("pageerror", (e) => errors.push(`[${width}] pageerror: ${e.message}`));
  await page.goto(base + route, { waitUntil: "load" });
  if (waitSel) await page.waitForSelector(waitSel, { timeout: 15000 });
  if (!waitSel) await page.waitForSelector("h1", { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(1200);
  const file = path.join(outDir, `round${round}-${width}.png`);
  await page.screenshot({ path: file, fullPage: full });
  console.log("wrote", path.relative(root, file));
  await ctx.close();
}
await browser.close();
if (errors.length) {
  console.log("CONSOLE ERRORS/WARNINGS:\n" + errors.join("\n"));
  process.exit(1);
}
