# @sangama/web: the SANGAMA web app

This app replaces `apps/portal` and `apps/maker`. Stack: React 18, TypeScript strict, Vite 8, Tailwind v4 (tokens from `design/tokens.css`), Radix primitives in shadcn style (hand-written in `src/components`), TanStack Query v5, React Router v6, Framer Motion (never imported by the maker route), react-i18next (en + kn), Zod and Zustand (session only).

## Run against the real backend

```bash
# API (in-memory synthetic data; never creates a database), from repo root:
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe scripts/dev_server.py --port 8000 --makers 4
# web, from web/apps/web:
node ../../scripts/run.mjs vite            # dev on http://127.0.0.1:5175 (proxies /v1 and /p to :8000)
node ../../scripts/run.mjs vite build && node ../../scripts/run.mjs vite preview   # prod build on :4175
```

Dev sign-in: `/signin` lists the four roles when `VITE_ENABLE_DEV_AUTH=true` and the API reports `dev_sign_in: true` (`GET /v1/meta`). Synthetic actors: buyer1, maker1, coord1, admin1. The dev role switcher sits in the top nav.

## Conventions (builders must follow them)

| Need            | Use                                                                                                                                                                                              |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Read data       | `useQuery({ queryKey, queryFn: ({signal}) => endpoints.x(…, signal) })` from `src/api/endpoints.ts`                                                                                              |
| Write data      | `useAction({ run: (args, key) => endpoints.y(…, key), invalidate: [[…]] })` from `src/api/useAction.ts`. Pass the key through. Render `action.pending`, `action.error` and `action.fieldErrors`. |
| Live updates    | `useLive({ sse, ws, invalidate })` from `src/api/live.ts` plus `<LiveIndicator status>`                                                                                                          |
| Guard results   | `<GuardResultCard view>`: pending, approved (seal) or refused (reason verbatim)                                                                                                                  |
| Offline (maker) | `src/api/offlineQueue.ts`: check-in, approve and decline only                                                                                                                                    |
| Strings         | `useTranslation()`; see below. Prefix Kannada values with `[needs-review] `.                                                                                                                     |
| Formatting      | `src/lib/format.ts` (`rupees` takes paise, `num`, `day`)                                                                                                                                         |
| Motion          | `src/lib/motion.ts` (`useCountUp`, `useReducedMotion`, `SPRING`). Spring widths go through `src/lib/spring.ts` (no Framer).                                                                      |
| Layout          | `<AppShell nav=[…]>` for desktop roles. Maker and landing have their own chrome.                                                                                                                 |
| Icons           | `lucide-react` only                                                                                                                                                                              |

Shared components live in `src/components` (see `design/components.md`): Button, IconButton, Input, Textarea, Select, DateField, SegmentedControl, LanguageSwitch, WizardStepper, TrackerStepper, Card, CardHeader, Stat, CapacityBar, StatusPill, GuardResultCard, GuardSeal, Timeline, AvatarStack, Drawer, Tooltip, Toaster (`notify()`), Banner, LiveIndicator, Skeleton, Loading, CardSkeleton, EmptyState, ErrorState, PhotoPlaceholder, SyntheticBadge, AppShell, Footer, Wordmark, and the maker set (`MakerBigButton`, `MakerCard`, `SpeakNumber`, `YesNoBar`, `speech`).

Strings go in `src/screens/<screen>/i18n.en.json` and `i18n.kn.json` (namespace = folder name, e.g. `t("maker.title")`). Do not edit shared files from a screen. Request changes in `design/shared-requests.md`.

## Screenshots

```bash
# from web/: needs the API on :8000 and the preview on :4175
node scripts/run.mjs playwright test -c playwright.web.config.ts --grep @shots
```

The QA Verifier owns the specs in `web/e2e/`. Builders can take ad-hoc screenshots with `node scripts/shoot.mjs <path> <screen> <round>` (writes `screenshots/<screen>/round<N>-{360,768,1440}.png`).

## Android app

The same app ships as an Android app via Capacitor (`android/`, `capacitor.config.ts`, `src/native/`). Build with `npm run android:apk`. See [docs/MOBILE.md](../../../docs/MOBILE.md).
