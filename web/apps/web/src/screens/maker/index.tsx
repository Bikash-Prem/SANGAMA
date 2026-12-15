import { lazy, Suspense } from "react";
import { LogOut, WifiOff, AlertCircle, Check } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Route, Routes, useNavigate } from "react-router-dom";
import { session, useSession } from "../../auth/session";
import { CurrentUser } from "../../components/CurrentUser";
import { Banner } from "../../components/Banner";
import { LanguageSwitch } from "../../components/LanguageSwitch";
import { Wordmark } from "../../components/Wordmark";
import { MakerEarnings } from "./Earnings";
import { MakerHome } from "./Home";
import { OutboxProvider, useOutbox } from "./outbox";
import { useMakerPwa } from "./pwa";
import { RouteFallback } from "../../components/RouteFallback";

const MandateForm = lazy(() => import("../mandate"));
const OrderMandates = lazy(() => import("../orderMandate"));
const Radio = lazy(() => import("../radio"));

function Header() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  return (
    <header className="border-b border-line bg-bg">
      <div className="mx-auto flex max-w-[560px] items-center gap-2 px-4 py-2">
        {/* Small wordmark: the mark only below 400px; the name stays as the link's label. */}
        <div className="shrink-0 max-[399px]:[&_a>span]:sr-only">
          <Wordmark to="/maker" />
        </div>
        <div className="ml-auto">
          <LanguageSwitch size="maker" />
        </div>
        <button
          type="button"
          aria-label={t("maker.signOut")}
          onClick={() => {
            session.getState().signOut();
            navigate("/signin");
          }}
          className="flex min-h-16 min-w-16 shrink-0 flex-col items-center justify-center rounded-md px-2 text-ink-muted hover:bg-surface-sunken"
        >
          <LogOut aria-hidden className="size-6" />
          <span aria-hidden className="text-base leading-tight">
            {t("maker.signOutShort")}
          </span>
        </button>
      </div>
      <CurrentUser className="mx-auto max-w-[560px] px-4 pb-2" />
    </header>
  );
}

function OutboxBanner() {
  const { t } = useTranslation();
  const { online, items, report, clearReport } = useOutbox();
  return (
    <div className="space-y-2 empty:hidden">
      {items.length > 0 && <Banner variant="offline">{t("maker.offlineQueued", { n: items.length })}</Banner>}
      {!online && items.length === 0 && (
        <p role="status" className="flex items-center gap-3 rounded-md bg-warn-soft px-4 py-3 text-warn-ink">
          <WifiOff aria-hidden className="size-5 shrink-0" />
          {t("maker.offlineNow")}
        </p>
      )}
      {report && report.sent > 0 && (
        <p role="status" className="flex items-center gap-3 rounded-md bg-live-soft px-4 py-3 text-live-ink">
          <Check aria-hidden className="size-5 shrink-0" />
          <span className="flex-1">{t("maker.sentLater", { n: report.sent })}</span>
          <button type="button" onClick={clearReport} className="rounded-md px-3 font-semibold underline">
            {t("maker.dismiss")}
          </button>
        </p>
      )}
      {report?.rejected.map((r, i) => (
        <p key={i} role="alert" className="flex items-start gap-3 rounded-md bg-danger-soft px-4 py-3 text-danger">
          <AlertCircle aria-hidden className="mt-1 size-5 shrink-0" />
          {t("maker.rejected", { reason: r })}
        </p>
      ))}
    </div>
  );
}

export default function MakerScreen() {
  useMakerPwa();
  const makerId = useSession((s) => s.provider?.actorId) ?? "";
  return (
    <div data-surface="maker" className="min-h-dvh bg-bg text-[18px] text-ink">
      <OutboxProvider>
        <Header />
        <main id="main" tabIndex={-1} className="mx-auto max-w-[560px] px-4 pt-3 outline-none">
          <OutboxBanner />
          <Routes>
            <Route index element={<MakerHome makerId={makerId} />} />
            <Route path="earnings" element={<MakerEarnings makerId={makerId} />} />
            <Route
              path="mandate"
              element={
                <Suspense fallback={<RouteFallback />}>
                  <MandateForm makerId={makerId} />
                </Suspense>
              }
            />
            <Route
              path="agreements/*"
              element={
                <Suspense fallback={<RouteFallback />}>
                  <OrderMandates />
                </Suspense>
              }
            />
            <Route
              path="radio"
              element={
                <Suspense fallback={<RouteFallback />}>
                  <Radio />
                </Suspense>
              }
            />
            <Route path="*" element={<MakerHome makerId={makerId} />} />
          </Routes>
        </main>
      </OutboxProvider>
    </div>
  );
}
