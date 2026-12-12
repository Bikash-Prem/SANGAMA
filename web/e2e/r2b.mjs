import { shoot, close } from "./r2lib.mjs";
const next = (p) => p.getByRole("button", { name: /^next/i }).click();
const pick = (p) => p.locator("label:has(input[name=design])").first().click();
const fill = async (p) => {
  await p.locator("main input").nth(0).fill("120");
  await p.locator("main input").nth(1).fill("15 Feb 2027");
};
await shoot("buyer-wizard-step1", "/buyer/new", "buyer", {
  state: "product, first selected",
  wait: "label:has(input[name=design])",
  full: true,
  pre: pick,
});
await shoot("buyer-wizard-step2", "/buyer/new", "buyer", {
  state: "qty/date filled",
  wait: "label:has(input[name=design])",
  full: true,
  pre: async (p) => {
    await pick(p);
    await next(p);
    await p.waitForTimeout(400);
    await fill(p);
  },
});
await shoot("buyer-wizard-step2-error", "/buyer/new", "buyer", {
  state: "qty 0, empty date, Next clicked",
  wait: "label:has(input[name=design])",
  full: true,
  pre: async (p) => {
    await pick(p);
    await next(p);
    await p.waitForTimeout(400);
    await p.locator("main input").nth(0).fill("0");
    await next(p);
    await p.waitForTimeout(500);
  },
});
await shoot("buyer-wizard-step3", "/buyer/new", "buyer", {
  state: "specs",
  wait: "label:has(input[name=design])",
  full: true,
  pre: async (p) => {
    await pick(p);
    await next(p);
    await p.waitForTimeout(400);
    await fill(p);
    await next(p);
    await p.waitForTimeout(500);
  },
});
await shoot("buyer-wizard-step4", "/buyer/new", "buyer", {
  state: "review (not sent)",
  wait: "label:has(input[name=design])",
  full: true,
  pre: async (p) => {
    await pick(p);
    await next(p);
    await p.waitForTimeout(400);
    await fill(p);
    await next(p);
    await p.waitForTimeout(500);
    await next(p);
    await p.waitForTimeout(500);
  },
});
await close();
