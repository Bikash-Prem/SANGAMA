import { api, expect, resetApi, signInUi, test } from "./helpers";

const STEPS = [
  "request_300",
  "fifth_maker_signs",
  "quote",
  "buyer_accept",
  "maker_approvals",
  "withdrawal",
  "replan",
  "quality",
  "settle",
  "passport",
];

test("demo full story: UI + backend state, buyer / coordinator / maker UIs", async ({ browser, request, watch }) => {
  await resetApi(request);
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const demo = await ctx.newPage();
  watch(demo, "demo");
  await demo.goto("/demo");
  const list = demo.locator("#demo-steps-list li");
  const card = (n: number) => demo.locator(`article:has(#demo-step-${n})`);
  const board = async (id: string) => (await api(request, "coordinator", `/v1/board/${id}`)).body;
  const runStep = async (n: number) => {
    const key = STEPS[n - 1];
    const respP = demo.waitForResponse((r) => r.url().includes(`/v1/dev/demo/step/${key}`) && r.request().method() === "POST");
    await demo.getByRole("button", { name: "Run step", exact: true }).click();
    expect((await respP).status(), `step ${key} HTTP`).toBe(200);
    await expect(list.nth(n - 1)).toContainText("Done");
    await expect(card(n)).toBeVisible();
    for (let i = 0; i < 10; i++) if (i >= n) await expect(list.nth(i)).toContainText("Pending");
  };

  // Reset through the UI.
  const resetP = demo.waitForResponse((r) => r.url().includes("/v1/dev/demo/reset"));
  await demo.getByRole("button", { name: "Reset", exact: true }).click();
  expect((await resetP).status()).toBe(200);
  await expect(demo.getByText("Seeded 4 makers with 4 signed mandates.")).toBeVisible();
  await expect(demo.getByText("0 of 10 steps done").first()).toBeVisible();
  expect((await api(request, "coordinator", "/v1/board")).body.items).toEqual([]);

  // 1. request_300: guard refuses 240/300, verbatim.
  await runStep(1);
  await expect(card(1)).toContainText("only 240 of 300");
  await expect(card(1)).toContainText("split delivery");
  await expect(demo.getByText("Approved quote")).toHaveCount(0);
  const orderId = (await card(1).locator("footer .font-mono").innerText()).trim();
  expect(orderId).toMatch(/^ord_/);
  let b = await board(orderId);
  expect(b.state).toBe("SOURCING");
  expect(b.firm_qty).toBe(240);
  expect(b.gap_qty).toBe(60);
  expect(b.qty).toBe(300);
  expect(b.buyer_accepted).toBe(false);

  // 2. fifth maker signs.
  await runStep(2);
  await expect(card(2)).toContainText("Phone call");
  await expect(demo.getByText("Approved quote")).toHaveCount(0);
  b = await board(orderId);
  expect(b.state).toBe("SOURCING");
  const caps = (await api(request, "coordinator", "/v1/board/summary")).body;
  expect(JSON.stringify(caps)).toBeTruthy();

  // 3. quote: only now "Approved quote" appears.
  await runStep(3);
  await expect(card(3).getByText("Approved quote")).toBeVisible();
  await expect(demo.getByText("Approved quote")).toHaveCount(1);
  b = await board(orderId);
  expect(b.state).toBe("QUOTED");
  expect(b.lines.length).toBe(5);
  expect(b.price_paise).toBeGreaterThan(0);
  await expect(card(3)).toContainText("5");
  const fifth = b.lines.map((l: any) => l.maker_id);
  expect(fifth).toContain("maker5");

  // 4. buyer accepts.
  await runStep(4);
  b = await board(orderId);
  expect(b.buyer_accepted).toBe(true);
  expect(b.lines.every((l: any) => l.approved === false)).toBe(true);
  await expect(card(4)).toContainText("5 makers now approve their lines");

  // Buyer UI: tracker for the same order, stepper present.
  const buyer = await ctx.newPage();
  watch(buyer, "buyer");
  await signInUi(buyer, "buyer");
  await buyer.goto(`/buyer/orders/${orderId}`);
  await expect(buyer.getByRole("heading", { level: 1 }).first()).toBeVisible();
  const stepper = buyer.locator('xpath=//h2[normalize-space()="Order progress"]/following-sibling::ol');
  await expect(stepper).toBeVisible();
  await expect(stepper).toContainText("Mandates");
  await expect(stepper).toContainText("Production");
  await expect(stepper).toContainText("Quality");
  await expect(stepper).toContainText("Dispatch");
  await expect(stepper).toContainText("Firm 300 of 300 pieces signed by makers");
  await expect(stepper.locator('[aria-current="step"]')).toContainText("Mandates");
  await expect(buyer.getByText("Quote accepted").first()).toBeVisible();

  // Coordinator UI: kanban + drawer for the order.
  const coord = await ctx.newPage();
  watch(coord, "coord");
  await signInUi(coord, "coordinator");
  await expect(coord.getByRole("heading", { name: "Order board" })).toBeVisible();
  const kcard = coord.locator(`#card-${orderId}`);
  await expect(kcard).toBeVisible();
  await kcard.click();
  await expect(coord).toHaveURL(new RegExp(`/coordinator/orders/${orderId}`));
  const drawer = coord.getByRole("dialog");
  await expect(drawer).toBeVisible();
  await expect(drawer).toContainText(orderId.slice(4, 12).toUpperCase());
  await expect(drawer).toContainText("Lacquered rattle");
  await coord.keyboard.press("Escape");
  await expect(drawer).toBeHidden();

  // 5. makers approve through the demo step.
  await runStep(5);
  b = await board(orderId);
  expect(b.state).toBe("APPROVED");
  expect(b.lines.every((l: any) => l.approved)).toBe(true);
  expect(b.lines.length).toBe(5);
  await expect(card(5)).toContainText("5 makers approved");
  await expect(card(5)).toContainText("By phone (IVR)");

  // 6. withdrawal -> RE_PLANNING.
  await runStep(6);
  b = await board(orderId);
  expect(b.state).toBe("RE_PLANNING");
  expect(b.withdrawn.length).toBe(1);
  await expect(card(6)).toContainText(b.withdrawn[0].maker_id);
  await buyer.reload();
  await expect(buyer.getByText(/Re-planning/i).first()).toBeVisible();

  // 7. replan.
  await runStep(7);
  b = await board(orderId);
  expect(b.state).toBe("IN_PRODUCTION");
  expect(b.lines.length).toBe(5);

  // 8. quality.
  await runStep(8);
  b = await board(orderId);
  expect(b.state).toBe("QUALITY_CHECK");
  expect(Object.values(b.qc).every((v) => v === "PASS")).toBe(true);
  await expect(card(8)).toContainText("5");

  // 9. settle.
  await runStep(9);
  b = await board(orderId);
  expect(b.state).toBe("SETTLED");
  await expect(card(9)).toContainText("5");
  await expect(card(9)).toContainText("Sandbox payments");
  await buyer.reload();
  await expect(buyer.getByText("Delivered and settled").first()).toBeVisible();
  await coord.goto("/coordinator");
  await expect(coord.getByRole("heading", { name: "Order board" })).toBeVisible();

  // 10. passport.
  await runStep(10);
  const pp = (await api(request, "buyer", `/v1/orders/${orderId}/passport`)).body;
  expect(pp.passport_id ?? pp.id, JSON.stringify(pp)).toBeTruthy();
  const pid = pp.passport_id ?? pp.id;
  await expect(demo.getByText("10 of 10 steps done").first()).toBeVisible();
  await expect(demo.getByRole("button", { name: /^Run step/ })).toHaveAttribute("aria-disabled", "true");
  const link = card(10).getByRole("link", { name: /Open craft passport/ });
  await link.click();
  await expect(demo).toHaveURL(new RegExp(`/passport/${pid}$`));
  await expect(demo.getByText("Made by 5 makers").first()).toBeVisible();
  await expect(demo.getByText(/Ledger.recorded|Photo.checked/i).first()).toBeVisible();

  await ctx.close();
});

