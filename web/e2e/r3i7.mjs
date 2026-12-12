import { open, board, api, close } from "./r3lib2.mjs";
const id = "ord_f5aa83bb9061";
let p = await open("coordinator", "coord1", "/coordinator/orders/" + id);
await p.getByRole("button", { name: /start production/i }).click();
await p.waitForTimeout(2000);
console.log("startprod net", p.net, "errs", p.errs, (await board(id)).state);
console.log(
  await p.evaluate(() =>
    [...document.querySelectorAll("[role=dialog] button")]
      .map((e) => (e.getAttribute("aria-label") || e.textContent).trim().slice(0, 40))
      .join("|"),
  ),
);
await p.ctx.close();
// maker3 checkin
p = await open("maker", "maker3", "/maker");
const plus = p.locator("button:has(svg.lucide-plus)").first();
await plus.click();
await plus.click();
await p.waitForTimeout(300);
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/m3-checkin.png", fullPage: true });
const save = p.getByRole("button", { name: "ಎಣಿಕೆ ಉಳಿಸಿ" });
await save.click();
await p.waitForTimeout(150);
console.log("immediately after save:", (await p.locator("body").innerText()).slice(0, 300).replace(/\n+/g, " | "));
await p.waitForTimeout(2000);
console.log("checkin net", p.net, "errs", p.errs);
const b = await board(id);
console.log(JSON.stringify(b.stages_done));
await p.ctx.close();
await close();
