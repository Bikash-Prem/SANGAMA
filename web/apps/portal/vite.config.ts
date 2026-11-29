import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwind()],
  // One React instance even when the shared package resolves through a different path casing (Windows).
  resolve: { dedupe: ["react", "react-dom", "react-router-dom"] },
  server: { port: 5173, proxy: { "/v1": "http://127.0.0.1:8000", "/p": "http://127.0.0.1:8000" } },
  build: { target: "es2020", sourcemap: true, chunkSizeWarningLimit: 300 },
});
