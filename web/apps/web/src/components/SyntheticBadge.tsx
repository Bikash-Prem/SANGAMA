import { FlaskConical } from "lucide-react";
import { cn } from "../lib/cn";

export function SyntheticBadge({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex h-6 items-center gap-1 rounded-full border border-accent bg-accent-soft px-2 text-xs font-semibold tracking-[.04em] text-ink",
        className,
      )}
    >
      <FlaskConical aria-hidden className="size-3" />
      SYNTHETIC DEMO DATA
    </span>
  );
}
