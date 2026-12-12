import { open, api, close } from "./r3lib2.mjs";
let p = await open("admin", "admin1", "/admin");
await p.getByRole("button", { name: /edit/i }).first().click();
await p.waitForTimeout(800);
console.log(
  await p.evaluate(() =>
    [...document.querySelectorAll("[role=dialog] input,[role=dialog] button")]
      .map((e) => e.tagName + ":" + (e.getAttribute("aria-label") || e.value || e.textContent).trim().slice(0, 30))
      .join("|"),
  ),
);
console.log((await p.locator("[role=dialog]").innerText()).replace(/\n+/g, " | ").slice(0, 400));
await p.screenshot({ path: "D:/SANGAMA/screenshots/_i/admin-edit.png" });
await p.ctx.close();
await close();
