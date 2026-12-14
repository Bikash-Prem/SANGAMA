import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import type { NavItem } from "../../components/AppShell";
import { cn } from "../../lib/cn";

/** Buyer top nav, shared by /buyer and /buyer/new. */
export function useBuyerNav(): NavItem[] {
  const { t } = useTranslation();
  return [
    { to: "/", label: t("buyer-wizard.nav.home"), end: true },
    { to: "/orders?tab=custom", label: t("buyer-wizard.nav.orders") },
    { to: "/custom/new", label: t("buyer-wizard.nav.new") },
  ];
}

/** Browser online/offline flag (the wizard has no offline queue: sends wait for the network). */
export function useOnline(): boolean {
  const [on, setOn] = useState(() => (typeof navigator === "undefined" ? true : navigator.onLine));
  useEffect(() => {
    const up = () => setOn(true);
    const down = () => setOn(false);
    window.addEventListener("online", up);
    window.addEventListener("offline", down);
    return () => {
      window.removeEventListener("online", up);
      window.removeEventListener("offline", down);
    };
  }, []);
  return on;
}

/** Navigation that looks like a primary/secondary Button but is a real link. */
export function LinkButton({
  to,
  children,
  icon,
  variant = "primary",
  className,
}: {
  to: string;
  children: ReactNode;
  icon?: ReactNode;
  variant?: "primary" | "secondary";
  className?: string;
}) {
  return (
    <Link
      to={to}
      className={cn(
        "inline-flex h-11 select-none items-center justify-center gap-2 rounded-md px-4 text-body font-semibold whitespace-nowrap",
        "transition-[background-color,color,transform] duration-150 ease-out active:translate-y-px motion-reduce:active:translate-y-0",
        variant === "primary"
          ? "bg-brand text-on-brand hover:bg-brand-hover"
          : "border border-line-strong bg-surface text-brand hover:bg-brand-soft",
        className,
      )}
    >
      {icon}
      <span>{children}</span>
    </Link>
  );
}

export function sentence(s: string | undefined): string {
  if (!s) return "";
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** "diameter_mm" -> "Diameter (mm)". */
export function attrLabel(key: string): string {
  const m = /^(.*)_(mm|m|cm|g|kg)$/.exec(key);
  const base = (m ? m[1] : key).replace(/_/g, " ");
  return sentence(base) + (m ? ` (${m[2]})` : "");
}

export function attrValue(v: unknown): string | null {
  if (v == null || v === "") return null;
  if (Array.isArray(v)) return v.map(String).join(", ");
  return String(v);
}
