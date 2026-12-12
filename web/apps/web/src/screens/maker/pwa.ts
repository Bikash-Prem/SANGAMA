import { useEffect } from "react";
import { registerApp } from "../../lib/registerApp";

/** The maker route turns the service worker on, so her screens keep working offline. */
export function useMakerPwa() {
  useEffect(registerApp, []);
}
