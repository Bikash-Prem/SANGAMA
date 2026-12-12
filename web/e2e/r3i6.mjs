import { open, board, api, close } from "./r3lib2.mjs";
const id = "ord_f5aa83bb9061";
let p = await open("maker", "maker3", "/maker");
await p.getByRole("button", { name: "ಹೌದು" }).click();
await p.waitForTimeout(2000);
console.log("m3 approve net", p.net, "errs", p.errs);
await p.ctx.close();
const r = await api("POST", `/v1/orders/${id}/makers/maker2/approve`, "maker", "maker2");
console.log("m2 api approve", r.status);
let b = await board(id);
console.log(b.state);
// drawer: start production
p = await open("coordinator", "coord1", "/coordinator/orders/" + id);
console.log(
  await p.evaluate(() =>
    [...document.querySelectorAll("[role=dialog] button, [role=dialog] select")]
      .map((e) => e.tagName + ":" + (e.getAttribute("aria-label") || e.textContent).trim().slice(0, 40))
      .join("|"),
  ),
);
console.log((await p.locator("[role=dialog]").innerText()).slice(0, 300).replace(/\n+/g, " | "));
await p.ctx.close();
await close();
