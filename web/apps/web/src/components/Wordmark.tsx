import { Link } from "react-router-dom";

export function Wordmark({ to = "/" }: { to?: string }) {
  return (
    <Link to={to} className="flex items-center gap-2 rounded-sm text-brand" aria-label="SANGAMA home">
      <svg aria-hidden viewBox="0 0 32 32" className="size-7">
        <rect width="32" height="32" rx="8" className="fill-brand" />
        <g fill="none" className="stroke-on-brand" strokeWidth="2">
          <circle cx="16" cy="16" r="5" />
          <circle cx="16" cy="16" r="9" opacity=".6" />
        </g>
      </svg>
      <span className="font-display text-[22px] font-semibold tracking-tight">SANGAMA</span>
    </Link>
  );
}
