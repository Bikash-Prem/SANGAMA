import { lazy, Suspense, type ReactNode } from "react";

/**
 * Tooltip for controls that explain themselves (e.g. a disabled button's reason). Radix and
 * floating-ui load only when a tooltip with content first renders, which keeps them out of every
 * route's first load (the maker phone budget). Until then the child renders unchanged; the reason
 * is already exposed to assistive tech through aria-describedby on the control.
 */
const TooltipImpl = lazy(() => import("./TooltipImpl"));

export function Tooltip({
  content,
  children,
  side = "top",
}: {
  content: ReactNode;
  children: ReactNode;
  side?: "top" | "bottom" | "left" | "right";
}) {
  if (!content) return <>{children}</>;
  return (
    <Suspense fallback={children}>
      <TooltipImpl content={content} side={side}>
        {children}
      </TooltipImpl>
    </Suspense>
  );
}
