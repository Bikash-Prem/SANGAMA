import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "../lib/cn";

export function Card({
  className,
  variant = "static",
  ...rest
}: HTMLAttributes<HTMLDivElement> & { variant?: "static" | "interactive" | "selected" | "sunken" }) {
  return (
    <div
      className={cn(
        "rounded-lg p-4 sm:p-6",
        variant === "sunken" ? "bg-surface-sunken" : "border border-line bg-surface shadow-sm",
        variant === "interactive" &&
          "relative transition-[box-shadow,transform] duration-150 ease-out hover:-translate-y-px hover:shadow-md motion-reduce:hover:translate-y-0",
        variant === "selected" && "border-2 border-brand",
        className,
      )}
      {...rest}
    />
  );
}

export function CardHeader({
  title,
  action,
  sub,
  as: H = "h2",
}: {
  title: ReactNode;
  action?: ReactNode;
  sub?: ReactNode;
  as?: "h2" | "h3";
}) {
  return (
    <div className="mb-4 flex items-start justify-between gap-4">
      <div className="min-w-0">
        <H className="text-h3 font-semibold text-ink">{title}</H>
        {sub && <p className="mt-1 text-sm text-ink-muted">{sub}</p>}
      </div>
      {action}
    </div>
  );
}
