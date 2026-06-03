"use client";

/**
 * AtlasReifeStatTile — Dedizierte Helper-Komponente fuer das Atlas-Reifegrad-
 * Tile. Rendert die gruen/amber/grau-Splash-Bar und die textuelle Auflistung
 * ("20 freigegeben / 30 in-Review / 171 Entwurf"). Eigene Komponente, weil
 * sowohl die Research-Page als auch ein zukuenftiges R&D-Dashboard die selbe
 * Darstellung brauchen sollen.
 */

interface Props {
  freigegeben: number;
  review: number;
  entwurf: number;
  ueberarbeitung?: number;
}

const COLOR_FREIGEGEBEN = "#1E8449";
const COLOR_REVIEW = "#F39C12";
const COLOR_UEBERARBEITUNG = "#C0392B";
const COLOR_ENTWURF = "#BDC3C7";

export function AtlasReifeStatTile({ freigegeben, review, entwurf, ueberarbeitung = 0 }: Props) {
  const total = freigegeben + review + ueberarbeitung + entwurf;
  const wFreigegeben = total > 0 ? freigegeben : 0;
  const wReview = total > 0 ? review : 0;
  const wUeberarbeitung = total > 0 ? ueberarbeitung : 0;
  const wEntwurf = total > 0 ? entwurf : 1;

  return (
    <div className="flex flex-col gap-1.5">
      <div
        className="flex h-1.5 w-full overflow-hidden rounded-full"
        role="img"
        aria-label={`Atlas-Reifegrad: ${freigegeben} freigegeben, ${review} in Review, ${ueberarbeitung} in Überarbeitung, ${entwurf} Entwurf`}
      >
        <span
          className="block h-full"
          style={{ background: COLOR_FREIGEGEBEN, flexGrow: wFreigegeben }}
        />
        <span
          className="block h-full"
          style={{ background: COLOR_REVIEW, flexGrow: wReview }}
        />
        <span
          className="block h-full"
          style={{ background: COLOR_UEBERARBEITUNG, flexGrow: wUeberarbeitung }}
        />
        <span
          className="block h-full"
          style={{ background: COLOR_ENTWURF, flexGrow: wEntwurf }}
        />
      </div>
      <div className="flex flex-wrap gap-3 text-[11px] text-gray-600">
        <LegendDot color={COLOR_FREIGEGEBEN} label={`${freigegeben} freigegeben`} />
        <LegendDot color={COLOR_REVIEW} label={`${review} Review`} />
        {ueberarbeitung > 0 && (
          <LegendDot color={COLOR_UEBERARBEITUNG} label={`${ueberarbeitung} Überarbeitung`} />
        )}
        <LegendDot color={COLOR_ENTWURF} label={`${entwurf} Entwurf`} />
      </div>
    </div>
  );
}

function LegendDot({ color, label }: { color: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1">
      <span
        className="inline-block h-2 w-2 rounded-full"
        style={{ background: color }}
        aria-hidden="true"
      />
      <span className="tabular-nums">{label}</span>
    </span>
  );
}
