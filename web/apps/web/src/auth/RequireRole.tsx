import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { homeFor, useSession, type Role } from "./session";

/** Renders children only for the given roles; otherwise sends the user to sign in or their own home. */
export function RequireRole({ roles, children }: { roles: Role[]; children: ReactNode }) {
  const provider = useSession((s) => s.provider);
  const loc = useLocation();
  if (!provider) return <Navigate to={`/signin?next=${encodeURIComponent(loc.pathname + loc.search)}`} replace />;
  if (!roles.includes(provider.role)) return <Navigate to={homeFor(provider.role)} replace />;
  return <>{children}</>;
}
