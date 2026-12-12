import { open, board, api, close, reset } from "./r3lib2.mjs";
await reset();
const o4 = (await api("POST", "/v1/orders", "buyer", "buyer1", { design_class: "channapatna-rattle-v1", qty: 60, deadline: "2027-02-15" }))
  .body.order_id;
console.log("o4", o4);
const q = await api("POST", `/v1/orders/${o4}/quote`, "coordinator", "coord1", { price_paise: 1500000 });
console.log("quote", q.status, q.body.decision);
console.log("accept", (await api("POST", `/v1/orders/${o4}/accept`, "buyer", "buyer1")).status);
let b = await board(o4);
console.log(b.state, JSON.stringify(b.lines.map((l) => [l.maker_id, l.qty, l.approved])));
const m = b.lines[0].maker_id;
let p = await open("maker", m, "/maker");
await p.getByRole("button", { name: "ಇಲ್ಲ" }).first().click();
await p.waitForTimeout(800);
console.log("after Illa click, net", p.net);
console.log(
  await p.evaluate(() =>
    [...document.querySelectorAll("[role=dialog] button, [role=alertdialog] button")].map((e) => e.textContent.trim()).join("|"),
  ),
);
console.log(
  (
    await p
      .locator("[role=dialog],[role=alertdialog]")
      .first()
      .innerText()
      .catch(() => "NO DIALOG")
  ).replace(/\n+/g, " | "),
);
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/decline-confirm.png" });
await p.ctx.close();
await close();
