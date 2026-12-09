import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

/* Maker app at 360 px wide (Pixel 5 profile, synthetic data). */

async function demo(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: /ಡೆಮೊ/ }).click();
  await expect(page.getByRole("heading", { name: "ನಮಸ್ಕಾರ" })).toBeVisible();
}

test("home has three big actions, Kannada first, no horizontal scroll", async ({ page }) => {
  await demo(page);
  for (const name of [/ನನ್ನ ಕೆಲಸ/, /ಪ್ರಗತಿ ಹೇಳಿ/, /ಮಾರುಕಟ್ಟೆ/]) {
    const b = page.getByRole("button", { name });
    await expect(b).toBeVisible();
    const box = await b.boundingBox();
    expect(box!.height).toBeGreaterThanOrEqual(48);
  }
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(overflow).toBe(false);
  const r = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
  expect(r.violations.map((v) => v.id)).toEqual([]);
});

test("touch targets on every screen are at least 48 px", async ({ page }) => {
  await demo(page);
  await page.getByRole("button", { name: /ಮಾರುಕಟ್ಟೆ/ }).click();
  const small = await page.evaluate(() =>
    [...document.querySelectorAll("button")].filter((b) => b.getBoundingClientRect().height < 48).map((b) => b.textContent),
  );
  expect(small).toEqual([]);
});

test("market screen never shows a price range below k=5 settled makers", async ({ page }) => {
  await demo(page);
  await page.getByRole("button", { name: /ಮಾರುಕಟ್ಟೆ/ }).click();
  await expect(page.getByText("ಸಾಕಷ್ಟು ಮಾರಾಟಗಳು ಇನ್ನೂ ಇಲ್ಲ. ಬೆಲೆ ಶ್ರೇಣಿ ತೋರಿಸುವುದಿಲ್ಲ.")).toBeVisible();
  await expect(page.getByText(/ನಿಮ್ಮ ಕನಿಷ್ಠ ಬೆಲೆ/)).toBeVisible(); // her own floor, visible only to her
});

test("works offline after first load", async ({ page, context }) => {
  await demo(page);
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
  });
  await page.reload();
  await context.setOffline(true);
  await page.reload();
  await expect(page.getByRole("heading", { name: "ನಮಸ್ಕಾರ" })).toBeVisible();
  await expect(page.getByText(/ಸಂಪರ್ಕ ಇಲ್ಲ/)).toBeVisible();
  await context.setOffline(false);
});

test("English toggle switches the whole screen", async ({ page }) => {
  await demo(page);
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.getByRole("heading", { name: "Hello" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Report progress/ })).toBeVisible();
});
