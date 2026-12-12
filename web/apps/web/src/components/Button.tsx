import { forwardRef, useId, type ButtonHTMLAttributes, type ReactNode } from "react";
import { Loader2 } from "lucide-react";
import { cn } from "../lib/cn";
import { Tooltip } from "./Tooltip";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
export type ButtonSize = "sm" | "md" | "lg" | "maker";

const variants: Record<ButtonVariant, string> = {
  primary: "bg-brand text-on-brand hover:bg-brand-hover",
  secondary: "bg-surface text-brand border border-line-strong hover:bg-brand-soft",
  ghost: "bg-transparent text-ink hover:bg-surface-sunken",
  danger: "bg-danger text-on-danger hover:bg-danger-hover",
};
const sizes: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-sm relative after:absolute after:-inset-y-1.5 after:inset-x-0 after:content-['']",
  md: "h-11 px-4 text-body",
  lg: "h-13 px-6 text-body",
  maker: "h-16 w-full px-6 text-[18px]",
};

export type ButtonProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "disabled"> & {
  variant?: ButtonVariant;
  size?: ButtonSize;
  icon?: ReactNode;
  trailingIcon?: ReactNode;
  /** Shows a spinner, swaps the label to `pendingLabel`, ignores clicks. */
  pending?: boolean;
  pendingLabel?: string;
  /** Disabled with a reason: rendered as aria-disabled with a tooltip and aria-describedby. */
  disabledReason?: string | null;
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  {
    variant = "primary",
    size = "md",
    icon,
    trailingIcon,
    pending,
    pendingLabel,
    disabledReason,
    className,
    children,
    onClick,
    type = "button",
    ...rest
  },
  ref,
) {
  const reasonId = useId();
  const blocked = !!disabledReason || !!pending;
  const btn = (
    <button
      ref={ref}
      type={type}
      aria-disabled={blocked || undefined}
      aria-busy={pending || undefined}
      aria-describedby={disabledReason ? reasonId : rest["aria-describedby"]}
      onClick={(e) => {
        if (blocked) {
          e.preventDefault();
          return;
        }
        onClick?.(e);
      }}
      className={cn(
        "inline-flex select-none items-center justify-center gap-2 rounded-md font-semibold whitespace-nowrap",
        "transition-[background-color,color,border-color,transform] duration-150 ease-out active:translate-y-px motion-reduce:active:translate-y-0",
        variants[variant],
        sizes[size],
        disabledReason && "cursor-not-allowed border border-line bg-surface-sunken text-ink-disabled hover:bg-surface-sunken",
        pending && "cursor-progress",
        className,
      )}
      {...rest}
    >
      {pending ? <Loader2 aria-hidden className="size-4 animate-spin" /> : icon}
      <span>{pending && pendingLabel ? pendingLabel : children}</span>
      {!pending && trailingIcon}
      {disabledReason && (
        <span id={reasonId} className="sr-only">
          {disabledReason}
        </span>
      )}
    </button>
  );
  return disabledReason ? <Tooltip content={disabledReason}>{btn}</Tooltip> : btn;
});

export const IconButton = forwardRef<
  HTMLButtonElement,
  Omit<ButtonProps, "children" | "icon"> & { label: string; icon: ReactNode; tooltip?: boolean }
>(function IconButton({ label, icon, size = "md", variant = "ghost", className, tooltip = true, ...rest }, ref) {
  const dims = size === "sm" ? "size-8 px-0" : size === "lg" ? "size-13 px-0" : size === "maker" ? "size-16 w-16 px-0" : "size-11 px-0";
  const b = (
    <Button ref={ref} aria-label={label} variant={variant} size={size} icon={icon} className={cn(dims, className)} {...rest}>
      {null}
    </Button>
  );
  return tooltip && !rest.disabledReason ? <Tooltip content={label}>{b}</Tooltip> : b;
});
