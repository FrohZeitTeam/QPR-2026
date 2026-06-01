"use client";

/**
 * StatusTileGrid — 4 grosse Status-Kacheln am Kopf der Research-Page.
 *
 * Layout:
 *   [ Fragen-Status ] [ Atlas-Reifegrad ] [ Templates-Coverage ] [ MD-Countdown ]
 *
 * Reine Praesentation — die konkreten Daten kommen vom Eltern-Container, der
 * sie aus /api/admin/research/questions, /api/admin/atlas/reife-stats und
 * /api/cockpit/atlas/relevante-pflichten berechnet. So bleibt diese Komponente
 * stateless und in Storybook isoliert renderbar.
 */

import type { ReactNode } from "react";
import { Card, CardBody } from "@/components/ui";
import { AtlasReifeStatTile } from "./AtlasReifeStatTile";

export interface SplashSegment {
  /** CSS-Farbe — direkt als style.background uebernommen. */
  color: string;
  /** flex-grow-Anteil (relativ). */
  weight: number;
}

interface BaseTile {
  label: string;
  value: string;
  sub: string;
}

interface SplashTileData extends BaseTile {
  kind: "splash";
  splash: SplashSegment[];
}

interface CountdownUnit {
  num: string;
  lbl: string;
}

interface CountdownTileData extends BaseTile {
  kind: "countdown";
  countdown: CountdownUnit[];
}

interface CustomTileData extends BaseTile {
  kind: "custom";
  children: ReactNode;
}

export type StatusTileData = SplashTileData | CountdownTileData | CustomTileData;

interface Props {
  tiles: StatusTileData[];
}

export function StatusTileGrid({ tiles }: Props) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-8">
      {tiles.map((t) => (
        <Card key={t.label} className="!shadow-sm">
          <CardBody className="flex flex-col gap-2 !py-5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
              {t.label}
            </div>
            <div className="text-4xl font-extrabold leading-none text-petrol-800 tabular-nums">
              {t.value}
            </div>
            <div className="text-xs text-gray-600 leading-snug">{t.sub}</div>

            {t.kind === "splash" && <SplashBar segments={t.splash} />}
            {t.kind === "countdown" && <CountdownStrip units={t.countdown} />}
            {t.kind === "custom" && <div className="mt-1">{t.children}</div>}
          </CardBody>
        </Card>
      ))}
    </div>
  );
}

function SplashBar({ segments }: { segments: SplashSegment[] }) {
  const total = segments.reduce((acc, s) => acc + (s.weight > 0 ? s.weight : 0), 0);
  if (total <= 0) {
    return <div className="mt-1 h-1.5 w-full rounded-full bg-gray-100" />;
  }
  return (
    <div
      className="mt-1 flex h-1.5 w-full overflow-hidden rounded-full"
      role="img"
      aria-label="Verteilung"
    >
      {segments.map((s, i) => (
        <span
          key={i}
          className="block h-full"
          style={{ background: s.color, flexGrow: s.weight }}
        />
      ))}
    </div>
  );
}

function CountdownStrip({ units }: { units: CountdownUnit[] }) {
  return (
    <div className="mt-1 flex gap-1.5">
      {units.map((u) => (
        <div
          key={u.lbl}
          className="rounded-md bg-petrol-600 px-2.5 py-1.5 text-center text-white min-w-[44px]"
        >
          <div className="text-lg font-bold leading-none tabular-nums">{u.num}</div>
          <div className="mt-0.5 text-[10px] uppercase tracking-wider opacity-85">
            {u.lbl}
          </div>
        </div>
      ))}
    </div>
  );
}

export { AtlasReifeStatTile };
