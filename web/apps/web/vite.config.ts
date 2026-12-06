import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
import { VitePWA } from "vite-plugin-pwa";
import { defineConfig } from "vite";
import path from "node:path";

const api = process.env.SANGAMA_API ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [
    react(),
    tailwind(),
    VitePWA({
      registerType: "autoUpdate",
      injectRegister: false, // registered from the maker route only (src/pwa/register.ts)
      manifest: {
        name: "SANGAMA for makers",
        short_name: "SANGAMA",
        lang: "kn",
        start_url: "/maker",
        scope: "/",
        display: "standalone",
        background_color: "#FFF4EF",
        theme_color: "#A13E26",
        icons: [{ src: "/favicon.svg", sizes: "any", type: "image/svg+xml", purpose: "any" }],
      },
      workbox: {
        navigateFallback: "/index.html",
        navigateFallbackDenylist: [/^\/v1\//, /^\/p\//],
        globPatterns: ["**/*.{js,css,html,svg,woff2}"],
        // Her orders and mandates stay readable offline (last good copy).
        runtimeCaching: [
          {
            urlPattern: ({ url }) => /^\/v1\/makers\/[^/]+\/(pending|mandates|earnings|contact)$/.test(url.pathname),
            handler: "NetworkFirst",
            options: { cacheName: "maker-api", networkTimeoutSeconds: 4, expiration: { maxEntries: 40, maxAgeSeconds: 7 * 86400 } },
          },
        ],
      },
    }),
  ],
  resolve: {
    alias: { "@": path.resolve(import.meta.dirname, "src") },
    dedupe: ["react", "react-dom", "react-router-dom"],
  },
  server: {
    port: 5175,
    strictPort: true,
    fs: { allow: [path.resolve(import.meta.dirname, "../../..")] },
    proxy: { "/v1": { target: api, ws: true }, "/p": api },
  },
  preview: { port: 4175, strictPort: true, proxy: { "/v1": { target: api, ws: true }, "/p": api } },
  build: {
    target: "es2020",
    sourcemap: true,
    manifest: true,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("maplibre-gl")) return "maplibre";
          if (id.includes("wavesurfer")) return "wavesurfer";
          if (id.includes("framer-motion")) return "motion";
          if (id.includes("@dnd-kit")) return "dndkit";
          if (/node_modules[\\/](react|react-dom|scheduler|react-router|react-router-dom|@remix-run)[\\/]/.test(id)) return "react";
          return undefined;
        },
      },
    },
  },
});
