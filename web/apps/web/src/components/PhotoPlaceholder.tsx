import { ImageOff } from "lucide-react";
import { cn } from "../lib/cn";

export function PhotoPlaceholder({
  label = "Photo not licensed for display",
  ratio = "16/9",
  className,
}: {
  label?: string;
  ratio?: "16/9" | "4/3";
  className?: string;
}) {
  return (
    <div
      role="img"
      aria-label={label}
      className={cn("relative grid place-items-center overflow-hidden rounded-lg bg-surface-sunken", className)}
      style={{ aspectRatio: ratio }}
    >
      <div className="lathe-rings absolute aspect-square h-2/5" aria-hidden />
      <div className="relative flex flex-col items-center gap-2 text-ink-muted">
        <ImageOff aria-hidden className="size-6" />
        <span className="text-sm">{label}</span>
      </div>
    </div>
  );
}
