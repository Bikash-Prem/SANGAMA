import { Navigate } from "react-router-dom";
import { useSession } from "../auth/session";

/** In the Android app "/" opens the signed-in role's home, or sign-in. The marketing page stays web-only. */
export default function NativeStart() {
  const provider = useSession((s) => s.provider);
  return <Navigate to={provider ? `/${provider.role}` : "/signin"} replace />;
}
