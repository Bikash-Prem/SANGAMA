import type { ReactNode } from "react";
import { AlertCircle } from "lucide-react";
import { cn } from "../lib/cn";
import { Button } from "./Button";
import { useTranslation } from "react-i18next";
import { ApiError } from "../api/errors";

export function EmptyState({
  icon,
  title,
  body,
  action,
  className,
  rings = true,
}: {
  icon: ReactNode;
  title: ReactNode;
  body?: ReactNode;
  action?: ReactNode;
  className?: string;
  rings?: boolean;
}) {
  return (
    <div className={cn("mx-auto flex max-w-[360px] flex-col items-center px-4 py-10 text-center", className)}>
      <div className={cn("relative grid place-items-center text-brand", rings ? "lathe-rings size-24 sm:size-40" : "size-12")}>
        <span className="[&_svg]:size-8">{icon}</span>
      </div>
      <h2 className="mt-4 text-h3 font-semibold text-ink">{title}</h2>
      {body && <p className="mt-2 text-ink-muted">{body}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

/** Error state: what happened, what to do, trace id, Try again. */
export function ErrorState({
  error,
  onRetry,
  className,
  title,
}: {
  error: unknown;
  onRetry?: () => void;
  className?: string;
  title?: string;
}) {
  const { t } = useTranslation();
  const msg = error instanceof Error ? error.message : String(error);
  const trace = error instanceof ApiError ? error.traceId : null;
  return (
    <div role="alert" className={cn("mx-auto flex max-w-[420px] flex-col items-center px-4 py-10 text-center", className)}>
      <div className="lathe-rings grid size-24 place-items-center text-danger">
        <AlertCircle aria-hidden className="size-8" />
      </div>
      <h2 className="mt-4 text-h3 font-semibold text-ink">{title ?? t("common.errorTitle")}</h2>
      <p className="mt-2 text-ink-muted">{t("common.errorBody", { message: msg.endsWith(".") ? msg : `${msg}.` })}</p>
      {trace && <p className="mt-2 font-mono text-xs text-ink-muted">trace {trace}</p>}
      {onRetry && (
        <Button className="mt-5" variant="secondary" onClick={onRetry}>
          {t("common.retry")}
        </Button>
      )}
    </div>
  );
}
