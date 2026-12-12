import { open, api, close, reset, step } from "./r3lib2.mjs";
console.log(
  "stats",
  JSON.stringify(
    (await api("GET", "/v1/board", "coordinator", "coord1")).body.stats ?? (await api("GET", "/v1/board", "coordinator", "coord1")).body,
  ).slice(0, 400),
);
for (const s of ["request_300", "fifth_maker_signs", "quote", "buyer_accept"]) await step(s);
const r = (await api("GET", "/v1/board", "coordinator", "coord1")).body;
console.log("QUOTED/accepted stats", JSON.stringify(r.stats), JSON.stringify((r.orders ?? r.items ?? []).map((o) => o.state)));
const p = await open("admin", "admin1", "/admin", 360);
console.log("admin overflow 360", await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]));
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/bug2-admin-360.png" });
await p.ctx.close();
await close();
