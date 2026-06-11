"use client";

/**
 * TutorialWizard — Top-Level-Orchestrator fuer das First-Run-Tutorial.
 *
 * Verantwortlich fuer:
 * - State-Machine `selector → tour → done`
 * - Server-Sync gegen `/api/me/tutorial-completion` (Initial-Status, Start,
 *   Abschluss, Skip)
 * - Provider fuer `useTutorial()`, damit beliebige UI-Stellen (z.B. der
 *   Topbar-Button "Tour wiederholen") das Tutorial erneut triggern koennen.
 *
 * Anzeige-Logik:
 * - Bei Mount wird der Completion-Status vom Backend geladen.
 * - completed === false  → Wizard automatisch oeffnen (phase=selector).
 * - completed === true   → Wizard bleibt zu, ausser ein manueller Trigger
 *   (Topbar-Button) ruft `openTutorial()` auf.
 *
 * Bewusst minimal-invasiv: keine Routes, kein globales Mounting nötig
 * ausserhalb des AppLayout. Ein einziger Provider an der Wurzel des
 * (app)-Layouts reicht.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useRouter } from "next/navigation";
import { apiFetch, getActiveOrgId } from "@/lib/api";
import { TUTORIAL_FLOWS, type UseCase } from "@/lib/tutorial-flows";
import { SpotlightTour } from "./SpotlightTour";
import { UseCaseSelector } from "./UseCaseSelector";

type Phase = "hidden" | "selector" | "tour" | "done";

// „Später erinnern" snoozed das Modal 7 Tage — persistiert pro Org, damit es
// nicht bei jedem Seitenwechsel/Reload erneut aufpoppt (R15 ×3 gemeldet).
const SNOOZE_DAYS = 7;

function snoozeKey(): string {
  return `tutorial_snooze_until_${getActiveOrgId() ?? "global"}`;
}

function isSnoozed(): boolean {
  if (typeof window === "undefined") return false;
  const raw = window.localStorage.getItem(snoozeKey());
  if (!raw) return false;
  const until = Number(raw);
  return Number.isFinite(until) && Date.now() < until;
}

function writeSnooze(): void {
  if (typeof window === "undefined") return;
  const until = Date.now() + SNOOZE_DAYS * 24 * 60 * 60 * 1000;
  window.localStorage.setItem(snoozeKey(), String(until));
}

interface TutorialContextValue {
  /** Manuell oeffnen (z.B. via Topbar-Button "Tour wiederholen"). */
  openTutorial: () => void;
  /** Aktuelle Phase — vor allem fuer Debug/Tests. */
  phase: Phase;
}

const TutorialContext = createContext<TutorialContextValue | null>(null);

interface TutorialCompletionResponse {
  completed: boolean;
  use_case: UseCase | null;
  completed_at: string | null;
}

interface TutorialProviderProps {
  children: ReactNode;
}

