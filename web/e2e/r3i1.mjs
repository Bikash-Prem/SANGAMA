import { B, BASE, api, close } from "./r3lib.mjs";
import fs from "node:fs";
const b = await B();
const ev = [];
async function open(role, actor, route, width = 1440) {
  const ctx = await b.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  await ctx.addInitScript(
    ([r, a]) => sessionStorage.setItem("sangama.session", JSON.stringify({ kind: "dev", role: r, actorId: a })),
    [role, actor],
  );
  const p = await ctx.newPage();
  p.errs = [];
  p.net = [];
  p.on(
    "console",
    (m) => (m.type() === "error" || m.type() === "warning") && !/GL Driver|GPU stall/.test(m.text()) && p.errs.push(m.text().slice(0, 200)),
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
const dlg = (p) => p.locator("[role=dialog]");
const id1 = "ord_f3610060cbf3";
// refusal
let p = await open("coordinator", "coord1", "/coordinator/orders/" + id1);
await dlg(p).locator("input").first().fill("1");
await dlg(p)
  .getByRole("button", { name: /ask the guard/i })
  .click();
await p.waitForTimeout(2000);
console.log("REFUSE net", p.net, "errs", p.errs);
console.log((await dlg(p).innerText()).slice(0, 500));
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/quote-refuse.png" }).catch(() => {});
await p.ctx.close();
// second order for approval
const o2 = (await api("POST", "/v1/orders", "buyer", "buyer1", { design_class: "channapatna-rattle-v1", qty: 120, deadline: "2027-02-15" }))
  .body;
console.log("o2", JSON.stringify(o2).slice(0, 200));
const id2 = o2.order_id;
p = await open("coordinator", "coord1", "/coordinator/orders/" + id2);
await dlg(p).locator("input").first().fill("250");
await dlg(p)
  .getByRole("button", { name: /ask the guard/i })
  .click();
await p.waitForTimeout(2000);
console.log("APPROVE net", p.net, "errs", p.errs);
console.log((await dlg(p).innerText()).slice(0, 700));
await p.ctx.close();
await close();
