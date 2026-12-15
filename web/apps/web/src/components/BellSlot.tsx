import { lazy, Suspense } from "react";
import { useTranslation } from "react-i18next";
import { useSession } from "../auth/session";

const Bell = lazy(() => import("../screens/sell/Bell"));

/** The unread-messages bell for any signed-in role. The bell's code loads only when someone is signed in. */
export function BellSlot() {
  const { t } = useTranslation();
  const signedIn = useSession((s) => !!s.provider);
  if (!signedIn) return null;
  return (
    <Suspense fallback={null}>
      <Bell label={t("common.messages")} />
    </Suspense>
  );
}
