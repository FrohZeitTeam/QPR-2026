"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { apiFetch } from "@/lib/api";
import { AppSidebar } from "@/components/AppSidebar";
import { AppTopbar } from "@/components/AppTopbar";
import { TrialBanner } from "@/components/ui/TrialBanner";
import { Spinner } from "@/components/ui";
import { OnboardingCoach } from "@/components/onboarding/OnboardingCoach";
import { ChatFab } from "@/components/ChatFab";
import { TutorialProvider, useTutorial } from "@/components/tutorial/TutorialWizard";
import type { Org } from "@/lib/types";

/**
 * Coach nur zeigen, wenn das Tutorial (Use-Case-Modal/Tour) NICHT aktiv ist —
 * sonst laufen zwei Onboarding-Systeme übereinander (R15 „Onboarding-Sandwich").
 */
function CoachWhenTutorialIdle(props: {
  dismissed: boolean;
  onDismissed: () => void;
}) {
  const { phase } = useTutorial();
  if (phase !== "hidden") return null;
  return <OnboardingCoach {...props} />;
}

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, refresh } = useAuth();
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
        <div className="flex flex-col items-center gap-3 text-gray-500">
          <Spinner size={32} className="text-cta" />
          <p className="text-sm">Wird geladen …</p>
        </div>
      </div>
    );
  }

  if (!user) {
    // Will redirect; render nothing
    return null;
  }

  return (
    <TutorialProvider>
    <div className="flex min-h-screen bg-gray-50">
      {/* Skip-Link (WCAG 2.4.1 Bypass Blocks) — sichtbar bei Tastatur-Fokus */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:top-2 focus:left-2 focus:rounded-md focus:bg-cta focus:px-4 focus:py-2 focus:text-white focus:shadow-lg"
      >
        Zum Hauptinhalt springen
      </a>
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
        <main id="main-content" tabIndex={-1} className="flex-1 overflow-auto p-4 sm:p-6 lg:p-8 focus:outline-none">
          <div className="page-container">{children}</div>
        </main>
      </div>

      {/* Onboarding-Coach (#232) — einmaliger Walkthrough nach erstem Login.
          Backend-Flag entscheidet Anzeige; nach „Nicht mehr zeigen"/Abschluss
          wird der User per refresh() neu geladen, sodass das Flag stabil ist.
          Pausiert, solange das Tutorial-Modal/-Tour aktiv ist. */}
      <CoachWhenTutorialIdle
        dismissed={user.onboarding_coach_dismissed === true}
        onDismissed={() => {
          void refresh();
        }}
      />

      {/* QM-Chat als schwebender Begleiter (UI/UX-Plan §2) */}
      <ChatFab />
    </div>
    </TutorialProvider>
  );
}
