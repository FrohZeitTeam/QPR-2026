"use client";

import { useState } from "react";
import { Badge } from "@/components/ui";
import {
  bewertungChipLabel,
  bewertungLabel,
  bewertungTone,
  type FgTurn,
} from "@/lib/fachgespraech";

/**
 * Ein abgeschlossener Gesprächs-Turn: KI-Frage, Antwort der Fachkraft und — falls
 * bewertet — das Feedback mit Ampel-Badge, ausklappbarer Begründung und
 * Quellen-Chip (item_code, Nachvollziehbarkeit, Spec §7).
 */
export function TurnBubble({ turn }: { turn: FgTurn }) {
  const [open, setOpen] = useState(false);
  const quelle = turn.feedback_json?.quelle_item_code || turn.item_code;
  const luecken = turn.feedback_json?.luecken || [];
  const staerken = turn.feedback_json?.staerken || [];

  return (
    <div className="space-y-3">
      {/* KI-Frage */}
      <div className="flex">
        <div className="max-w-[85%] rounded-2xl rounded-tl-sm bg-petrol-50 border border-petrol-200 px-4 py-3 text-sm text-petrol-900">
          <p className="text-xs font-semibold text-petrol-600 mb-1">Prüfer:in</p>
          <p>{turn.frage}</p>
          {turn.item_code && (
            <span className="inline-block mt-2 text-xs text-petrol-500">
              Quelle: {turn.item_code}
            </span>
          )}
        </div>
      </div>

      {/* Antwort der Fachkraft */}
      {turn.antwort && (
        <div className="flex justify-end">
          <div className="max-w-[85%] rounded-2xl rounded-tr-sm bg-gray-100 border border-gray-200 px-4 py-3 text-sm text-gray-800">
            <p className="text-xs font-semibold text-gray-500 mb-1">Ihre Antwort</p>
            <p className="whitespace-pre-wrap">{turn.antwort}</p>
          </div>
        </div>
      )}

      {/* Inline-Eval-Chip direkt unter der Antwort (Mockup #120): grün „sicher",
          gelb „teilweise", orange „lückenhaft", rot „unsicher". */}
      {turn.antwort && turn.bewertung && (
        <div className="flex justify-end">
          <Badge tone={bewertungTone(turn.bewertung)} dot>
            {bewertungChipLabel(turn.bewertung)}
          </Badge>
        </div>
      )}

      {/* Feedback / Bewertung */}
      {turn.bewertung && (
        <div className="rounded-xl border border-gray-200 bg-white px-4 py-3">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={bewertungTone(turn.bewertung)} dot>
              {bewertungLabel(turn.bewertung)}
            </Badge>
            {quelle && (
              <span className="text-xs text-gray-500">
                Bezug: <span className="font-medium">{quelle}</span>
              </span>
            )}
            <button
              type="button"
              onClick={() => setOpen((v) => !v)}
              className="ml-auto text-xs text-petrol-600 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-petrol-400 rounded"
              aria-expanded={open}
            >
              {open ? "Begründung ausblenden" : "Begründung anzeigen"}
            </button>
          </div>

          {open && (
            <div className="mt-3 space-y-2 text-sm text-gray-700">
              {turn.feedback && <p className="whitespace-pre-wrap">{turn.feedback}</p>}
              {staerken.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-green-700">Stärken</p>
                  <ul className="list-disc pl-5">
                    {staerken.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              )}
              {luecken.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-orange-700">Lücken</p>
                  <ul className="list-disc pl-5">
                    {luecken.map((l, i) => (
                      <li key={i}>{l}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
