import type { ReactNode } from "react";
import { Loader2 } from "lucide-react";
import { cn } from "../../lib/cn";

export function MakerBigButton({
  icon,
  label,
  onClick,
  pressed,
  busy,
  tone = "brand",
  sub,
}: {
  icon: ReactNode;
  label: string;
  onClick: () => void;
  pressed?: boolean;
  busy?: boolean;
  tone?: "brand" | "danger";
  sub?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-3">
      <button
        type="button"
        aria-label={label}
        aria-pressed={pressed}
        aria-busy={busy || undefined}
        onClick={() => {
          if (busy) return;
          if ("vibrate" in navigator) navigator.vibrate?.(30);
          onClick();
        }}
        className={cn(
          "grid size-[120px] place-items-center rounded-full shadow-md transition-transform duration-150 active:scale-[.96] motion-reduce:active:scale-100 [&_svg]:size-12",
          tone === "danger" ? "bg-danger text-on-danger" : "bg-brand text-on-brand",
          pressed && "ring-4 ring-live animate-live-pulse motion-reduce:animate-none",
        )}
      >
        {busy ? <Loader2 aria-hidden className="animate-spin" /> : icon}
      </button>
      <span aria-hidden className="text-[18px] font-semibold text-ink">
        {label}
      </span>
      {sub}
    </div>
  );
}
