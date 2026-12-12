import { open, board, api, close } from "./r3lib2.mjs";
const o3 = (await api("POST", "/v1/orders", "buyer", "buyer1", { design_class: "channapatna-rattle-v1", qty: 60, deadline: "2027-02-15" }))
  .body.order_id;
console.log("o3", o3);
let p = await open("coordinator", "coord1", "/coordinator/orders/" + o3);
await p.locator("[role=dialog] input").first().fill("15000");
await p.getByRole("button", { name: /ask the guard/i }).click();
await p.waitForTimeout(2000);
console.log("quote net", p.net, "errs", p.errs);
console.log((await p.locator("[role=dialog]").innerText()).slice(0, 200).replace(/\n+/g, " | "));
await p.ctx.close();
let b = await board(o3);
console.log(b.state, JSON.stringify(b.lines.map((l) => [l.maker_id, l.qty])));
if (b.state === "QUOTED") {
  console.log("accept", (await api("POST", `/v1/orders/${o3}/accept`, "buyer", "buyer1")).status);
  b = await board(o3);
  console.log(b.state, JSON.stringify(b.lines.map((l) => [l.maker_id, l.qty, l.approved])));
}
await close();
