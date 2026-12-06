# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: demo.full.spec.ts >> demo full story: UI + backend state, buyer / coordinator / maker UIs
- Location: e2e\web\demo.full.spec.ts:5:1

# Error details

```
Error: page.goto: net::ERR_CONNECTION_REFUSED at http://127.0.0.1:5177/demo
Call log:
  - navigating to "http://127.0.0.1:5177/demo", waiting until "load"

```

# Test source

```ts
  1   | import { api, expect, resetApi, signInUi, test } from "./helpers";
  2   | 
  3   | const STEPS = ["request_300", "fifth_maker_signs", "quote", "buyer_accept", "maker_approvals", "withdrawal", "replan", "quality", "settle", "passport"];
  4   | 
  5   | test("demo full story: UI + backend state, buyer / coordinator / maker UIs", async ({ browser, request, watch }) => {
  6   |   await resetApi(request);
  7   |   const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  8   |   const demo = await ctx.newPage();
  9   |   const wDemo = watch(demo, "demo");
> 10  |   await demo.goto("/demo");
      |              ^ Error: page.goto: net::ERR_CONNECTION_REFUSED at http://127.0.0.1:5177/demo
  11  |   const list = demo.locator("#demo-steps-list li");
  12  |   const card = (n: number) => demo.locator(`article:has(#demo-step-${n})`);
  13  |   const board = async (id: string) => (await api(request, "coordinator", `/v1/board/${id}`)).body;
  14  |   const runStep = async (n: number) => {
  15  |     const key = STEPS[n - 1];
  16  |     const respP = demo.waitForResponse((r) => r.url().includes(`/v1/dev/demo/step/${key}`) && r.request().method() === "POST");
  17  |     await demo.getByRole("button", { name: "Run step", exact: true }).click();
  18  |     expect((await respP).status(), `step ${key} HTTP`).toBe(200);
  19  |     await expect(list.nth(n - 1)).toContainText("Done");
  20  |     await expect(card(n)).toBeVisible();
  21  |     for (let i = 0; i < 10; i++) if (i >= n) await expect(list.nth(i)).toContainText("Pending");
  22  |   };
  23  | 
  24  |   // Reset through the UI.
  25  |   const resetP = demo.waitForResponse((r) => r.url().includes("/v1/dev/demo/reset"));
  26  |   await demo.getByRole("button", { name: "Reset", exact: true }).click();
  27  |   expect((await resetP).status()).toBe(200);
  28  |   await expect(demo.getByText("Seeded 4 makers with 4 signed mandates.")).toBeVisible();
  29  |   await expect(demo.getByText("0 of 10 steps done").first()).toBeVisible();
  30  |   expect((await api(request, "coordinator", "/v1/board")).body.items).toEqual([]);
  31  | 
  32  |   // 1. request_300: guard refuses 240/300, verbatim.
  33  |   await runStep(1);
  34  |   await expect(card(1)).toContainText("only 240 of 300");
  35  |   await expect(card(1)).toContainText("split delivery");
  36  |   await expect(demo.getByText("Approved quote")).toHaveCount(0);
  37  |   const orderId = (await card(1).locator("footer .font-mono").innerText()).trim();
  38  |   expect(orderId).toMatch(/^ord_/);
  39  |   let b = await board(orderId);
  40  |   expect(b.state).toBe("SOURCING");
  41  |   expect(b.firm_qty).toBe(240);
  42  |   expect(b.gap_qty).toBe(60);
  43  |   expect(b.qty).toBe(300);
  44  |   expect(b.buyer_accepted).toBe(false);
  45  | 
  46  |   // 2. fifth maker signs.
  47  |   await runStep(2);
  48  |   await expect(card(2)).toContainText("Phone call");
  49  |   await expect(demo.getByText("Approved quote")).toHaveCount(0);
  50  |   b = await board(orderId);
  51  |   expect(b.state).toBe("SOURCING");
  52  |   const caps = (await api(request, "coordinator", "/v1/board/summary")).body;
  53  |   expect(JSON.stringify(caps)).toBeTruthy();
  54  | 
  55  |   // 3. quote: only now "Approved quote" appears.
  56  |   await runStep(3);
  57  |   await expect(card(3).getByText("Approved quote")).toBeVisible();
  58  |   await expect(demo.getByText("Approved quote")).toHaveCount(1);
  59  |   b = await board(orderId);
  60  |   expect(b.state).toBe("QUOTED");
  61  |   expect(b.lines.length).toBe(5);
  62  |   expect(b.price_paise).toBeGreaterThan(0);
  63  |   await expect(card(3)).toContainText("5");
  64  |   const fifth = b.lines.map((l: any) => l.maker_id);
  65  |   expect(fifth).toContain("maker5");
  66  | 
  67  |   // 4. buyer accepts.
  68  |   await runStep(4);
  69  |   b = await board(orderId);
  70  |   expect(b.buyer_accepted).toBe(true);
  71  |   expect(b.lines.every((l: any) => l.approved === false)).toBe(true);
  72  |   await expect(card(4)).toContainText("5 makers now approve their lines");
  73  | 
  74  |   // Buyer UI: tracker for the same order, stepper present.
  75  |   const buyer = await ctx.newPage();
  76  |   watch(buyer, "buyer");
  77  |   await signInUi(buyer, "buyer");
  78  |   await buyer.goto(`/buyer/orders/${orderId}`);
  79  |   await expect(buyer.getByRole("heading", { level: 1 }).first()).toBeVisible();
  80  |   const stepper = buyer.locator('xpath=//h2[normalize-space()="Order progress"]/following-sibling::ol');
  81  |   await expect(stepper).toBeVisible();
  82  |   await expect(stepper).toContainText("Mandates");
  83  |   await expect(stepper).toContainText("Production");
  84  |   await expect(stepper).toContainText("Quality");
  85  |   await expect(stepper).toContainText("Dispatch");
  86  |   await expect(stepper).toContainText("Firm 300 of 300 pieces signed by makers");
  87  |   await expect(stepper.locator('[aria-current="step"]')).toContainText("Mandates");
  88  |   await expect(buyer.getByText("Quote accepted").first()).toBeVisible();
  89  | 
  90  |   // Coordinator UI: kanban + drawer for the order.
  91  |   const coord = await ctx.newPage();
  92  |   watch(coord, "coord");
  93  |   await signInUi(coord, "coordinator");
  94  |   await expect(coord.getByRole("heading", { name: "Order board" })).toBeVisible();
  95  |   const kcard = coord.locator(`#card-${orderId}`);
  96  |   await expect(kcard).toBeVisible();
  97  |   await kcard.click();
  98  |   await expect(coord).toHaveURL(new RegExp(`/coordinator/orders/${orderId}`));
  99  |   const drawer = coord.getByRole("dialog");
  100 |   await expect(drawer).toBeVisible();
  101 |   await expect(drawer).toContainText(orderId.slice(4, 12).toUpperCase());
  102 |   await expect(drawer).toContainText("Lacquered rattle");
  103 |   await coord.keyboard.press("Escape");
  104 |   await expect(drawer).toBeHidden();
  105 | 
  106 |   // 5. makers approve through the demo step.
  107 |   await runStep(5);
  108 |   b = await board(orderId);
  109 |   expect(b.state).toBe("APPROVED");
  110 |   expect(b.lines.every((l: any) => l.approved)).toBe(true);
```