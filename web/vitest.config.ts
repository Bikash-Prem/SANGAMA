import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Windows: a lower-case drive letter in the cwd ("d:\") makes Node load two copies of
// vitest and every suite fails with "reading 'config'". Normalise to "D:\".
const root = fileURLToPath(new URL(".", import.meta.url)).replace(/^[a-z]:/, (m) => m.toUpperCase());

export default defineConfig({
  root,
  plugins: [react()],
  test: {
    environment: "jsdom",
    include: ["packages/**/*.test.{ts,tsx}", "apps/**/*.test.{ts,tsx}"],
    setupFiles: ["./vitest.setup.ts"],
  },
});
