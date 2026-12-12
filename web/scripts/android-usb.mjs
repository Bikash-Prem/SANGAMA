#!/usr/bin/env node
/**
 * One command: build the Android app and install it on a phone connected by USB.
 *
 *   cd web/apps/web && npm run android:usb
 *
 * The app talks to the API through USB (`adb reverse tcp:8000 tcp:8000`): on the phone,
 * http://localhost:8000 is the PC's dev API. No Wi-Fi, LAN IP or firewall rule needed.
 * Start the API first:  python scripts/dev_server.py --port 8000
 *
 * Phone setup (once): Settings > About phone > tap "Build number" 7 times, then
 * Settings > Developer options > USB debugging ON. Accept the "Allow USB debugging?" prompt.
 *
 * Flags: --skip-build   reuse the last APK (still re-applies the port forward and installs)
 */
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const appDir = path.resolve(here, "../apps/web");
const apk = path.join(appDir, "android/app/build/outputs/apk/debug/app-debug.apk");
const win = process.platform === "win32";
const PORT = process.env.SANGAMA_API_PORT ?? "8000";
const APP_ID = "in.sangama.app";

function sdkDir() {
  return [
    process.env.ANDROID_HOME,
    process.env.ANDROID_SDK_ROOT,
    win ? path.join(process.env.LOCALAPPDATA ?? "", "Android", "Sdk") : undefined,
    process.platform === "darwin" ? path.join(os.homedir(), "Library/Android/sdk") : path.join(os.homedir(), "Android/Sdk"),
  ]
    .filter(Boolean)
    .find((p) => existsSync(path.join(p, "platform-tools")));
}

const sdk = sdkDir();
if (!sdk) fail("No Android SDK found. Install Android Studio or set ANDROID_HOME.");
const adb = path.join(sdk, "platform-tools", win ? "adb.exe" : "adb");

function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, {
    stdio: opts.capture ? "pipe" : "inherit",
    encoding: "utf8",
    shell: opts.shell ?? false,
    cwd: opts.cwd ?? appDir,
    env: { ...process.env, ...(opts.env ?? {}) },
  });
  if (r.status !== 0 && !opts.allowFail) fail(`Command failed: ${cmd} ${args.join(" ")}\n${r.stderr ?? ""}`);
  return r;
}

function fail(msg) {
  console.error(`\n✖ ${msg}`);
  process.exit(1);
}

function step(msg) {
  console.log(`\n▶ ${msg}`);
}

// 1. Phone
step("Looking for a phone on USB");
const list = run(adb, ["devices"], { capture: true }).stdout;
const lines = list
  .split(/\r?\n/)
  .slice(1)
  .filter((l) => l.trim());
const ready = lines.filter((l) => /\tdevice$/.test(l)).map((l) => l.split("\t")[0]);
if (lines.some((l) => /\tunauthorized$/.test(l)))
  fail('Phone found but not authorised. Unlock it and tap Allow on the "Allow USB debugging?" prompt, then run again.');
if (!ready.length) fail("No phone found. Connect it with a data USB cable, turn on Developer options > USB debugging, and run again.");
if (ready.length > 1) console.log(`  ${ready.length} devices found; using ${ready[0]} (set ANDROID_SERIAL to pick another).`);
const serial = process.env.ANDROID_SERIAL ?? ready[0];
const model = run(adb, ["-s", serial, "shell", "getprop", "ro.product.model"], { capture: true }).stdout.trim();
console.log(`  ${model || serial}`);

// 2. API reachable on the PC
step(`Checking the API on http://127.0.0.1:${PORT}`);
try {
  const r = await fetch(`http://127.0.0.1:${PORT}/v1/meta`);
  if (!r.ok) throw new Error(String(r.status));
  console.log("  API is up");
} catch {
  fail(`The API is not running on port ${PORT}. In another terminal: python scripts/dev_server.py --port ${PORT}`);
}

// 3. Build
if (!process.argv.includes("--skip-build")) {
  step("Building the app (API over USB: http://localhost:" + PORT + ")");
  run("npm", ["run", "android:sync"], { shell: win, env: { VITE_API_BASE: `http://localhost:${PORT}` } });
  run(process.execPath, [path.join(here, "android-gradle.mjs"), "assembleDebug"]);
}
if (!existsSync(apk)) fail(`APK not found at ${apk}. Run without --skip-build.`);

// 4. USB port forward: phone localhost:PORT -> PC localhost:PORT
step(`Forwarding phone port ${PORT} to this PC over USB`);
run(adb, ["-s", serial, "reverse", `tcp:${PORT}`, `tcp:${PORT}`]);

// 5. Install and launch
step("Installing the APK");
const inst = run(adb, ["-s", serial, "install", "-r", apk], { capture: true, allowFail: true });
const out = `${inst.stdout}${inst.stderr}`;
if (inst.status !== 0 || !/Success/.test(out)) {
  if (/INSTALL_FAILED_UPDATE_INCOMPATIBLE|signatures do not match/.test(out)) {
    console.log("  An older SANGAMA build with a different signature is installed; removing it first.");
    run(adb, ["-s", serial, "uninstall", APP_ID], { allowFail: true });
    run(adb, ["-s", serial, "install", apk]);
  } else if (/INSTALL_FAILED_USER_RESTRICTED|INSTALL_CANCELED_BY_USER/.test(out)) {
    fail('The phone blocked the install. On Xiaomi/Oppo/Vivo enable Developer options > "Install via USB", then run again.');
  } else {
    fail(`Install failed:\n${out}`);
  }
}
console.log("  Installed");

step("Opening SANGAMA on the phone");
run(adb, ["-s", serial, "shell", "monkey", "-p", APP_ID, "-c", "android.intent.category.LAUNCHER", "1"], {
  capture: true,
  allowFail: true,
});

console.log(`
✔ Done. SANGAMA is on ${model || serial}.
  Keep the USB cable connected and the API running: the app reaches it through the cable.
  After reconnecting the phone, run:  npm run android:usb -- --skip-build
`);
