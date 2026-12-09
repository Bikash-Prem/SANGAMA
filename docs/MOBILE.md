# SANGAMA Android app

The Android app is the web app in `web/apps/web`, packaged with Capacitor 9. All four roles (maker,
buyer, coordinator, admin) use the same screens, API client, guard result cards and offline
check-in queue as the web. There is no second UI codebase to keep in step.

## What is different inside the app

| Area | Web | Android app |
|---|---|---|
| Start screen `/` | Public landing page | The signed-in role's home, otherwise sign-in |
| API calls | Same origin through the Vite or nginx proxy | Direct to `VITE_API_BASE` (cross-origin) |
| Session | `sessionStorage` (per tab) | `localStorage` (survives app restarts) |
| Read-aloud (maker) | Web Speech API | Device text-to-speech engine (`@capacitor-community/text-to-speech`), `kn-IN` first, then `en-IN` |
| Service worker | Registered on maker routes | Never: the files ship inside the APK |
| Back button | Browser | Closes an open drawer or dialog first, goes back within a role, and minimises the app on a role home |
| System bars | n/a | Edge-to-edge; `src/styles/native.css` pads by the safe-area insets |

The code lives in `src/native/` (`platform.ts`, `bootstrap.ts`, `NativeStart.tsx`). The web bundle
does not import any Capacitor plugin: detection reads `window.Capacitor`, and the plugins are
loaded with dynamic `import()` only inside the app.

## Prerequisites

- Node 20+
- Android Studio (it provides the JDK 21 runtime and the Android SDK). `web/scripts/android-gradle.mjs`
  finds both, so `JAVA_HOME` and `ANDROID_HOME` do not need to be set.

## Install on your phone over USB (easiest)

Phone, once: open **Settings > About phone** and tap **Build number** 7 times. Then open
**Settings > Developer options** and turn on **USB debugging**. On Xiaomi, Oppo and Vivo phones,
also turn on **Install via USB**.

```bash
# Terminal 1: API
python scripts/dev_server.py --port 8000

# Terminal 2: plug in the phone, accept "Allow USB debugging?", then
cd web/apps/web
npm run android:usb
```

`android:usb` (`web/scripts/android-usb.mjs`) does the following:
1. Finds the phone.
2. Checks that the API is up.
3. Builds the APK with `VITE_API_BASE=http://localhost:8000`.
4. Runs `adb reverse tcp:8000 tcp:8000`, so the phone's `localhost:8000` is the PC's API through
   the cable.
5. Installs the APK and opens the app.

No Wi-Fi or LAN IP is needed. Keep the cable connected while you use the app. After you reconnect
the phone, run `npm run android:usb -- --skip-build` to set up the port forward again.

## Build the debug APK

```bash
# 1. API, reachable from the device (0.0.0.0 so a phone on the same Wi-Fi can reach it)
python scripts/dev_server.py --port 8000 --host 0.0.0.0

# 2. App (from web/apps/web)
npm run android:apk
# -> android/app/build/outputs/apk/debug/app-debug.apk
```

`npm run android:apk` runs the mobile build (`vite build --mode mobile`), then `cap sync android`,
then Gradle `assembleDebug`.

### Which API the app calls

`.env.mobile` sets `VITE_API_BASE=http://10.0.2.2:8000`, which is the host machine as seen from the
Android emulator. For a real phone, build against your PC's LAN address:

```bash
VITE_API_BASE=http://192.168.1.20:8000 npm run android:apk
```

The dev API (`scripts/dev_server.py`) accepts the app's origins `http://localhost` and
`https://localhost`. With dev header auth on, it also lets `X-Role` and `X-Actor-Id` through CORS
(`api/app.py`). For any other deployment, add the app's origin to `SANGAMA_CORS_ORIGINS`.

### Install and run

```bash
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```

You can also open the project in Android Studio with `npm run android:open` and press Run.

## Release builds

- The dev build allows cleartext HTTP so it can reach the local API. For release, serve the API
  over HTTPS. Build with `SANGAMA_ANDROID_SCHEME=https` and `VITE_API_BASE=https://…`, which turns
  cleartext off.
- Set `VITE_ENABLE_DEV_AUTH=false` so only OTP sign-in is offered.
- Sign the build with your own keystore (`./gradlew bundleRelease` plus a `signingConfigs` block).
  No keystore is checked in.

## Verification

`node web/scripts/mobile-check.mjs` loads the mobile build in a 412×915 phone viewport, with the
Capacitor bridge faked so the native code paths run. It needs the build served by
`npx vite preview --mode mobile` and the dev API running. It visits every role's home against the
real API and fails on console errors, page errors or failed API calls. Screenshots are written to
`screenshots/mobile/`.

What it does not cover: the real WebView, the hardware back button, the splash screen, the status
bar and native text-to-speech. These need a device or an emulator.
