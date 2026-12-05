import { BadgeCheck, CheckCircle2, ClipboardCheck, FileText, Hammer, Inbox, RefreshCcw, TimerOff, Users, CircleDot } from "lucide-react";
import { useTranslation } from "react-i18next";
import { cn } from "../lib/cn";

const MAP: Record<string, { cls: string; Icon: typeof Inbox }> = {
  REQUESTED: { cls: "bg-surface-sunken text-ink-muted", Icon: Inbox },
  SOURCING: { cls: "bg-accent-soft text-ink", Icon: Users },
  QUOTED: { cls: "bg-data-soft text-data", Icon: FileText },
  APPROVED: { cls: "bg-live-soft text-live-ink", Icon: BadgeCheck },
  IN_PRODUCTION: { cls: "bg-brand-soft text-brand", Icon: Hammer },
  RE_PLANNING: { cls: "bg-warn-soft text-warn-ink", Icon: RefreshCcw },
  QUALITY_CHECK: { cls: "bg-data-soft text-data", Icon: ClipboardCheck },
  SETTLED: { cls: "bg-live text-on-live", Icon: CheckCircle2 },
  LAPSED: { cls: "border border-dashed border-line-strong text-ink-muted", Icon: TimerOff },
};

export function StatusPill({ state, size = "md", className }: { state: string; size?: "md" | "maker"; className?: string }) {
  const { t } = useTranslation();
  const m = MAP[state] ?? { cls: "bg-surface-sunken text-ink-muted", Icon: CircleDot };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 font-semibold whitespace-nowrap transition-colors duration-200",
        size === "maker" ? "h-8 text-sm" : "h-6 text-xs",
        m.cls,
        className,
      )}
    >
      <m.Icon aria-hidden className="size-3.5" />
      {MAP[state] ? t(`state.${state}`) : state}
    </span>
  );
}
