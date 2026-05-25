"use client";

import { useState, useEffect } from "react";
import type { AnswerStatus, Bewertungstyp } from "@/lib/types";
import { statusTone, TONE_CHIP_CLASS } from "@/lib/qb-labels";

// ─── Status-Übergabe ───────────────────────────────────────────────────────────

export interface StatusChange {
  status: AnswerStatus;
  negative_folgen: boolean | null;
}

// ─── Button-Optik ───────────────────────────────────────────────────────────────

type Tone = "green" | "yellow" | "red" | "gray";

const TONE_SELECTED: Record<Tone, string> = {
  green: "bg-green-100 border-green-500 text-green-800",
  yellow: "bg-yellow-100 border-yellow-500 text-yellow-800",
  red: "bg-red-100 border-red-500 text-red-800",
  gray: "bg-gray-100 border-gray-400 text-gray-700",
};

const TONE_RING: Record<Tone, string> = {
  green: "ring-green-400",
  yellow: "ring-yellow-400",
  red: "ring-red-400",
  gray: "ring-gray-300",
};

function ChoiceButton({
  label,
  tone,
  selected,
  disabled,
  prominent,
  onClick,
  title,
}: {
  label: string;
  tone: Tone;
  selected: boolean;
  disabled?: boolean;
  prominent?: boolean;
  onClick: () => void;
  title?: string;
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      aria-pressed={selected}
      title={title}
      className={`
        inline-flex items-center justify-center min-h-[44px] px-4 py-2 rounded-lg border text-sm font-medium transition-all
        focus:outline-none focus:ring-2 focus:ring-offset-1 ${TONE_RING[tone]}
        disabled:opacity-50 disabled:cursor-not-allowed
        ${
          selected
            ? `${TONE_SELECTED[tone]} border-2 shadow-sm`
            : prominent
            ? "bg-white border-gray-300 text-gray-700 hover:border-gray-400 hover:bg-gray-50 font-semibold"
            : "bg-white border-gray-200 text-gray-600 hover:border-gray-400 hover:bg-gray-50"
        }
      `}
    >
      {label}
    </button>
  );
}

// ─── Resultierendes A–D-Label ────────────────────────────────────────────────────

function ResultBadge({ status }: { status: AnswerStatus }) {
  const tone = statusTone(status);
  const labelMap: Record<string, string> = {
    A: "Bewertung: A",
    B: "Bewertung: B",
    C: "Bewertung: C",
    D: "Bewertung: D",
  };
  const label = labelMap[status];
  if (!label) return null;
  return (
    <span
      className={`inline-flex items-center text-xs font-semibold px-2 py-0.5 rounded ${TONE_CHIP_CLASS[tone]}`}
    >
      {label}
    </span>
  );
}

// ─── Props ────────────────────────────────────────────────────────────────────

interface StatusSelectorProps {
  bewertungstyp: Bewertungstyp;
  auftragsabhaengig?: boolean;
  /** Aktueller gespeicherter Status (roh, inkl. Altwerte). */
  value: AnswerStatus | null;
  /** Aktuelles negative_folgen-Flag (für ABCD-Rückmapping). */
  negativeFolgen?: boolean | null;
  onChange: (change: StatusChange) => void;
  disabled?: boolean;
  /**
   * Optional: ID des zugehörigen Fragetexts (z. B. aus ItemRow), damit
   * Screenreader den Gruppen-Kontext hören (WCAG 1.3.1 / Issue #62).
   * aria-labelledby auf die role="group"-Container-Divs gesetzt, wenn angegeben.
   */
  labelId?: string;
}

// ─── Hilfs-Mapping (ABCD) ───────────────────────────────────────────────────────

type AbcdChoice = "ja" | "teilweise" | "nein" | "entfaellt" | null;

/** Mappt einen gespeicherten Status zurück auf die geführte Auswahl. */
function abcdChoiceFromStatus(status: AnswerStatus | null): AbcdChoice {
  switch (status) {
    case "A":
    case "erfuellt":
      return "ja";
    case "B":
    case "teilweise":
      return "teilweise";
    case "C":
    case "D":
    case "offen":
      return "nein";
    case "entfaellt":
    case "nicht_zutreffend":
      return "entfaellt";
    default:
      return null;
  }
}

// ─── Component ────────────────────────────────────────────────────────────────

