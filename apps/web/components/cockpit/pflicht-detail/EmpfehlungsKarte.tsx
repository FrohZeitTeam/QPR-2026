"use client";

/**
 * EmpfehlungsKarte — die zentrale Status-Interaktion des Pflicht-Drawers
 * (Drawer-Redesign „Begleiter").
 *
 * Statt eines abstrakten „Override"-Formulars stellt die Karte die Frage,
 * die der User wirklich beantworten kann: „Unsere Empfehlung ist X — stimmt
 * das so?" mit den Antworten ✓ Passt / Status anpassen.
 *
 * - „✓ Passt" dokumentiert die Bestätigung (Status bleibt, Quelle wird
 *   manuell, Grund landet im Verlauf — auditfest).
 * - „Status anpassen" klappt das vorhandene Formular (children) auf.
 * - Bereits manuell gesetzte Status zeigen „Von Ihnen festgelegt".
 */

import { useState } from "react";
import { statusLabel } from "../StatusBadge";
import type { PflichtStatusRead } from "@/hooks/useAtlasPflichten";

interface EmpfehlungsKarteProps {
  status: PflichtStatusRead | null;
  statusQuelle: string | null;
  /** Inferenz-Begründung — wird als „weil …" unter der Empfehlung gezeigt. */
  begruendung: string | null;
  /** Bestätigen-Aktion („✓ Passt"). */
  onConfirm: () => Promise<void>;
  /** Formular sichtbar? (kontrolliert vom Drawer) */
  formOpen: boolean;
  onToggleForm: () => void;
  /** Das Anpassen-Formular (OverrideForm) als Expand. */
  children: React.ReactNode;
}

const FAMILIE_DOT: Record<string, string> = {
  erfuellt: "bg-green-600",
  erforderlich: "bg-red-600",
  "vermutlich-erforderlich": "bg-yellow-500",
  anlassbezogen: "bg-yellow-500",
  "anlassbezogen-spaeter": "bg-yellow-500",
  "klaerung-noetig": "bg-orange-500",
  "in-arbeit": "bg-orange-500",
  "nicht-erforderlich": "bg-gray-400",
};

export function EmpfehlungsKarte({
  status,
  statusQuelle,
  begruendung,
  onConfirm,
  formOpen,
  onToggleForm,
  children,
}: EmpfehlungsKarteProps) {
  const [confirming, setConfirming] = useState(false);
  const [confirmed, setConfirmed] = useState(false);

  const istManuell = statusQuelle === "manuell";
  const dot = (status && FAMILIE_DOT[status]) || "bg-gray-300";

  async function handleConfirm() {
    setConfirming(true);
    try {
      await onConfirm();
      setConfirmed(true);
    } finally {
      setConfirming(false);
    }
  }

  return (
    <section className="rounded-2xl border-[1.5px] border-petrol-100 bg-white p-4">
      <div className="flex items-start gap-3">
        <span
          aria-hidden
          className="grid h-10 w-10 flex-none place-items-center rounded-xl bg-petrol-50"
        >
          <span className={`block h-3.5 w-3.5 rounded-full ${dot}`} />
        </span>
        <div className="min-w-0 flex-1">
          {status === null ? (
            <>
              <h3 className="text-sm font-bold text-petrol-900">
                Noch nicht bewertet
              </h3>
              <p className="mt-0.5 text-xs leading-relaxed text-gray-500">
                Für diese Pflicht gibt es noch keine Einschätzung — legen Sie
                fest, ob sie für Ihren Dienst gilt.
              </p>
            </>
          ) : istManuell || confirmed ? (
            <>
              <h3 className="text-sm font-bold text-petrol-900">
                Ihr Status: {statusLabel(status)}
              </h3>
              <p className="mt-0.5 text-xs leading-relaxed text-gray-500">
                {confirmed
                  ? "Von Ihnen bestätigt — dokumentiert im Verlauf."
                  : "Von Ihnen festgelegt — Ihre Einschätzung gilt und ist im Verlauf dokumentiert."}
              </p>
            </>
          ) : (
            <>
              <h3 className="text-sm font-bold text-petrol-900">
                Unsere Empfehlung: {statusLabel(status)}
              </h3>
              <p className="mt-0.5 text-xs leading-relaxed text-gray-500">
                {begruendung
                  ? `Weil: ${begruendung} — Sie kennen Ihren Dienst am besten. Stimmt das so?`
                  : "Automatisch aus Ihrem Profil abgeleitet — Sie kennen Ihren Dienst am besten. Stimmt das so?"}
              </p>
            </>
          )}

          <div className="mt-3 flex flex-wrap items-center gap-2">
            {status !== null && !istManuell && !confirmed && (
              <button
                type="button"
                onClick={handleConfirm}
                disabled={confirming || formOpen}
                className="rounded-lg bg-ampel-gruen px-3.5 py-2 text-xs font-extrabold text-white disabled:opacity-60"
              >
                {confirming ? "Wird bestätigt …" : "✓ Passt"}
              </button>
            )}
            <button
              type="button"
              onClick={onToggleForm}
              className="rounded-lg border-[1.5px] border-cta bg-white px-3.5 py-[7px] text-xs font-bold text-cta"
            >
              {formOpen
                ? "Formular schließen"
                : status === null
                  ? "Status festlegen"
                  : "Status anpassen"}
            </button>
          </div>
        </div>
      </div>

      {formOpen && (
        <div className="mt-4 overflow-hidden rounded-xl border border-gray-200">
          {children}
        </div>
      )}
    </section>
  );
}
