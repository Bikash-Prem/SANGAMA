import type { ReactNode } from "react";
import { AlertCircle, FlaskConical, RefreshCw, TimerOff, WifiOff, X } from "lucide-react";
import { cn } from "../lib/cn";

const V = {
  retry: { cls: "bg-danger-soft text-danger", Icon: AlertCircle, role: "alert" },
  offline: { cls: "bg-warn-soft text-warn-ink", Icon: WifiOff, role: "status" },
  "state-changed": { cls: "bg-data-soft text-data", Icon: RefreshCw, role: "status" },
  lapsed: { cls: "bg-surface-sunken text-ink", Icon: TimerOff, role: "status" },
  synthetic: { cls: "bg-accent-soft text-ink", Icon: FlaskConical, role: "status" },
} as const;

export function Banner({
  variant,
  children,
  action,
  onDismiss,
  className,
}: {
  variant: keyof typeof V;
  children: ReactNode;
  action?: ReactNode;
  onDismiss?: () => void;
  className?: string;
}) {
  const v = V[variant];
  return (
    <div role={v.role} className={cn("flex items-center gap-3 rounded-md px-4 py-3 text-sm", v.cls, className)}>
      <v.Icon aria-hidden className="size-5 shrink-0" />
      <div className="min-w-0 flex-1">{children}</div>
      {action}
      {onDismiss && (
        <button
          type="button"
          aria-label="Dismiss"
          onClick={onDismiss}
          className="grid size-11 place-items-center rounded-md hover:bg-surface/60"
        >
          <X aria-hidden className="size-4" />
        </button>
      )}
    </div>
  );
}
