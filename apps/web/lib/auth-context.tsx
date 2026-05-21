"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import { apiFetch } from "./api";
import type { User, OrgOnboardRequest } from "./types";

// ─── Types ────────────────────────────────────────────────────────────────────

interface AuthState {
  user: User | null;
  loading: boolean;
}

interface AuthContextValue extends AuthState {
  /** Reload /auth/me from the server */
  refresh: () => Promise<void>;
  /** Login with email + password; sets HttpOnly cookies */
  login: (email: string, password: string) => Promise<void>;
  /** Logout; clears HttpOnly cookies */
  logout: () => Promise<void>;
  /** Onboard a new org + admin user */
  onboard: (data: OrgOnboardRequest) => Promise<void>;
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
    <AuthContext.Provider value={{ user, loading, refresh, login, logout, onboard }}>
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
