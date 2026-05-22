"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { apiFetch } from "@/lib/api";
import { AppSidebar } from "@/components/AppSidebar";
import { AppTopbar } from "@/components/AppTopbar";
import { TrialBanner } from "@/components/ui/TrialBanner";
import type { Org } from "@/lib/types";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [org, setOrg] = useState<Org | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Redirect unauthenticated users to /login
  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  // Load org data once user is available
  useEffect(() => {
    if (user) {
      apiFetch<Org>("/api/org")
        .then(setOrg)
        .catch(() => null);
    }
  }, [user]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="w-8 h-8 border-4 border-[#2E86C1] border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-gray-500 text-sm">Wird geladen …</p>
        </div>
      </div>
    );
  }

  if (!user) {
    // Will redirect; render nothing
    return null;
  }

  return (
    <div className="flex min-h-screen bg-gray-50">
      <AppSidebar
        user={user}
        mobileOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />
      <div className="flex-1 flex flex-col min-w-0">
        <AppTopbar
          org={org}
          user={user}
          onMenuOpen={() => setSidebarOpen(true)}
          menuOpen={sidebarOpen}
        />
        <TrialBanner org={org} />
        <main className="flex-1 p-4 sm:p-6 overflow-auto">{children}</main>
      </div>
    </div>
  );
}
