"use client";

/**
 * UseCaseSelector — First-Run Tutorial-Einstieg.
 *
 * Fragt den/die Nutzer:in nach dem primären Anliegen und routet so direkt in
 * den passenden Flow (MD-Sprint, Laufende Compliance, KI-Chat, Vorlagen,
 * Komplett-Tour). Bewusst als grosse Card-Buttons gestaltet, damit die
 * Entscheidung auch auf Touch-Geräten zuverlässig getroffen werden kann.
 */

import { useState } from "react";

export type UseCase =
  | "md-prep"
  | "compliance-laufend"
  | "konkrete-frage"
  | "vorlagen"
  | "alles";

interface UseCaseOption {
  id: UseCase;
  icon: string;
  headline: string;
  sub: string;
}

const OPTIONS: UseCaseOption[] = [
  {
    id: "md-prep",
    icon: "🎯",
    headline: "Ich bereite mich auf eine MD-Prüfung vor",
    sub: "Express-MD-Sprint oder Readiness-Check",
  },
  {
    id: "compliance-laufend",
    icon: "📋",
    headline: "Ich will laufende Compliance organisieren",
    sub: "Pflichten-Cockpit + Profil",
  },
  {
    id: "konkrete-frage",
    icon: "❓",
    headline: "Ich habe eine konkrete Frage",
    sub: "KI-Chat",
  },
  {
    id: "vorlagen",
    icon: "📁",
    headline: "Ich will Vorlagen für meinen Dienst",
    sub: "Vorlagen-Bibliothek mit Generator",
  },
  {
    id: "alles",
    icon: "👥",
    headline: "Ich bin neu hier — bitte alles zeigen",
    sub: "Komplett-Tour",
  },
];

interface UseCaseSelectorProps {
  /** Wird nach Auswahl eines Use-Cases aufgerufen. */
  onSelect: (useCase: UseCase) => void;
  /** Wird bei „Später erinnern" aufgerufen. Optional. */
  onSkip?: () => void;
  /** Optional: vorausgewählter Use-Case (für kontrollierte Nutzung). */
  selected?: UseCase | null;
}

export function UseCaseSelector({
  onSelect,
  onSkip,
  selected: controlledSelected,
}: UseCaseSelectorProps) {
  const [internalSelected, setInternalSelected] = useState<UseCase | null>(null);
  const selected = controlledSelected ?? internalSelected;

  function handleSelect(useCase: UseCase) {
    setInternalSelected(useCase);
    onSelect(useCase);
  }

  return (
    <section
      aria-labelledby="usecase-selector-title"
      role="dialog"
      aria-modal="false"
      className="bg-white rounded-2xl border border-petrol-100 shadow-sm p-6 sm:p-8 max-w-4xl mx-auto"
    >
      <header className="text-center mb-6 sm:mb-8">
        <h2
          id="usecase-selector-title"
          className="text-xl sm:text-2xl font-semibold text-petrol-800"
        >
          Was bringt Sie heute ins QM-Cockpit?
        </h2>
        <p className="mt-1.5 text-sm text-petrol-700/80">
          Wählen Sie Ihr Anliegen — wir bringen Sie direkt an die richtige Stelle.
        </p>
      </header>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4">
        {OPTIONS.map((opt) => {
          const isSelected = selected === opt.id;
          return (
            <button
              key={opt.id}
              type="button"
              onClick={() => handleSelect(opt.id)}
              aria-pressed={isSelected}
              className={[
                "group relative text-left rounded-xl border-2 p-4 sm:p-5 min-h-[140px]",
                "flex flex-col gap-2 transition-all duration-150",
                "focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-2",
                isSelected
                  ? "bg-petrol-50 border-petrol-400 shadow-md"
                  : "bg-white border-petrol-100 hover:border-petrol-400 hover:shadow-md",
              ].join(" ")}
            >
              <span
                aria-hidden
                className="text-3xl sm:text-4xl leading-none select-none"
              >
                {opt.icon}
              </span>
              <span
                className={[
                  "text-sm sm:text-base font-semibold leading-snug",
                  isSelected ? "text-petrol-800" : "text-gray-800",
                ].join(" ")}
              >
                {opt.headline}
              </span>
              <span
                className={[
                  "text-xs leading-snug",
                  isSelected ? "text-petrol-700" : "text-gray-500",
                ].join(" ")}
              >
                {opt.sub}
              </span>
            </button>
          );
        })}

        {/* Skip-Button füllt die 6. Zelle im 2x3-Raster. */}
        <button
          type="button"
          onClick={() => onSkip?.()}
          className={[
            "group relative text-left rounded-xl border-2 border-dashed border-gray-200 p-4 sm:p-5 min-h-[140px]",
            "flex flex-col gap-2 transition-all duration-150",
            "bg-gray-50 hover:bg-white hover:border-petrol-300",
            "focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-2",
          ].join(" ")}
        >
          <span aria-hidden className="text-3xl sm:text-4xl leading-none select-none">
            ⏱️
          </span>
          <span className="text-sm sm:text-base font-semibold leading-snug text-gray-700">
            Später erinnern
          </span>
          <span className="text-xs leading-snug text-gray-500">
            Ich entscheide das später.
          </span>
        </button>
      </div>
    </section>
  );
}

export default UseCaseSelector;
