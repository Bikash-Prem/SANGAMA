import { Navigate } from "react-router-dom";
import { useSession } from "../auth/session";
import ShopHome from "../screens/shop/Home";

/** In the Android app "/" is the shop for buyers and visitors; staff and makers open their own workspace. */
export default function NativeStart() {
  const provider = useSession((s) => s.provider);
  if (provider && provider.role !== "buyer") return <Navigate to={`/${provider.role}`} replace />;
  return <ShopHome />;
}
