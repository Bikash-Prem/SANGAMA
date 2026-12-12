import { open, board, close } from "./r3lib2.mjs";
const id = "ord_f5aa83bb9061";
const btns = (p) =>
  p.evaluate(() =>
    [...document.querySelectorAll("button")].map((e) => (e.getAttribute("aria-label") || e.textContent).trim().slice(0, 30)).join("|"),
  );
// maker3 approve (switch UI to English)
let p = await open("maker", "maker3", "/maker");
console.log("m3 btns", await btns(p));
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/m3.png" });
await p.ctx.close();
// offline: maker4
p = await open("maker", "maker4", "/maker");
console.log("m4 btns", await btns(p));
await p.ctx.setOffline(true);
await p.waitForTimeout(500);
const approve = p.locator("button:has(svg.lucide-check)").last();
await approve.click();
await p.waitForTimeout(1500);
console.log("offline net", p.net, "errs", p.errs);
console.log((await p.locator("body").innerText()).slice(0, 600).replace(/\n+/g, " | "));
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/m4-offline.png" });
console.log("board (offline, before)", JSON.stringify((await board(id)).lines.map((l) => [l.maker_id, l.approved])));
await p.ctx.setOffline(false);
await p.waitForTimeout(4000);
console.log("online net", p.net, "errs", p.errs);
console.log("board (after)", JSON.stringify((await board(id)).lines.map((l) => [l.maker_id, l.approved])));
console.log((await p.locator("body").innerText()).slice(0, 500).replace(/\n+/g, " | "));
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/m4-online.png" });
await p.ctx.close();
await close();
