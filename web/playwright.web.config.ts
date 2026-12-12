import { defineConfig, devices } from "@playwright/test";

// Acceptance suite for apps/web against the real API. Expects the API on :8002 and vite on :5177 (started by the QA run).
export default defineConfig({
  testDir: "e2e/web",
  timeout: 120_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"], ["json", { outputFile: process.env.QA_JSON ?? "../qa/results/report.json" }]],
  outputDir: "../qa/results/artifacts",
  use: {
    ...devices["Desktop Chrome"],
    baseURL: "http://127.0.0.1:5177",
    viewport: { width: 1440, height: 900 },
    trace: "off",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium" }],
});
