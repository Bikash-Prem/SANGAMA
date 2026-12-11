import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
import { VitePWA } from "vite-plugin-pwa";
import { defineConfig, loadEnv, type UserConfig } from "vite";
import path from "node:path";

const api = process.env.SANGAMA_API ?? "http://127.0.0.1:8000";

export default defineConfig(({ mode }) => {
  // An https app (SANGAMA_ANDROID_SCHEME=https, cleartext off) cannot call a plain-http API:
  // Android blocks it and every screen fails. Stop the build instead of shipping that APK.
  const apiBase = loadEnv(mode, import.meta.dirname, "VITE_").VITE_API_BASE ?? "";
  if (mode === "mobile" && process.env.SANGAMA_ANDROID_SCHEME === "https" && !apiBase.startsWith("https://")) {
    throw new Error(`SANGAMA_ANDROID_SCHEME=https needs an https VITE_API_BASE, got "${apiBase}"`);
  }
  return config(mode);
});

const config = (mode: string): UserConfig => ({
  plugins: [
    react(),
    tailwind(),
    VitePWA({
      // The Android app (mode "mobile") ships its files in the APK: no service worker there.
      disable: mode === "mobile",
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
    proxy: { "/v1": { target: api, ws: true }, "^/p/": api, "/healthz": api },
  },
  preview: { port: 4175, strictPort: true, proxy: { "/v1": { target: api, ws: true }, "^/p/": api, "/healthz": api } },
  build: {
    target: "es2020",
    sourcemap: mode !== "mobile",
    manifest: true,
  },
});
