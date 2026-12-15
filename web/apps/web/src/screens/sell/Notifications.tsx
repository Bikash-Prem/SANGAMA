import "./strings";
import { useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Bell as BellIcon } from "lucide-react";
import { AppShell } from "../../components/AppShell";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { CardSkeleton } from "../../components/Skeleton";
import { cn } from "../../lib/cn";
import { day } from "../../lib/format";
import { getNotifications, readNotifications } from "./api";

export const NOTES_KEY = ["notifications"];

/** Messages inside the app (real). Calls and WhatsApp stay simulated. */
export default function Notifications() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: NOTES_KEY, queryFn: ({ signal }) => getNotifications(signal) });
  const unread = q.data?.unread ?? 0;
  useEffect(() => {
    if (unread > 0) void readNotifications().then(() => qc.invalidateQueries({ queryKey: NOTES_KEY }));
  }, [unread, qc]);
  return (
    <AppShell>
      <div className="mx-auto max-w-2xl">
        <h1 className="font-display text-h1 font-semibold text-brand">{t("sell.notes.title")}</h1>
        <div className="mt-5">
          {q.isPending ? (
            <CardSkeleton lines={3} />
          ) : q.isError ? (
            <ErrorState error={q.error} onRetry={() => void q.refetch()} title="" />
          ) : !q.data.items.length ? (
            <EmptyState icon={<BellIcon aria-hidden />} title={t("sell.notes.empty")} body="" />
          ) : (
            <ul className="space-y-3">
              {q.data.items.map((n) => (
                <li key={n.id} className={cn("rounded-lg border bg-surface p-4", n.read ? "border-line" : "border-brand")}>
                  <p className="text-ink">{i18n.exists(`sell.notes.kind.${n.kind}`) ? t(`sell.notes.kind.${n.kind}`) : n.text}</p>
                  {n.text && i18n.exists(`sell.notes.kind.${n.kind}`) && n.text.length > 40 && (
                    <p className="mt-1 text-sm text-ink-muted">{n.text}</p>
                  )}
                  <p className="mt-1 text-xs text-ink-muted">{day(n.at, i18n.language)}</p>
                  {n.link && (
                    <Link to={n.link} className="mt-1 inline-block text-sm font-semibold text-brand underline">
                      →
                    </Link>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </AppShell>
  );
}
