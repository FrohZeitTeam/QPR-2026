"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import { apiFetch } from "./api";
import type { User, OrgOnboardRequest, Pruefteil } from "./types";

// ─── Types ────────────────────────────────────────────────────────────────────

interface AuthState {
  user: User | null;
  loading: boolean;
}

/** Identität aus einem verifizierten Google-ID-Token (für das Onboarding). */
export interface GoogleIdentity {
  email: string;
  first_name: string;
  last_name: string;
}

/** Org-Registrierung via Google (kein Passwort; Identität aus dem ID-Token). */
export interface GoogleOnboardRequest {
  credential: string;
  org_name: string;
  pruefteil: Pruefteil;
  phone?: string | null;
  ik_number?: string | null;
  street?: string | null;
  postal_code?: string | null;
  city?: string | null;
  agb_accepted: boolean;
  avv_accepted: boolean;
}

interface AuthContextValue extends AuthState {
  /** Reload /auth/me from the server */
  refresh: () => Promise<void>;
  /** Login with email + password; sets HttpOnly cookies */
  login: (email: string, password: string) => Promise<void>;
  /**
   * Login per Google-ID-Token. Existiert ein Konto → eingeloggt (returns null).
   * Existiert keines → returns die Google-Identität fürs Onboarding.
   */
  loginWithGoogle: (credential: string) => Promise<GoogleIdentity | null>;
  /** Logout; clears HttpOnly cookies */
  logout: () => Promise<void>;
  /** Onboard a new org + admin user */
  onboard: (data: OrgOnboardRequest) => Promise<void>;
  /** Onboard a new org via Google (no password; org details from the form) */
  onboardWithGoogle: (data: GoogleOnboardRequest) => Promise<void>;
}

// ─── Context ──────────────────────────────────────────────────────────────────

const AuthContext = createContext<AuthContextValue | null>(null);

// ─── Provider ─────────────────────────────────────────────────────────────────

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const data = await apiFetch<{ user: User } | User>("/auth/me");
      // Backend returns {user: ...} shape from AuthResponse, or the user directly
      if (data && typeof data === "object" && "user" in data) {
        setUser((data as { user: User }).user);
      } else {
        setUser(data as User);
      }
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    refresh().finally(() => setLoading(false));
  }, [refresh]);

  const login = useCallback(async (email: string, password: string) => {
    const data = await apiFetch<{ user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setUser(data.user);
  }, []);

  const loginWithGoogle = useCallback(
    async (credential: string): Promise<GoogleIdentity | null> => {
      const data = await apiFetch<
        { user: User } | ({ needs_onboarding: true } & GoogleIdentity)
      >("/auth/google", {
        method: "POST",
        body: JSON.stringify({ credential }),
      });
      if ("needs_onboarding" in data) {
        return { email: data.email, first_name: data.first_name, last_name: data.last_name };
      }
      setUser(data.user);
      return null;
    },
    []
  );

  const onboardWithGoogle = useCallback(async (payload: GoogleOnboardRequest) => {
    const data = await apiFetch<{ user: User }>("/api/org/onboard-google", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setUser(data.user);
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } finally {
      setUser(null);
    }
  }, []);

  const onboard = useCallback(async (payload: OrgOnboardRequest) => {
    const data = await apiFetch<{ user: User }>("/api/org/onboard", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setUser(data.user);
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, loading, refresh, login, loginWithGoogle, logout, onboard, onboardWithGoogle }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// ─── Hook ─────────────────────────────────────────────────────────────────────

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside <AuthProvider>");
  }
  return ctx;
}
