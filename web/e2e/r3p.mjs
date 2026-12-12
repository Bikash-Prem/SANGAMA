import { B, BASE, reset, step, api, close } from "./r3lib.mjs";
await reset();
const b = await B();
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" });
await ctx.addInitScript(
  ([r, a]) => sessionStorage.setItem("sangama.session", JSON.stringify({ kind: "dev", role: r, actorId: a })),
  ["buyer", "buyer1"],
);
const p = await ctx.newPage();
p.on("request", (r) => r.method() !== "GET" && console.log("REQ", r.method(), r.url()));
p.on("response", (r) => r.request().method() !== "GET" && console.log("RES", r.status(), r.url()));
await p.goto(BASE + "/buyer/new");
await p.waitForSelector("label:has(input[name=design])");
await p.locator("label:has(input[name=design])").first().click();
const next = () => p.getByRole("button", { name: /^next/i }).click();
await next();
await p.waitForTimeout(300);
await p.locator("main input").nth(0).fill("120");
await p.locator("main input").nth(1).fill("15 Feb 2027");
await next();
await p.waitForTimeout(300);
await next();
await p.waitForTimeout(300);
await p.getByRole("button", { name: /send request/i }).click();
await p.waitForTimeout(2500);
console.log("URL", p.url());
console.log((await p.locator("main").innerText()).slice(0, 400));
const l = (await api("GET", "/v1/orders", "buyer", "buyer1")).body;
console.log(JSON.stringify((l.items ?? l).map((o) => [o.order_id, o.state, o.qty])));
await ctx.close();
await close();
