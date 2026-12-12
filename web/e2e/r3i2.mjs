import { B, BASE, close } from "./r3lib.mjs";
const b = await B();
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" });
await ctx.addInitScript(
  ([r, a]) => sessionStorage.setItem("sangama.session", JSON.stringify({ kind: "dev", role: r, actorId: a })),
  ["coordinator", "coord1"],
);
const p = await ctx.newPage();
p.on("request", (r) => r.method() === "POST" && console.log("POST", r.url(), r.postData()));
p.on("response", async (r) => r.request().method() === "POST" && console.log("RES", r.status(), (await r.text()).slice(0, 400)));
await p.goto(BASE + "/coordinator/orders/ord_f5aa83bb9061");
await p.waitForTimeout(2000);
for (const v of ["400", "300"]) {
  await p.locator("[role=dialog] input").first().fill(v);
  await p.getByRole("button", { name: /ask the guard/i }).click();
  await p.waitForTimeout(1800);
  console.log(v, (await p.locator("[role=dialog]").innerText()).slice(0, 200).replace(/\n+/g, " | "));
}
await ctx.close();
await close();
