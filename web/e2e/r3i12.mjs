import { open, board, api, close } from "./r3lib2.mjs";
const o3 = "ord_7f03867f7ba9";
for (const m of ["maker4", "maker3", "maker2", "maker1"])
  console.log(m, (await api("POST", `/v1/orders/${o3}/makers/${m}/approve`, "maker", m)).status);
console.log((await board(o3)).state);
let p = await open("coordinator", "coord1", "/coordinator");
console.log(
  await p.evaluate(() =>
    [...document.querySelectorAll("[draggable=true],[role=button][aria-roledescription],[data-rbd-draggable-id],[aria-roledescription]")]
      .map((e) => e.tagName + " " + e.getAttribute("aria-roledescription") + " " + e.textContent.trim().slice(0, 40))
      .join("\n"),
  ),
);
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/board.png", fullPage: true });
await p.ctx.close();
await close();
