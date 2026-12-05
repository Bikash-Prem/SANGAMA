import { useTranslation } from "react-i18next";
import type { LiveStatus } from "../api/live";
import { cn } from "../lib/cn";

export function LiveIndicator({ status, className }: { status: LiveStatus; className?: string }) {
  const { t } = useTranslation();
  const dot = {
    live: "bg-live ring-1 ring-live-ink animate-live-pulse",
    connecting: "bg-line-strong",
    polling: "bg-warn",
    offline: "ring-1 ring-line-strong bg-transparent",
  }[status];
  return (
    <span role="status" className={cn("inline-flex items-center gap-2 text-xs text-ink-muted", className)}>
      <span aria-hidden className={cn("size-2 rounded-full motion-reduce:animate-none", dot)} />
      {t(`common.${status}`)}
    </span>
  );
}
