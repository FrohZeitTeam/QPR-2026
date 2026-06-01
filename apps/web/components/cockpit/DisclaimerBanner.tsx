"use client";

/**
 * DisclaimerBanner — Amber-Banner oben im Chat, wenn die letzte
 * Assistant-Antwort Atlas-Pflichten im Review-/Entwurfs-Status zitiert.
 *
 * Mockup-Vorlage: apps/marketing/.../cockpit-chat.astro (Banner mit
 * Border-Left in Orange-Ton, Strong-Text und kleinem Mehr-erfahren-Link).
 *
 * Trigger-Logik lebt im Parent (ChatWindow) — der Banner ist passiv und
 * rendert sich nur, wenn `visible=true`.
 */

import { cn } from "@/lib/cn";

interface DisclaimerBannerProps {
  /** Banner einblenden? */
  visible: boolean;
  /** Optional: ueberschrieben werden — Default ist der Atlas-Review-Hinweis. */
  message?: string;
  /** Anzahl der Entwurfs-/Review-Pflichten in der letzten Antwort. */
  count?: number;
}

export function DisclaimerBanner({
  visible,
  message,
  count,
}: DisclaimerBannerProps) {
  if (!visible) return null;
  const defaultMsg = count
    ? `${count} Atlas-Pflicht${count === 1 ? "" : "en"} in der letzten Antwort ist/sind noch im Entwurfs- oder Review-Status. Bitte zusaetzlich pruefen.`
    : "Einzelne Atlas-Pflichten sind noch im Entwurfs-Status — bitte zusaetzlich pruefen.";
  return (
    <div
      role="status"
      className={cn(
        "flex items-start gap-3 rounded-lg border-l-4 border-amber-500",
        "bg-amber-50 px-4 py-3",
      )}
    >
      <span
        aria-hidden
        className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-amber-100 text-sm font-bold text-amber-700"
      >
        !
      </span>
      <div className="flex-1 text-sm">
        <strong className="text-amber-900">Hinweis: </strong>
        <span className="text-gray-700">{message ?? defaultMsg}</span>
      </div>
    </div>
  );
}
