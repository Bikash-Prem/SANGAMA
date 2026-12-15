import { defineConfig, devices } from "@playwright/test";
import { fileURLToPath } from "node:url";

const py = `"${fileURLToPath(new URL(process.platform === "win32" ? "../.venv/Scripts/python.exe" : "../.venv/bin/python", import.meta.url))}"`;
const server = `"${fileURLToPath(new URL("../scripts/dev_server.py", import.meta.url))}"`;

// End-to-end against the real API on an in-memory, synthetic dev server (no database is created).
export default defineConfig({
  testDir: "e2e",
  timeout: 45_000,
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["html", { open: "never", outputFolder: "playwright-report" }]],
  use: { trace: "retain-on-failure" },
  webServer: [
    {
      command: `${py} ${server} --port 8000 --no-order-demo`,
      url: "http://127.0.0.1:8000/healthz",
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: "npm run preview -w @sangama/portal -- --host 127.0.0.1 --port 4173 --strictPort",
      url: "http://127.0.0.1:4173",
      reuseExistingServer: false,
    },
    {
      command: "npm run preview -w @sangama/maker -- --host 127.0.0.1 --port 4174 --strictPort",
      url: "http://127.0.0.1:4174",
      reuseExistingServer: false,
    },
  ],
  projects: [
    { name: "portal-desktop", testMatch: /portal\..*spec\.ts/, use: { ...devices["Desktop Chrome"], baseURL: "http://127.0.0.1:4173" } },
    {
      name: "maker-360",
      testMatch: /maker\..*spec\.ts/,
      use: { ...devices["Pixel 5"], viewport: { width: 360, height: 740 }, baseURL: "http://127.0.0.1:4174" },
    },
  ],
});