test("maker approves a pending line on /maker (state built by demo API up to buyer_accept)", async ({ browser, request, watch }) => {
  await resetApi(request);
  const key = () => `qa-${Math.random().toString(36).slice(2)}`;
  let orderId = "";
  for (const s of STEPS.slice(0, 4)) {
    const r = await api(request, "coordinator", `/v1/dev/demo/step/${s}`, { method: "POST", key: key() });
    expect(r.status, JSON.stringify(r.body)).toBe(200);
    orderId = r.body.order_id ?? orderId;
  }
  let b = (await api(request, "coordinator", `/v1/board/${orderId}`)).body;
  expect(b.state).toBe("QUOTED");
  expect(b.buyer_accepted).toBe(true);
  expect(b.lines.some((l: any) => l.maker_id === "maker1" && !l.approved)).toBe(true);

  const ctx = await browser.newContext({ viewport: { width: 360, height: 740 } });
  const maker = await ctx.newPage();
  watch(maker, "maker");
  await signInUi(maker, "maker");
  await expect(maker.getByText("Will you make this?")).toBeVisible();
  const apr = maker.waitForResponse((r) => /\/makers\/maker1\/approve$/.test(r.url()));
  await maker.getByRole("button", { name: /^Yes/ }).click();
  expect((await apr).status()).toBe(200);
  await expect(maker.getByText("You said yes.")).toBeVisible();
  b = (await api(request, "coordinator", `/v1/board/${orderId}`)).body;
  expect(b.lines.find((l: any) => l.maker_id === "maker1").approved).toBe(true);
  expect(b.lines.filter((l: any) => l.approved).length).toBe(1);
  expect(b.state).toBe("QUOTED");
  await maker.reload();
  await expect(maker.getByText("Will you make this?")).toHaveCount(0);

  // The remaining makers approve by API; the order becomes APPROVED and the buyer tracker says so.
  for (const l of b.lines.filter((l: any) => !l.approved)) {
    const r = await api(request, "maker", `/v1/orders/${orderId}/makers/${l.maker_id}/approve`, {
      method: "POST",
      data: {},
      key: key(),
      actor: l.maker_id,
    });
    expect(r.status, `${l.maker_id}: ${JSON.stringify(r.body)}`).toBe(200);
  }
  b = (await api(request, "coordinator", `/v1/board/${orderId}`)).body;
  expect(b.state).toBe("APPROVED");
  const buyer = await ctx.newPage();
  watch(buyer, "buyer");
  await signInUi(buyer, "buyer");
  await buyer.goto(`/buyer/orders/${orderId}`);
  await expect(buyer.getByText("Makers approved their share. Production starts next.").first()).toBeVisible();
  await ctx.close();
});
