import { B, BASE, api, close, reset, step } from "./r3lib.mjs";
export { B, BASE, api, close, reset, step };
export async function open(role, actor, route, width = 1440, extra = {}) {
  const b = await B();
  const ctx = await b.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce", ...extra });
  await ctx.addInitScript(
    ([r, a]) => sessionStorage.setItem("sangama.session", JSON.stringify({ kind: "dev", role: r, actorId: a })),
    [role, actor],
  );
  const p = await ctx.newPage();
  p.errs = [];
  p.net = [];
  p.on(
    "console",
    (m) =>
      (m.type() === "error" || m.type() === "warning") &&
      !/GL Driver|GPU stall/.test(m.text()) &&
      p.errs.push(m.type() + ": " + m.text().slice(0, 200)),
  );
  p.on("pageerror", (e) => p.errs.push("pageerror " + e.message));
  p.on(
    "response",
    (r) => r.request().method() !== "GET" && p.net.push(r.status() + " " + r.request().method() + " " + r.url().replace(BASE, "")),
  );
  await p.goto(BASE + route);
  await p.waitForTimeout(2000);
  p.ctx = ctx;
  return p;
}
export const board = async (id) => (await api("GET", `/v1/board/${id}`, "coordinator", "coord1")).body;
