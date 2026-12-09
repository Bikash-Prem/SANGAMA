import type { ButtonHTMLAttributes, ReactNode } from "react";

type Variant = "primary" | "secondary" | "quiet" | "danger";

export type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  size?: "default" | "maker";
  busy?: boolean;
  icon?: ReactNode;
};

const variants: Record<Variant, string> = {
  primary: "bg-rust text-cream hover:bg-rust-deep",
  secondary: "bg-transparent text-navy ring-2 ring-inset ring-navy hover:bg-cream-deep",
  quiet: "bg-transparent text-navy underline underline-offset-4 hover:bg-cream-deep",
  danger: "bg-navy text-cream hover:bg-navy-soft",
};

/** Every button is at least 48px tall; maker size is 72px with a large label. */
export function Button({ variant = "primary", size = "default", busy, icon, children, disabled, className = "", ...rest }: ButtonProps) {
  const sizing = size === "maker" ? "min-h-[var(--size-touch-maker)] px-6 text-xl gap-3" : "min-h-[var(--size-touch)] px-5 text-base gap-2";
  return (
    <button
      {...rest}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      className={`inline-flex items-center justify-center rounded-[var(--radius-control)] font-semibold transition-colors duration-[var(--duration-quick)] disabled:cursor-not-allowed disabled:opacity-55 ${sizing} ${variants[variant]} ${className}`}
    >
      {icon ? (
        <span aria-hidden="true" className="shrink-0">
          {icon}
        </span>
      ) : null}
      <span>{busy ? "…" : children}</span>
    </button>
  );
}
