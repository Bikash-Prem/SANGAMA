import type { CapacitorConfig } from "@capacitor/cli";

/**
 * SANGAMA Android app: the web app in web/apps/web, built with `vite build --mode mobile`
 * and served from inside the APK.
 *
 * The local dev API is plain HTTP, so the WebView uses the http scheme (origin http://localhost)
 * and allows cleartext. For a release build against an HTTPS API set SANGAMA_ANDROID_SCHEME=https
 * before `npx cap sync android`; cleartext is then switched off.
 */
const scheme = process.env.SANGAMA_ANDROID_SCHEME === "https" ? "https" : "http";

const config: CapacitorConfig = {
  appId: "in.sangama.app",
  appName: "SANGAMA",
  webDir: "dist",
  server: {
    androidScheme: scheme,
    cleartext: scheme === "http",
  },
  android: {
    allowMixedContent: false,
    backgroundColor: "#FFF4EF",
  },
  plugins: {
    SplashScreen: {
      launchAutoHide: false,
      backgroundColor: "#FFF4EF",
      showSpinner: false,
    },
    SystemBars: {
      insetsHandling: "native",
      initialViewportFitValueHint: "cover",
    },
  },
};

export default config;
