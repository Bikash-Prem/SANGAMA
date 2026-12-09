#!/usr/bin/env node
/**
 * Run Gradle for the SANGAMA Android app with a working JDK and Android SDK, without the user
 * having to set JAVA_HOME / ANDROID_HOME by hand.
 *
 *   node scripts/android-gradle.mjs assembleDebug        (from web/apps/web: ../../scripts/...)
 *
 * JDK:  $JAVA_HOME if it is 21+, else Android Studio's bundled JBR.
 * SDK:  $ANDROID_HOME / $ANDROID_SDK_ROOT, else the default per-user SDK location.
 */
import { spawnSync } from "node:child_process";
import { existsSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const androidDir = path.resolve(here, "../apps/web/android");
const win = process.platform === "win32";

function javaMajor(home) {
  const bin = path.join(home, "bin", win ? "java.exe" : "java");
  if (!existsSync(bin)) return 0;
  const r = spawnSync(bin, ["-version"], { encoding: "utf8" });
  const m = /version "(\d+)/.exec(r.stderr || r.stdout || "");
  return m ? Number(m[1]) : 0;
}

const jdkCandidates = [
  process.env.JAVA_HOME,
  win ? "C:/Program Files/Android/Android Studio/jbr" : undefined,
  process.platform === "darwin" ? "/Applications/Android Studio.app/Contents/jbr/Contents/Home" : undefined,
  win ? undefined : "/opt/android-studio/jbr",
].filter(Boolean);
const javaHome = jdkCandidates.find((h) => javaMajor(h) >= 21);
if (!javaHome) {
  console.error("No JDK 21+ found. Install Android Studio or set JAVA_HOME to a JDK 21+.");
  process.exit(1);
}

const sdkCandidates = [
  process.env.ANDROID_HOME,
  process.env.ANDROID_SDK_ROOT,
  win ? path.join(process.env.LOCALAPPDATA ?? "", "Android", "Sdk") : undefined,
  process.platform === "darwin" ? path.join(os.homedir(), "Library/Android/sdk") : path.join(os.homedir(), "Android/Sdk"),
].filter(Boolean);
const sdk = sdkCandidates.find((p) => existsSync(path.join(p, "platform-tools")));
if (!sdk) {
  console.error("No Android SDK found. Install it from Android Studio or set ANDROID_HOME.");
  process.exit(1);
}
writeFileSync(path.join(androidDir, "local.properties"), `sdk.dir=${sdk.split(path.sep).join("/")}\n`);

const gradlew = path.join(androidDir, win ? "gradlew.bat" : "gradlew");
const args = process.argv.slice(2);
console.log(`JDK ${javaHome}\nSDK ${sdk}\n> gradlew ${args.join(" ")}`);
const r = spawnSync(gradlew, args.length ? args : ["assembleDebug"], {
  cwd: androidDir,
  stdio: "inherit",
  shell: win,
  env: { ...process.env, JAVA_HOME: javaHome, ANDROID_HOME: sdk, ANDROID_SDK_ROOT: sdk },
});
process.exit(r.status ?? 1);