export function StatusSelector({
  bewertungstyp,
  auftragsabhaengig,
  value,
  negativeFolgen,
  onChange,
  disabled,
  labelId,
}: StatusSelectorProps) {
  // Geführte ABCD-Auswahl (lokal), damit „Nein → Folgeabfrage" interaktiv bleibt.
  const [choice, setChoice] = useState<AbcdChoice>(abcdChoiceFromStatus(value));

  useEffect(() => {
    setChoice(abcdChoiceFromStatus(value));
  }, [value]);

  const entfaelltTitle = auftragsabhaengig
    ? "Nur bei Auftragsbestandteil relevant — sonst „entfällt“ wählen."
    : "Wählen, wenn dieser Prüfpunkt für Ihren Dienst nicht relevant ist.";

  // nz-Gate (#3): „entfällt/trifft nicht zu" nur bei auftragsabhängigen Punkten anbieten
  // (sonst ließe sich der Score durch Wegklicken pflichtiger Punkte schönen). Bereits
  // gesetzte Altwerte bleiben sichtbar/änderbar.
  const showEntfaellt =
    auftragsabhaengig ||
    value === "entfaellt" ||
    value === "nicht_zutreffend" ||
    value === "tnz";

  // ── freitext ────────────────────────────────────────────────────────────────
  if (bewertungstyp === "freitext") {
    return (
      <div
        className="flex flex-wrap gap-1.5"
        role="group"
        aria-label="Status auswählen"
        aria-labelledby={labelId || undefined}
      >
        <ChoiceButton
          label="Bearbeitet / dokumentiert"
          tone="green"
          selected={value === "erfuellt" || value === "ja"}
          disabled={disabled}
          onClick={() => onChange({ status: "erfuellt", negative_folgen: null })}
          title="Dieser beratungsorientierte Aspekt wird im Dienst behandelt und ist (z. B. per Notiz/Nachweis) dokumentiert."
        />
        {showEntfaellt && (
          <ChoiceButton
            label="entfällt"
            tone="gray"
            prominent={auftragsabhaengig}
            selected={value === "entfaellt" || value === "nicht_zutreffend"}
            disabled={disabled}
            onClick={() => onChange({ status: "entfaellt", negative_folgen: null })}
            title={entfaelltTitle}
          />
        )}
      </div>
    );
  }

  // ── binär ────────────────────────────────────────────────────────────────────
  if (bewertungstyp === "binaer") {
    return (
      <div
        className="flex flex-wrap gap-1.5"
        role="group"
        aria-label="Status auswählen"
        aria-labelledby={labelId || undefined}
      >
        <ChoiceButton
          label="Ja"
          tone="green"
          selected={value === "ja" || value === "erfuellt"}
          disabled={disabled}
          onClick={() => onChange({ status: "ja", negative_folgen: null })}
        />
        <ChoiceButton
          label="Nein"
          tone="red"
          selected={value === "nein" || value === "offen"}
          disabled={disabled}
          onClick={() => onChange({ status: "nein", negative_folgen: null })}
        />
        {showEntfaellt && (
          <ChoiceButton
            label="trifft nicht zu"
            tone="gray"
            prominent={auftragsabhaengig}
            selected={value === "tnz" || value === "nicht_zutreffend" || value === "entfaellt"}
            disabled={disabled}
            onClick={() => onChange({ status: "tnz", negative_folgen: null })}
            title={entfaelltTitle}
          />
        )}
      </div>
    );
  }

  // ── ABCD (geführte Selbsteinschätzung) ────────────────────────────────────────
  function selectChoice(next: AbcdChoice) {
    setChoice(next);
    if (next === "ja") onChange({ status: "A", negative_folgen: null });
    else if (next === "teilweise") onChange({ status: "B", negative_folgen: null });
    else if (next === "entfaellt") onChange({ status: "entfaellt", negative_folgen: null });
    // „nein" wartet auf die Folgeabfrage (kein sofortiges onChange).
  }

  function selectFolgen(neg: boolean) {
    onChange({ status: neg ? "D" : "C", negative_folgen: neg });
  }

  const showFolgen = choice === "nein";
  // Aktuell gespeicherter C/D-Wert für die Folgeabfrage-Markierung.
  const folgenSelected: boolean | null =
    value === "D" ? true : value === "C" ? false : negativeFolgen ?? null;

  return (
    <div className="space-y-2">
      <div
        className="flex flex-wrap items-center gap-1.5"
        role="group"
        aria-label="Selbsteinschätzung"
        aria-labelledby={labelId || undefined}
      >
        <ChoiceButton
          label="Ja"
          tone="green"
          selected={choice === "ja"}
          disabled={disabled}
          onClick={() => selectChoice("ja")}
        />
        <ChoiceButton
          label="Teilweise"
          tone="yellow"
          selected={choice === "teilweise"}
          disabled={disabled}
          onClick={() => selectChoice("teilweise")}
        />
        <ChoiceButton
          label="Nein"
          tone="red"
          selected={choice === "nein"}
          disabled={disabled}
          onClick={() => selectChoice("nein")}
        />
        {showEntfaellt && (
          <ChoiceButton
            label="entfällt"
            tone="gray"
            prominent={auftragsabhaengig}
            selected={choice === "entfaellt"}
            disabled={disabled}
            onClick={() => selectChoice("entfaellt")}
            title={entfaelltTitle}
          />
        )}
        {value && <ResultBadge status={value} />}
      </div>

      {/* Folgeabfrage bei „Nein" → entscheidet zwischen C und D */}
      {showFolgen && (
        <div className="bg-red-50 border border-red-100 rounded p-2.5">
          <p className="text-xs font-medium text-red-800 mb-1.5">
            Sind dadurch bereits negative Folgen für die versorgte Person eingetreten?
          </p>
          <div className="flex flex-wrap gap-1.5">
            <ChoiceButton
              label="Ja, negative Folgen (D)"
              tone="red"
              selected={folgenSelected === true}
              disabled={disabled}
              onClick={() => selectFolgen(true)}
            />
            <ChoiceButton
              label="Nein, keine Folgen (C)"
              tone="red"
              selected={folgenSelected === false}
              disabled={disabled}
              onClick={() => selectFolgen(false)}
            />
          </div>
        </div>
      )}
    </div>
  );
}
