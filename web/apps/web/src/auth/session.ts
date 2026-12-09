/**
 * Session store (Zustand is used only for session and the dev role switcher).
 * The AuthProvider interface lets dev header auth and OTP + JWT swap without touching screens.
 */
import { createStore, useStore } from "zustand";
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
  | { kind: "dev"; role: Role; actorId: string }
  | { kind: "otp"; role: Role; actorId: string; accessToken: string; refreshToken: string };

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

export class OtpAuthProvider implements AuthProvider {
  readonly kind = "otp" as const;
  constructor(
    readonly role: Role,
    readonly actorId: string,
    private accessToken: string,
    private refreshToken: string,
    private readonly base: string,
  ) {}
  headers(): Record<string, string> {
    return { Authorization: `Bearer ${this.accessToken}` };
  }
  async refresh() {
    try {
      const res = await fetch(`${this.base}/v1/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: this.refreshToken }),
        credentials: "include",
      });
      if (!res.ok) return false;
      const t = (await res.json()) as { access_token: string; refresh_token: string };
      this.accessToken = t.access_token;
      this.refreshToken = t.refresh_token;
      saveStored(this.persist());
      return true;
    } catch {
      return false;
    }
  }
  persist(): StoredSession {
    return { kind: "otp", role: this.role, actorId: this.actorId, accessToken: this.accessToken, refreshToken: this.refreshToken };
  }
}

const KEY = "sangama.session";

/**
 * The web keeps the session per tab (sessionStorage). The Android app keeps it across launches
 * (WebView localStorage is private to the app), so makers are not signed out every time.
 */
function store(): Storage {
  return isNative ? localStorage : sessionStorage;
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
};

export const session = createStore<SessionState>((set) => ({
  provider: loadStored(),
  signIn(p) {
    saveStored(p.persist());
    set({ provider: p });
  },
  signOut() {
    saveStored(null);
    set({ provider: null });
  },
}));

export function useSession<T>(sel: (s: SessionState) => T): T {
  return useStore(session, sel);
}

export function homeFor(role: Role): string {
  return `/${role}`;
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
