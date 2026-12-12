import { B, BASE, api, close } from "./r3lib.mjs";
const id = process.argv[2];
const b = await B();
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" });
await ctx.addInitScript(
  ([r, a]) => sessionStorage.setItem("sangama.session", JSON.stringify({ kind: "dev", role: r, actorId: a })),
  [process.argv[3] || "coordinator", process.argv[4] || "coord1"],
);
const p = await ctx.newPage();
await p.goto(BASE + "/" + process.argv[5].replace("ID", id));
await p.waitForTimeout(2500);
console.log(
  await p.evaluate(() =>
    [...document.querySelectorAll("[role=dialog] button, [role=dialog] select, [role=dialog] input, main button")]
      .map((e) => e.tagName + ":" + (e.getAttribute("aria-label") || e.textContent || e.name || "").trim().slice(0, 50))
      .join(" | "),
  ),
);
console.log(
  (
    await p
      .locator("[role=dialog]")
      .innerText()
      .catch(() => "nodlg")
  ).slice(0, 900),
);
await ctx.close();
await close();
