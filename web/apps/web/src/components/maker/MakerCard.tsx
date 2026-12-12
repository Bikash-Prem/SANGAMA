import type { ReactNode } from "react";
import { ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";
import { cn } from "../../lib/cn";

const cls =
  "flex min-h-[72px] w-full items-center gap-4 rounded-lg border border-line bg-surface p-4 text-left shadow-sm transition-colors duration-150 active:bg-brand-soft";

function Inner({ icon, label, sub }: { icon: ReactNode; label: ReactNode; sub?: ReactNode }) {
  return (
    <>
      <span aria-hidden className="grid size-12 shrink-0 place-items-center rounded-full bg-brand-soft text-brand [&_svg]:size-8">
        {icon}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block text-[18px] font-semibold text-ink">{label}</span>
        {sub && <span className="block text-sm text-ink-muted">{sub}</span>}
      </span>
      <ChevronRight aria-hidden className="size-6 text-ink-muted" />
    </>
  );
}

export function MakerCard({
  icon,
  label,
  sub,
  to,
  href,
  onClick,
  className,
}: {
  icon: ReactNode;
  label: ReactNode;
  sub?: ReactNode;
  to?: string;
  href?: string;
  onClick?: () => void;
  className?: string;
}) {
  if (to)
    return (
      <Link to={to} className={cn(cls, className)}>
        <Inner icon={icon} label={label} sub={sub} />
      </Link>
    );
  if (href)
    return (
      <a href={href} className={cn(cls, className)}>
        <Inner icon={icon} label={label} sub={sub} />
      </a>
    );
  return (
    <button type="button" onClick={onClick} className={cn(cls, className)}>
      <Inner icon={icon} label={label} sub={sub} />
    </button>
  );
}
