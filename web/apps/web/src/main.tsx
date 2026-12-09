import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import "./styles/fonts";
import "./styles/index.css";
import "./i18n";
import { queryClient } from "./api/query";
import { App } from "./App";
import { TooltipProvider } from "./components/Tooltip";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { isNative } from "./native/platform";

if (isNative) {
  document.documentElement.classList.add("cap-native");
  // A missing native plugin must never block the app: the web UI works without the shell extras.
  import("./native/bootstrap")
    .then((m) => m.startNative())
    .catch((e: unknown) => console.warn("Native shell setup incomplete", e));
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <TooltipProvider delayDuration={400}>
          <ErrorBoundary>
            <App />
          </ErrorBoundary>
        </TooltipProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
