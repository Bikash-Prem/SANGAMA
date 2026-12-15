import { API_BASE } from "../api/client";

/** Seller photos are served by the API (/v1/...); the Android app must ask the server for them.
 * Starting-catalog photos ship with the app and stay relative. */
export function mediaUrl(src: string | null | undefined): string | undefined {
  if (!src) return undefined;
  return src.startsWith("/v1/") ? API_BASE + src : src;
}
