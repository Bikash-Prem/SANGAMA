import "@fontsource/baloo-tamma-2/400.css";
import "@fontsource/baloo-tamma-2/600.css";
import "@fontsource/baloo-tamma-2/700.css";
import "./styles.css";

import { I18nProvider, ToastProvider, getIdentity } from "@sangama/ds";
import { StrictMode, lazy, Suspense, useEffect, useState, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { dicts } from "./i18n";
import { Shell } from "./Shell";
import { Landing } from "./Landing";
import { NotFound } from "./NotFound";
import { SignIn } from "./SignIn";

// Each role's screens load on demand so a buyer never downloads the coordinator board.
const Orders = lazy(() => import("./buyer/Orders").then((m) => ({ default: m.Orders })));
const NewRequest = lazy(() => import("./buyer/NewRequest").then((m) => ({ default: m.NewRequest })));
const OrderView = lazy(() => import("./buyer/OrderView").then((m) => ({ default: m.OrderView })));
const Board = lazy(() => import("./coordinator/Board").then((m) => ({ default: m.Board })));
const OrderDesk = lazy(() => import("./coordinator/OrderDesk").then((m) => ({ default: m.OrderDesk })));
const Quality = lazy(() => import("./coordinator/Quality").then((m) => ({ default: m.Quality })));
const Directory = lazy(() => import("./coordinator/Quality").then((m) => ({ default: m.Directory })));
const Admin = lazy(() => import("./admin/Admin").then((m) => ({ default: m.Admin })));

function Guard({ roles, children }: { roles: string[]; children: ReactNode }) {
  const id = getIdentity();
  if (!id) return <Navigate to="/signin" replace />;
  if (!roles.includes(id.role)) return <Navigate to="/signin" replace />;
  return <>{children}</>;
}

function App() {
  const [meta, setMeta] = useState<{ dev_sign_in: boolean; synthetic_data: boolean } | null>(null);
  useEffect(() => {
    fetch("/v1/meta")
      .then((r) => r.json())
      .then(setMeta)
      .catch(() => setMeta({ dev_sign_in: false, synthetic_data: false }));
  }, []);
  return (
    <I18nProvider dicts={dicts} initial="en">
      <ToastProvider>
        <BrowserRouter>
          <Shell synthetic={!!meta?.synthetic_data}>
            <Suspense
              fallback={
                <p role="status" className="p-8">
                  Loading
                </p>
              }
            >
              <Routes>
                <Route path="/signin" element={<SignIn devSignIn={!!meta?.dev_sign_in} synthetic={!!meta?.synthetic_data} />} />
                <Route
                  path="/buyer"
                  element={
                    <Guard roles={["buyer"]}>
                      <Orders />
                    </Guard>
                  }
                />
                <Route
                  path="/buyer/new"
                  element={
                    <Guard roles={["buyer"]}>
                      <NewRequest />
                    </Guard>
                  }
                />
                <Route
                  path="/buyer/orders/:id"
                  element={
                    <Guard roles={["buyer"]}>
                      <OrderView />
                    </Guard>
                  }
                />
                <Route
                  path="/coordinator"
                  element={
                    <Guard roles={["coordinator", "admin"]}>
                      <Board />
                    </Guard>
                  }
                />
                <Route
                  path="/coordinator/orders/:id"
                  element={
                    <Guard roles={["coordinator", "admin"]}>
                      <OrderDesk />
                    </Guard>
                  }
                />
                <Route
                  path="/coordinator/quality"
                  element={
                    <Guard roles={["coordinator"]}>
                      <Quality />
                    </Guard>
                  }
                />
                <Route
                  path="/coordinator/makers"
                  element={
                    <Guard roles={["coordinator", "admin"]}>
                      <Directory />
                    </Guard>
                  }
                />
                <Route
                  path="/admin"
                  element={
                    <Guard roles={["admin"]}>
                      <Admin />
                    </Guard>
                  }
                />
                <Route path="/" element={<Landing />} />
                <Route path="*" element={<NotFound />} />
              </Routes>
            </Suspense>
          </Shell>
        </BrowserRouter>
      </ToastProvider>
    </I18nProvider>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