export function TutorialProvider({ children }: TutorialProviderProps) {
  const router = useRouter();
  const [phase, setPhase] = useState<Phase>("hidden");
  const [useCase, setUseCase] = useState<UseCase | null>(null);
  const [currentStep, setCurrentStep] = useState(0);
  // Schluesselt eine erneute Initialisierung (z.B. nach Reset). Verhindert,
  // dass der Wizard bei manuellem Re-Trigger den Status doppelt liest.
  const [manualTrigger, setManualTrigger] = useState(false);

  // Initial-Status vom Backend laden. Wir zeigen den Wizard automatisch,
  // wenn der User das Tutorial noch nicht abgeschlossen hat. Bei manuellem
  // Re-Trigger ueberspringen wir den Check und gehen direkt in den Selector.
  useEffect(() => {
    let cancelled = false;
    if (manualTrigger) return;
    // „Später erinnern" respektieren — innerhalb der Snooze-Frist gar nicht
    // erst den Status laden/anzeigen.
    if (isSnoozed()) return;
    apiFetch<TutorialCompletionResponse>("/api/me/tutorial-completion")
      .then((res) => {
        if (cancelled) return;
        if (!res.completed) setPhase("selector");
      })
      .catch(() => {
        // Stillschweigend ignorieren — z.B. wenn der Endpoint im Dev-Modus
        // (noch) nicht erreichbar ist. Wir wollen den App-Start nicht
        // blockieren, nur weil das Tutorial nicht laden konnte.
      });
    return () => {
      cancelled = true;
    };
  }, [manualTrigger]);

  const openTutorial = useCallback(() => {
    setUseCase(null);
    setCurrentStep(0);
    setManualTrigger(true);
    setPhase("selector");
  }, []);

  const handleSelect = useCallback(
    (uc: UseCase) => {
      setUseCase(uc);
      setCurrentStep(0);
      // ERST zur Flow-Route navigieren — die Tour-Targets leben dort. Ohne
      // diese Navigation fanden 4 von 5 Touren nie ein Target und markierten
      // sich still als abgeschlossen (R16-UX-P0).
      const flow = TUTORIAL_FLOWS[uc];
      if (flow?.route) router.push(flow.route);
      setPhase("tour");
      // Mark started: Backend bekommt completed=false + use_case (auch wenn
      // das Backend den use_case im Reset-Pfad nicht persistiert, dokumentieren
      // wir damit den Start im Audit-Log).
      void apiFetch("/api/me/tutorial-completion", {
        method: "PUT",
        body: JSON.stringify({ use_case: uc, completed: false }),
      }).catch(() => {
        // Best-effort — UI-Flow geht weiter, auch wenn das Backend kurz weg ist.
      });
    },
    [router],
  );

  const handleSkip = useCallback(() => {
    writeSnooze();
    setPhase("hidden");
  }, []);

  const handleComplete = useCallback(() => {
    setPhase("done");
    if (!useCase) {
      setPhase("hidden");
      return;
    }
    void apiFetch("/api/me/tutorial-completion", {
      method: "PUT",
      body: JSON.stringify({ use_case: useCase, completed: true }),
    })
      .catch(() => {
        // Best-effort: lokal weiter, der Status wird beim naechsten Login
        // korrigiert.
      })
      .finally(() => {
        setPhase("hidden");
      });
  }, [useCase]);

  const tourSteps = useMemo(() => {
    if (!useCase) return [];
    return TUTORIAL_FLOWS[useCase].steps.map((s) => ({
      target_selector: s.target_selector,
      title: s.title,
      body: s.body,
      position: s.position ?? "bottom",
      route: s.route,
    }));
  }, [useCase]);

  const handleNavigate = useCallback(
    (route: string) => {
      router.push(route);
    },
    [router],
  );

  const ctxValue = useMemo<TutorialContextValue>(
    () => ({ openTutorial, phase }),
    [openTutorial, phase],
  );

  return (
    <TutorialContext.Provider value={ctxValue}>
      {children}
      {phase === "selector" && (
        <div
          role="presentation"
          className="fixed inset-0 z-40 flex items-center justify-center bg-black/40 px-4 py-8 overflow-y-auto"
        >
          <UseCaseSelector
            onSelect={handleSelect}
            onSkip={handleSkip}
            selected={useCase}
          />
        </div>
      )}
      {phase === "tour" && tourSteps.length > 0 && (
        <SpotlightTour
          steps={tourSteps}
          currentStep={currentStep}
          onNext={() =>
            setCurrentStep((s) => Math.min(s + 1, tourSteps.length - 1))
          }
          onPrev={() => setCurrentStep((s) => Math.max(s - 1, 0))}
          onSkip={handleSkip}
          onComplete={handleComplete}
          onNavigate={handleNavigate}
        />
      )}
    </TutorialContext.Provider>
  );
}

/**
 * Hook fuer Konsumenten (z.B. Topbar-Button). Wirft, wenn ausserhalb des
 * Providers gerufen — das ist Absicht: das Tutorial soll nur dort
 * ansprechbar sein, wo der Provider hochgezogen wurde.
 */
export function useTutorial(): TutorialContextValue {
  const ctx = useContext(TutorialContext);
  if (!ctx) {
    throw new Error("useTutorial must be used within <TutorialProvider>");
  }
  return ctx;
}

export default TutorialProvider;
