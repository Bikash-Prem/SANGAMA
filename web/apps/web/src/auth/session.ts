/**
 * Session store (Zustand is used only for session and the dev role switcher).
 * The AuthProvider interface lets dev header auth and OTP + JWT swap without touching screens.
 */
import { createStore, useStore } from "zustand";
import { queryClient } from "../api/query";
import { isNative } from "../native/platform";

export type Role = "buyer" | "maker" | "coordinator" | "admin";
export const ROLES: Role[] = ["buyer", "maker", "coordinator", "admin"];

export interface AuthProvider {
  readonly kind: "dev" | "otp";
  readonly role: Role;
  readonly actorId: string;
  /** Headers added to every API request. */
  headers(): Record<string, string>;
  /** Try to renew credentials after a 401. Resolves true when a retry may succeed. */
  refresh(): Promise<boolean>;
  /** Serialisable form so a reload keeps the session. */
  persist(): StoredSession;
}

export type StoredSession =
  { kind: "dev"; role: Role; actorId: string } | { kind: "otp"; role: Role; actorId: string; accessToken: string; refreshToken: string };

export const DEV_AUTH_ENABLED = import.meta.env.VITE_ENABLE_DEV_AUTH === "true";

/** Default synthetic actors that exist in the dev server and the demo seed. */
export const DEV_ACTORS: Record<Role, string> = {
  buyer: "buyer1",
  maker: "maker1",
  coordinator: "coord1",
  admin: "admin1",
};

export class DevAuthProvider implements AuthProvider {
  readonly kind = "dev" as const;
  constructor(
    readonly role: Role,
    readonly actorId: string,
  ) {}
  headers() {
    return { "X-Role": this.role, "X-Actor-Id": this.actorId };
  }
  async refresh() {
    return false;
  }
  persist(): StoredSession {
    return { kind: "dev", role: this.role, actorId: this.actorId };
  }
}

const csrfToken = () => /(?:^|;\s*)sangama_csrf=([^;]+)/.exec(document.cookie)?.[1] ?? "";

/** One renewal at a time across tabs, so two tabs never present the same token together. */
function withRefreshLock<T>(run: () => Promise<T>): Promise<T> {
  const locks = typeof navigator === "undefined" ? undefined : navigator.locks;
  return locks ? (locks.request("sangama.refresh", run) as Promise<T>) : run();
}

export class OtpAuthProvider implements AuthProvider {
  readonly kind = "otp" as const;
  private renewing: Promise<boolean> | null = null;
  constructor(
    readonly role: Role,
    readonly actorId: string,
    private accessToken: string,
    private refreshToken: string,
    private readonly base: string,
  ) {}
  /** Same-origin web keeps the refresh token in the server's httpOnly cookie, never in storage. */
  private get useCookie() {
    return !isNative && this.base === "";
  }
  private post(path: string) {
    return fetch(`${this.base}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(this.useCookie ? { "X-CSRF-Token": csrfToken() } : {}) },
      body: JSON.stringify(this.useCookie ? {} : { refresh_token: this.refreshToken }),
      credentials: "include",
      keepalive: true,
    });
  }
  headers(): Record<string, string> {
    return { Authorization: `Bearer ${this.accessToken}` };
  }
  /** Requests that fail together share one renewal: reusing a refresh token revokes the login. */
  refresh() {
    this.renewing ??= withRefreshLock(() => this.renew()).finally(() => {
      this.renewing = null;
    });
    return this.renewing;
  }
  private async renew() {
    try {
      const res = await this.post("/v1/auth/refresh");
      // Only a clear "no" ends the session. A sleeping or restarting server does not.
      if (res.status === 401 || res.status === 403) {
        if (session.getState().provider === this) session.getState().forget();
        return false;
      }
      if (!res.ok) return false;
      const t = (await res.json()) as { access_token: string; refresh_token: string };
      this.accessToken = t.access_token;
      this.refreshToken = t.refresh_token;
      if (session.getState().provider === this) saveStored(this.persist());
      return true;
    } catch {
      return false;
    }
  }
  async end() {
    try {
      await this.post("/v1/auth/logout");
    } catch {
      /* offline: the local session is cleared anyway */
    }
  }
  persist(): StoredSession {
    const refreshToken = this.useCookie ? "" : this.refreshToken;
    return { kind: "otp", role: this.role, actorId: this.actorId, accessToken: this.accessToken, refreshToken };
  }
}

const KEY = "sangama.session";

/** localStorage, so a reload, a new tab or reopening the installed app stays signed in. */
function store(): Storage {
  return localStorage;
}

function saveStored(s: StoredSession | null) {
  try {
    if (s) store().setItem(KEY, JSON.stringify(s));
    else store().removeItem(KEY);
  } catch {
    /* storage unavailable (private mode): session lives in memory only */
  }
}

function loadStored(): AuthProvider | null {
  try {
    const raw = store().getItem(KEY);
    if (!raw) return null;
    const s = JSON.parse(raw) as StoredSession;
    if (s.kind === "dev") return DEV_AUTH_ENABLED ? new DevAuthProvider(s.role, s.actorId) : null;
    const base = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";
    return new OtpAuthProvider(s.role, s.actorId, s.accessToken, s.refreshToken, base);
  } catch {
    return null;
  }
}

type SessionState = {
  provider: AuthProvider | null;
  signIn(p: AuthProvider): void;
  signOut(): void;
  /** Drop the local session only (the server has already rejected it). */
  forget(): void;
};

export const session = createStore<SessionState>((set, get) => ({
  provider: loadStored(),
  signIn(p) {
    saveStored(p.persist());
    set({ provider: p });
  },
  signOut() {
    const p = get().provider;
    if (p instanceof OtpAuthProvider) void p.end();
    get().forget();
  },
  forget() {
    saveStored(null);
    queryClient.clear(); // the next person on this device must not see cached data
    set({ provider: null });
  },
}));

// Signing in or out in one tab applies to the others.
if (typeof window !== "undefined") {
  window.addEventListener("storage", (e) => {
    if (e.key !== KEY) return;
    const next = loadStored();
    const now = session.getState().provider;
    if (next?.actorId === now?.actorId && next?.role === now?.role) return;
    queryClient.clear();
    session.setState({ provider: next });
  });
}

export function useSession<T>(sel: (s: SessionState) => T): T {
  return useStore(session, sel);
}

export function homeFor(role: Role): string {
  return role === "buyer" ? "/" : `/${role}`; // buyers land in the shop
}

/** Decode the role/subject from a JWT without verifying it (the server verifies). */
export function claimsOf(token: string): { sub?: string; role?: string; maker_id?: string | null } {
  try {
    const part = token.split(".")[1] ?? "";
    return JSON.parse(atob(part.replace(/-/g, "+").replace(/_/g, "/"))) as { sub?: string; role?: string; maker_id?: string | null };
  } catch {
    return {};
  }
}
