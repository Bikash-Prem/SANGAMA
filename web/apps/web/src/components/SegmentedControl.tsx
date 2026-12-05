import * as TG from "@radix-ui/react-toggle-group";
import type { ReactNode } from "react";
import { cn } from "../lib/cn";

export function SegmentedControl<T extends string>({
  value,
  onChange,
  items,
  label,
  size = "md",
  className,
}: {
  value: T;
  onChange: (v: T) => void;
  items: { value: T; label: ReactNode; lang?: string; disabled?: boolean }[];
  label: string;
  size?: "md" | "maker";
  className?: string;
}) {
  return (
    <TG.Root
      type="single"
      value={value}
      onValueChange={(v) => v && onChange(v as T)}
      aria-label={label}
      className={cn("inline-flex items-center gap-1 rounded-md bg-surface-sunken p-1", size === "maker" ? "h-16" : "h-11", className)}
    >
      {items.map((it) => (
        <TG.Item
          key={it.value}
          value={it.value}
          lang={it.lang}
          disabled={it.disabled}
          className={cn(
            "h-full rounded-sm px-3 font-semibold text-ink-muted transition-colors duration-150 hover:text-ink data-[state=on]:bg-surface data-[state=on]:text-ink data-[state=on]:shadow-sm disabled:text-ink-disabled",
            size === "maker" ? "min-w-16 text-[18px]" : "text-sm",
          )}
        >
          {it.label}
        </TG.Item>
      ))}
    </TG.Root>
  );
}
