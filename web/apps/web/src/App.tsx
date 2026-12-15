import { lazy, Suspense, useEffect, type ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { RequireRole } from "./auth/RequireRole";
import { RouteFallback } from "./components/RouteFallback";
import { ConnectionBanner } from "./components/ConnectionBanner";
import { Toaster } from "./components/Toaster";
import { isNative } from "./native/platform";
import { DEV_AUTH_ENABLED } from "./auth/session";

const Landing = lazy(() => import("./screens/landing"));
const SignIn = lazy(() => import("./screens/signin"));
const BuyerHome = lazy(() => import("./screens/buyer-wizard/BuyerHome"));
const BuyerWizard = lazy(() => import("./screens/buyer-wizard"));
const Tracker = lazy(() => import("./screens/tracker"));
const Maker = lazy(() => import("./screens/maker"));
const StaffRadio = lazy(() => import("./screens/radio"));
const StaffAgreement = lazy(() => import("./screens/orderMandate").then((m) => ({ default: m.StaffAgreement })));
const Kanban = lazy(() => import("./screens/kanban"));
const Passport = lazy(() => import("./screens/passport"));
const PrivacyPolicy = lazy(() => import("./screens/privacy"));
const Admin = lazy(() => import("./screens/admin"));
const Demo = lazy(() => import("./screens/demo"));
const NotFound = lazy(() => import("./screens/notfound"));
const NativeStart = lazy(() => import("./native/NativeStart"));
const ShopHome = lazy(() => import("./screens/shop/Home"));
const ShopSearch = lazy(() => import("./screens/shop/Search"));
const ProductPage = lazy(() => import("./screens/shop/ProductPage"));
const CartPage = lazy(() => import("./screens/shop/Cart"));
const Checkout = lazy(() => import("./screens/shop/Checkout"));
const ShopOrders = lazy(() => import("./screens/shop/Orders"));
const ShopOrderDetail = lazy(() => import("./screens/shop/OrderDetail"));
const Account = lazy(() => import("./screens/shop/Account"));
const Custom = lazy(() => import("./screens/shop/Custom"));
const StaffOrders = lazy(() => import("./screens/shop/StaffOrders"));
const Seller = lazy(() => import("./screens/seller"));
const SellExplainer = lazy(() => import("./screens/sell/Explainer"));
const SellApply = lazy(() => import("./screens/sell/Apply"));
const SellShop = lazy(() => import("./screens/sell/Shop"));
const ReviewModeration = lazy(() => import("./screens/reviews/Moderation"));
const SellListingForm = lazy(() => import("./screens/sell/ListingForm"));
const SellStaff = lazy(() => import("./screens/sell/Staff"));
const SellAdmin = lazy(() => import("./screens/sell/AdminSellers"));
const Notifications = lazy(() => import("./screens/sell/Notifications"));

const buyer = (el: ReactNode) => <RequireRole roles={["buyer"]}>{el}</RequireRole>;

/** Move focus to the main landmark on navigation so screen readers announce the new page. */
function FocusOnNavigate() {
  const { pathname } = useLocation();
  useEffect(() => {
    const main = document.getElementById("main");
    if (main) main.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

export function App() {
  return (
    <>
      <FocusOnNavigate />
      <Suspense fallback={<RouteFallback />}>
        <Routes>
          <Route path="/" element={isNative ? <NativeStart /> : <ShopHome />} />
          <Route path="/about" element={<Landing />} />
          <Route path="/search" element={<ShopSearch />} />
          <Route path="/item/:productId" element={<ProductPage />} />
          <Route path="/cart" element={<CartPage />} />
          <Route path="/custom" element={<Custom />} />
          <Route path="/account" element={<Account />} />
          <Route path="/checkout" element={buyer(<Checkout />)} />
          <Route path="/orders" element={buyer(<ShopOrders />)} />
          <Route path="/orders/:orderId" element={buyer(<ShopOrderDetail />)} />
          <Route path="/custom/new" element={buyer(<BuyerWizard />)} />
          <Route path="/signin" element={<SignIn />} />
          <Route path="/privacy" element={<PrivacyPolicy />} />
          <Route path="/passport/:passportId" element={<Passport />} />
          {/* The demo runner drives dev-only API routes; production builds do not ship it. */}
          {DEV_AUTH_ENABLED && <Route path="/demo" element={<Demo />} />}
          <Route
            path="/buyer"
            element={
              <RequireRole roles={["buyer"]}>
                <BuyerHome />
              </RequireRole>
            }
          />
          <Route
            path="/buyer/new"
            element={
              <RequireRole roles={["buyer"]}>
                <BuyerWizard />
              </RequireRole>
            }
          />
          <Route
            path="/buyer/orders/:orderId"
            element={
              <RequireRole roles={["buyer"]}>
                <Tracker />
              </RequireRole>
            }
          />
          <Route
            path="/maker/*"
            element={
              <RequireRole roles={["maker"]}>
                <Maker />
              </RequireRole>
            }
          />
          <Route
            path="/radio"
            element={
              <RequireRole roles={["coordinator", "admin"]}>
                <div data-surface="staff" className="mx-auto max-w-[720px] px-4 pb-10">
                  <main id="main" tabIndex={-1} className="outline-none">
                    <Suspense fallback={<RouteFallback />}>
                      <StaffRadio back="/coordinator" />
                    </Suspense>
                  </main>
                </div>
              </RequireRole>
            }
          />
          <Route
            path="/agreements/:id"
            element={
              <RequireRole roles={["coordinator", "admin"]}>
                <div data-surface="staff" className="mx-auto max-w-[720px] px-4 pb-10">
                  <main id="main" tabIndex={-1} className="outline-none">
                    <StaffAgreement />
                  </main>
                </div>
              </RequireRole>
            }
          />
          <Route
            path="/coordinator"
            element={
              <RequireRole roles={["coordinator"]}>
                <Kanban />
              </RequireRole>
            }
          />
          <Route path="/become-a-seller" element={<SellExplainer />} />
          <Route
            path="/seller/apply"
            element={
              <RequireRole roles={["buyer", "maker"]}>
                <SellApply />
              </RequireRole>
            }
          />
          <Route
            path="/seller/shop"
            element={
              <RequireRole roles={["maker"]}>
                <SellShop />
              </RequireRole>
            }
          />
          <Route
            path="/seller/listing/new"
            element={
              <RequireRole roles={["maker"]}>
                <SellListingForm />
              </RequireRole>
            }
          />
          <Route
            path="/coordinator/reviews"
            element={
              <RequireRole roles={["coordinator", "admin"]}>
                <ReviewModeration />
              </RequireRole>
            }
          />
          <Route
            path="/coordinator/sellers"
            element={
              <RequireRole roles={["coordinator"]}>
                <SellStaff />
              </RequireRole>
            }
          />
          <Route
            path="/admin/sellers"
            element={
              <RequireRole roles={["admin"]}>
                <SellAdmin />
              </RequireRole>
            }
          />
          <Route
            path="/notifications"
            element={
              <RequireRole roles={["buyer", "maker", "coordinator", "admin"]}>
                <Notifications />
              </RequireRole>
            }
          />
          <Route
            path="/sell"
            element={
              <RequireRole roles={["maker", "coordinator", "admin"]}>
                <Seller />
              </RequireRole>
            }
          />
          <Route
            path="/coordinator/shop"
            element={
              <RequireRole roles={["coordinator"]}>
                <StaffOrders />
              </RequireRole>
            }
          />
          <Route
            path="/coordinator/orders/:orderId"
            element={
              <RequireRole roles={["coordinator"]}>
                <Kanban />
              </RequireRole>
            }
          />
          <Route
            path="/admin/*"
            element={
              <RequireRole roles={["admin"]}>
                <Admin />
              </RequireRole>
            }
          />
          <Route path="/home" element={<Navigate to="/" replace />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
      <Toaster />
      <ConnectionBanner />
    </>
  );
}
