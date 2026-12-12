import { cn } from "../lib/cn";

const base =
  "relative overflow-hidden bg-surface-sunken before:absolute before:inset-0 before:animate-shimmer before:bg-[linear-gradient(90deg,transparent,rgb(255_255_255/.6),transparent)] before:bg-[length:200%_100%] motion-reduce:before:hidden";

export function Skeleton({
  className,
  shape = "line",
}: {
  className?: string;
  shape?: "line" | "title" | "stat" | "circle" | "bar" | "block";
}) {
  const s = {
    line: "h-4 w-full rounded-sm",
    title: "h-7 w-1/2 rounded-sm",
    stat: "h-10 w-30 rounded-sm",
    circle: "size-8 rounded-full",
    bar: "h-3 w-full rounded-full",
    block: "rounded-lg",
  }[shape];
  return <div aria-hidden className={cn(base, s, className)} />;
}

/** A loading region: shaped children + an announcement for screen readers. */
export function Loading({ label, children, className }: { label: string; children: React.ReactNode; className?: string }) {
  return (
    <div aria-busy="true" className={className}>
      <span className="sr-only" role="status">
        {label}
      </span>
      {children}
    </div>
  );
}

export function CardSkeleton({ lines = 3, className }: { lines?: number; className?: string }) {
  return (
    <div className={cn("rounded-lg border border-line bg-surface p-6 shadow-sm", className)}>
      <Skeleton shape="title" />
      <div className="mt-5 space-y-3">
        {Array.from({ length: lines }, (_, i) => (
          <Skeleton key={i} className={["w-full", "w-4/5", "w-3/5"][i % 3]} />
        ))}
      </div>
    </div>
  );
}
