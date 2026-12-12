import { shoot, close } from "./r2lib.mjs";
await shoot("demo-done", "/demo", "-", {
  state: "after Reset then Run all",
  full: true,
  pre: async (p) => {
    await p.getByRole("button", { name: /^reset/i }).click();
    await p.waitForTimeout(1500);
    await p.getByRole("button", { name: /run all/i }).click();
    await p.waitForSelector("a[href*='/passport/']", { timeout: 90000 });
    await p.waitForTimeout(1000);
  },
});
await close();
