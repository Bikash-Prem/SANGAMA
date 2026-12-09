import { B, BASE } from "./r2lib.mjs";
const b = await B(); const ctx = await b.newContext({viewport:{width:1440,height:900}});
await ctx.addInitScript(() => sessionStorage.setItem("sangama.session", JSON.stringify({kind:"dev",role:"buyer",actorId:"buyer1"})));
const p = await ctx.newPage(); await p.goto(BASE+"/buyer/new"); await p.waitForSelector("h2");
await p.locator("label:has(input[name=design])").first().click(); await p.getByRole("button",{name:/next/i}).click();
await p.waitForTimeout(500);
console.log(await p.locator("main input, main select, main button").evaluateAll(es=>es.map(e=>e.outerHTML.slice(0,200))));
await b.close();
