import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
import { defineConfig } from "vite";

// Maker app budget: < 150 KB first load over the wire (checked by scripts/size.mjs in CI).
export default defineConfig({
  plugins: [react(), tailwind()],
  // One React instance even when the shared package resolves through a different path casing (Windows).
  resolve: { dedupe: ["react", "react-dom", "react-router-dom"] },
  server: { port: 5174, proxy: { "/v1": "http://127.0.0.1:8000" } },
  build: { target: "es2019", sourcemap: false, cssCodeSplit: false, modulePreload: { polyfill: false } },
});
