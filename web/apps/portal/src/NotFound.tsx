import { Icon } from "@sangama/ds";
import { Link } from "react-router-dom";
import { Logo } from "./Shell";

export function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-cream px-6 text-center">
      <Logo tone="dark" />
      <h1 className="m-0 font-display text-4xl font-bold">This page does not exist</h1>
      <p className="m-0 max-w-md text-navy-soft">The link may be old, or the order may belong to another account.</p>
      <Link
        to="/"
        className="inline-flex min-h-12 items-center gap-2 rounded-[var(--radius-control)] bg-navy px-6 font-semibold text-cream no-underline"
      >
        <Icon name="back" /> Back to SANGAMA
      </Link>
    </div>
  );
}
