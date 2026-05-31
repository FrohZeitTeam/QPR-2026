"use client";

/**
 * Atlas-TierBadge — visualisiert die Roadmap-Tier-Klassifikation
 * (A = Top-30-Launch / B = Phase 2 / C = später) einer Pflicht.
 *
 * NICHT verwechseln mit components/ui/TierBadge (Abo-Tarif-Badge).
 */

import { Badge, type BadgeTone } from "@/components/ui";
import type { PflichtTier } from "@/hooks/useAtlasPflichten";

const TONE: Record<"A" | "B" | "C", BadgeTone> = {
  A: "red",
  B: "orange",
  C: "yellow",
};

const TITLE: Record<"A" | "B" | "C", string> = {
  A: "Tier A — Top-30-Launch: hohes Sanktionsrisiko, hohe Häufigkeit",
  B: "Tier B — Phase 2: hohes Risiko, anlassbezogen",
  C: "Tier C — späterer Roll-Out",
};

export function TierBadge({ tier }: { tier: PflichtTier }) {
  if (tier === null) {
    return (
      <Badge tone="gray" className="font-mono" >
        <span title="Nicht im Long-List-Inventar — Tier unklar">—</span>
      </Badge>
    );
  }
  return (
    <Badge tone={TONE[tier]} className="font-mono">
      <span title={TITLE[tier]}>Tier {tier}</span>
    </Badge>
  );
}
