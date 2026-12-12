import { open, board, api, close } from "./r3lib2.mjs";
const id = "ord_f5aa83bb9061";
for (const [m, q] of [
  ["maker4", 24],
  ["maker3", 48],
  ["maker2", 48],
]) {
  const r = await api("POST", `/v1/orders/${id}/makers/${m}/checkin`, "maker", m, { stages: { turning: q, lacquering: q, finishing: q } });
  console.log(m, r.status, JSON.stringify(r.body).slice(0, 120));
}
let p = await open("coordinator", "coord1", "/coordinator/orders/" + id);
await p.getByRole("button", { name: /start quality check/i }).click();
await p.waitForTimeout(2000);
console.log("startqc net", p.net, "errs", p.errs, (await board(id)).state);
console.log((await p.locator("[role=dialog]").innerText()).slice(0, 700).replace(/\n+/g, " | "));
console.log(
  await p.evaluate(() =>
    [...document.querySelectorAll("[role=dialog] button")]
      .map((e) => (e.getAttribute("aria-label") || e.textContent).trim().slice(0, 40))
      .join("|"),
  ),
);
await p.ctx.close();
await close();
