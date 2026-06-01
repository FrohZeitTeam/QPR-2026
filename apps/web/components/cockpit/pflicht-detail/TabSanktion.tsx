"use client";

/**
 * TabSanktion — Rote/Amber-Card mit grossem Bussgeld-Hero laut Mockup.
 *
 * Layout:
 *   - Header-Zeile: "Ordnungswidrigkeit: JA" Pill + Rechtsgrundlage (mono)
 *   - Hero: "Bussgeld bis"-Label + grosse 2.5rem-Zahl (EUR-formatiert)
 *   - Bei Freiheitsstrafe: separate Hero-Zeile darunter
 *   - "Weitere Folgen"-Bullet-Liste
 *
 * Card hat roten Linker-Rand + roten 1px-Border. Wenn KEINE Ordnungswidrigkeit
 * vorliegt, faellt die Akzentfarbe auf amber zurueck (= geringeres Risiko).
 */

interface SanktionShape {
  ordnungswidrigkeit: boolean;
  geldbusse_bis_eur: number | null;
  freiheitsstrafe_bis_jahre: number | null;
  rechtsgrundlage: string | null;
  weitere_folgen: string[];
}

interface TabSanktionProps {
  sanktion: SanktionShape | null;
}

function fmtEur(n: number): string {
  try {
    return new Intl.NumberFormat("de-DE", {
      style: "currency",
      currency: "EUR",
      maximumFractionDigits: 0,
    }).format(n);
  } catch {
    return `${n} EUR`;
  }
}

export function TabSanktion({ sanktion }: TabSanktionProps) {
  if (!sanktion) {
    return (
      <section>
        <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
          <span aria-hidden className="text-gray-400">
            ●
          </span>
          Sanktion bei Verstoss
        </h3>
        <p className="text-sm italic text-gray-500">
          Keine spezifische Sanktion im Atlas hinterlegt.
        </p>
      </section>
    );
  }

  const isOwi = sanktion.ordnungswidrigkeit;
  const palette = isOwi
    ? {
        accent: "text-red-700",
        border: "border-red-300",
        bg: "bg-red-50/70",
        left: "border-l-red-600",
        pillBg: "bg-red-600",
        dashed: "border-red-200",
      }
    : {
        accent: "text-amber-700",
        border: "border-amber-300",
        bg: "bg-amber-50/70",
        left: "border-l-amber-500",
        pillBg: "bg-amber-500",
        dashed: "border-amber-200",
      };

  return (
    <section>
      <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
        <span aria-hidden className={palette.accent}>
          ●
        </span>
        Sanktion bei Verstoss
      </h3>
      <div
        className={`rounded-md border ${palette.border} ${palette.bg} border-l-4 ${palette.left} p-5`}
      >
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <span
            className={`rounded-full ${palette.pillBg} px-2.5 py-1 text-[11px] font-bold uppercase tracking-wider text-white`}
          >
            Ordnungswidrigkeit: {isOwi ? "JA" : "NEIN"}
          </span>
          {sanktion.rechtsgrundlage && (
            <span className={`font-mono text-xs ${palette.accent}`}>
              {sanktion.rechtsgrundlage}
            </span>
          )}
        </div>

        {sanktion.geldbusse_bis_eur != null && (
          <div className={`border-y border-dashed ${palette.dashed} py-3 text-center`}>
            <div
              className={`mb-1 text-xs font-semibold uppercase tracking-wider ${palette.accent}`}
            >
              Bussgeld bis
            </div>
            <div
              className={`text-[2.5rem] font-extrabold leading-none tracking-tight ${palette.accent}`}
            >
              {fmtEur(sanktion.geldbusse_bis_eur)}
            </div>
          </div>
        )}

        {sanktion.freiheitsstrafe_bis_jahre != null && (
          <div className={`mt-3 border-b border-dashed ${palette.dashed} pb-3 text-center`}>
            <div
              className={`mb-1 text-xs font-semibold uppercase tracking-wider ${palette.accent}`}
            >
              Freiheitsstrafe bis
            </div>
            <div
              className={`text-[2rem] font-extrabold leading-none tracking-tight ${palette.accent}`}
            >
              {sanktion.freiheitsstrafe_bis_jahre} Jahre
            </div>
          </div>
        )}

        {sanktion.weitere_folgen.length > 0 && (
          <div className="mt-4">
            <div
              className={`mb-2 text-[11px] font-bold uppercase tracking-wider ${palette.accent}`}
            >
              Weitere Folgen
            </div>
            <ul className="ml-4 list-disc text-sm leading-relaxed text-gray-900">
              {sanktion.weitere_folgen.map((f) => (
                <li key={f}>{f}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
