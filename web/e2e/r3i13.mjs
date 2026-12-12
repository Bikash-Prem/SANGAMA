import { open, board, close } from "./r3lib2.mjs";
const o3 = "ord_7f03867f7ba9";
let p = await open("coordinator", "coord1", "/coordinator");
const card = p.locator("[aria-roledescription=draggable]", { hasText: /7f03867f/i }).first();
const col = p.locator("section", { has: p.getByRole("heading", { name: /^In production/ }) }).first();
const cb = await card.boundingBox(),
  kb = await col.boundingBox();
console.log(cb, kb);
await p.mouse.move(cb.x + cb.width / 2, cb.y + cb.height / 2);
await p.mouse.down();
for (let i = 1; i <= 12; i++) {
  await p.mouse.move(
    cb.x + cb.width / 2 + ((kb.x + kb.width / 2 - cb.x - cb.width / 2) * i) / 12,
    cb.y + cb.height / 2 + ((kb.y + 120 - cb.y - cb.height / 2) * i) / 12,
  );
  await p.waitForTimeout(40);
}
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/drag-mid.png" });
await p.mouse.up();
await p.waitForTimeout(2500);
console.log("net", p.net, "errs", p.errs, (await board(o3)).state);
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/drag-after.png" });
await p.ctx.close();
await close();
