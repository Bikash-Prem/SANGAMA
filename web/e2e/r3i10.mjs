import { open, board, close } from "./r3lib2.mjs";
const id = "ord_f5aa83bb9061";
let p = await open("coordinator", "coord1", "/coordinator/orders/" + id);
for (const i of [1, 2]) {
  await p
    .locator("[role=dialog]")
    .getByRole("button", { name: /^pass$/i })
    .nth(i)
    .click();
  await p.waitForTimeout(1500);
}
console.log("qc net", p.net, "errs", p.errs);
await p.getByRole("button", { name: /settle and dispatch/i }).click();
await p.waitForTimeout(2500);
console.log("settle net", p.net, "errs", p.errs, (await board(id)).state);
console.log((await p.locator("[role=dialog]").innerText()).slice(0, 300).replace(/\n+/g, " | "));
await p.ctx.close();
await close();
